import json
from unittest.mock import Mock

import pytest
import requests

from flin_merchant_center_mcp import client
from flin_merchant_center_mcp.config import Settings


@pytest.fixture
def transport(monkeypatch, tmp_path):
    monkeypatch.setattr(client, "load_settings", lambda: Settings("id", "secret", tmp_path))
    monkeypatch.setattr(client, "get_credentials", Mock(return_value=Mock(token="private-token")))
    response = Mock(status_code=200)
    response.iter_content.return_value = [b'{"products": [], "nextPageToken": "next"}']
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    session = Mock()
    session.__enter__ = Mock(return_value=session)
    session.__exit__ = Mock(return_value=False)
    session.request.return_value = response
    monkeypatch.setattr(client, "AuthorizedSession", Mock(return_value=session))
    return session, response


def test_get_is_bounded_and_preserves_pagination(transport):
    session, _ = transport
    data = client.request(
        "list_products", "products/v1/accounts/123/products", params={"pageSize": 10}
    )
    assert data["nextPageToken"] == "next"
    assert session.request.call_args.args == (
        "GET",
        "https://merchantapi.googleapis.com/products/v1/accounts/123/products",
    )
    options = session.request.call_args.kwargs
    assert options["allow_redirects"] is False
    assert options["timeout"] == (10, 60)
    assert options["stream"] is True


def test_search_is_only_post(transport):
    session, _ = transport
    body = {"query": "SELECT id FROM product_view", "pageSize": 10}
    client.request("search_reports", "reports/v1/accounts/1/reports:search", body=body)
    assert session.request.call_args.args[0] == "POST"
    assert session.request.call_args.kwargs["json"] == body
    assert [k for k, v in client.ENDPOINTS.items() if v.method != "GET"] == ["search_reports"]


@pytest.mark.parametrize(
    "operation,path,kwargs",
    [
        ("insert_product", "products/v1/accounts/1/productInputs:insert", {}),
        ("get_product", "products/v1/accounts/1/productInputs/abc", {}),
        ("get_product", "products/v1/accounts/1/products/..", {}),
        ("get_product", "products/v1/accounts/1/products/%2e%2e", {}),
        ("get_product", "products/v1/accounts/1/products/a?key=secret", {}),
        ("get_product", "https://evil.example/", {}),
        ("list_accounts", "accounts/v1/accounts", {"body": {}}),
        ("list_accounts", "accounts/v1/accounts", {"params": {"$httpMethod": "DELETE"}}),
        ("get_data_source", "datasources/v1/accounts/1/dataSources/2:fetch", {}),
        (
            "get_developer_registration",
            "accounts/v1/accounts/1/developerRegistration:registerGcp",
            {},
        ),
        (
            "search_reports",
            "reports/v1/accounts/1/reports:search",
            {"body": {"query": "DELETE FROM product_view"}},
        ),
        (
            "search_reports",
            "reports/v1/accounts/1/reports:search",
            {"body": {"query": "SELECT id FROM product_view", "mutate": True}},
        ),
        ("search_reports", "reports/v1/accounts/1/reports:search", {}),
    ],
)
def test_reject_mutations_and_path_escape_before_auth(monkeypatch, operation, path, kwargs):
    load = Mock()
    monkeypatch.setattr(client, "load_settings", load)
    with pytest.raises(ValueError):
        client.request(operation, path, **kwargs)
    load.assert_not_called()


@pytest.mark.parametrize(
    "status,code",
    [
        (302, "google_request_failed"),
        (400, "google_request_failed"),
        (401, "oauth_required"),
        (403, "permission_denied"),
        (404, "not_found"),
        (429, "quota_exceeded"),
        (503, "service_unavailable"),
    ],
)
def test_upstream_errors_are_sanitized_and_not_retried(transport, status, code):
    session, response = transport
    response.status_code = status
    response.text = "private-token and private-customer"
    with pytest.raises(client.APIError) as exc:
        client.request("list_accounts", "accounts/v1/accounts")
    assert client.error_message(exc.value).startswith(code)
    assert "private" not in str(exc.value)
    session.request.assert_called_once()
    response.iter_content.assert_not_called()


def test_size_bound_and_invalid_json(transport, monkeypatch):
    _, response = transport
    monkeypatch.setattr(client, "MAX_RESPONSE_BYTES", 4)
    response.iter_content.return_value = [b"12345"]
    with pytest.raises(client.ResponseTooLargeError):
        client.request("list_accounts", "accounts/v1/accounts")
    for body in [b"bad", b"[]"]:
        response.iter_content.return_value = [body]
        with pytest.raises(client.APIError):
            client.request("list_accounts", "accounts/v1/accounts")


def test_feed_secrets_do_not_reach_model(transport):
    _, response = transport
    response.iter_content.return_value = [
        json.dumps(
            {
                "dataSources": [
                    {
                        "fileInput": {
                            "fetchSettings": {
                                "password": "private-password",
                                "fetchUri": "https://user:private@shop.example/feed?token=private#private",
                                "enabled": True,
                            }
                        }
                    }
                ]
            }
        ).encode()
    ]
    result = client.request("list_data_sources", "datasources/v1/accounts/1/dataSources")
    assert "private" not in json.dumps(result)
    settings = result["dataSources"][0]["fileInput"]["fetchSettings"]
    assert settings["fetchUri"] == "https://shop.example/feed"
    assert settings["enabled"] is True


@pytest.mark.parametrize("value", ["../a", "123/../../a", "12?x=1", "123-456", "-1", "", "１２"])
def test_numeric_ids_reject_injection(value):
    with pytest.raises(ValueError):
        client.numeric_id(value)


@pytest.mark.parametrize("size", [0, -1, 1001, True, 1.5])
def test_page_limits(size):
    with pytest.raises(ValueError):
        client.page_params(size, None)


def test_generic_errors_never_expose_original_exception():
    for exc in [
        RuntimeError("secret-sentinel-123"),
        requests.Timeout("secret-sentinel-123"),
        OSError("secret-sentinel-123"),
    ]:
        assert "secret-sentinel-123" not in client.error_message(exc)
