"""Merchant API v1 transport. All network paths are explicitly allowlisted reads."""

from __future__ import annotations

import base64
import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import requests
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import AuthorizedSession

from . import __version__
from .auth import (
    AuthenticationError,
    AuthenticationRequiredError,
    get_credentials,
    save_credentials,
)
from .config import ConfigurationError, load_settings, resolve_token_path
from .reports import validate_query

BASE_URL = "https://merchantapi.googleapis.com/"
MAX_RESPONSE_BYTES = 10 * 1024 * 1024
ACCOUNT = r"accounts/[0-9]{1,20}"
PRODUCT = ACCOUNT + r"/products/[A-Za-z0-9_~.-]{1,4096}"
PAGE_KEYS = frozenset({"pageSize", "pageToken"})


@dataclass(frozen=True)
class Endpoint:
    method: str
    pattern: str
    params: frozenset[str] = frozenset()


ENDPOINTS = {
    "list_accounts": Endpoint("GET", "accounts/v1/accounts", PAGE_KEYS | {"filter"}),
    "get_account": Endpoint("GET", "accounts/v1/" + ACCOUNT),
    "list_subaccounts": Endpoint("GET", "accounts/v1/" + ACCOUNT + ":listSubaccounts", PAGE_KEYS),
    "list_account_issues": Endpoint(
        "GET", "accounts/v1/" + ACCOUNT + "/issues", PAGE_KEYS | {"languageCode", "timeZone"}
    ),
    "get_business_info": Endpoint("GET", "accounts/v1/" + ACCOUNT + "/businessInfo"),
    "get_homepage": Endpoint("GET", "accounts/v1/" + ACCOUNT + "/homepage"),
    "get_shipping_settings": Endpoint("GET", "accounts/v1/" + ACCOUNT + "/shippingSettings"),
    "get_automatic_improvements": Endpoint(
        "GET", "accounts/v1/" + ACCOUNT + "/automaticImprovements"
    ),
    "get_autofeed_settings": Endpoint("GET", "accounts/v1/" + ACCOUNT + "/autofeedSettings"),
    "get_developer_registration": Endpoint(
        "GET", "accounts/v1/" + ACCOUNT + "/developerRegistration"
    ),
    "list_return_policies": Endpoint(
        "GET", "accounts/v1/" + ACCOUNT + "/onlineReturnPolicies", PAGE_KEYS
    ),
    "get_return_policy": Endpoint(
        "GET", "accounts/v1/" + ACCOUNT + "/onlineReturnPolicies/[A-Za-z0-9_-]{1,128}"
    ),
    "list_programs": Endpoint("GET", "accounts/v1/" + ACCOUNT + "/programs", PAGE_KEYS),
    "list_regions": Endpoint("GET", "accounts/v1/" + ACCOUNT + "/regions", PAGE_KEYS),
    "list_products": Endpoint("GET", "products/v1/" + ACCOUNT + "/products", PAGE_KEYS),
    "get_product": Endpoint("GET", "products/v1/" + PRODUCT),
    "list_data_sources": Endpoint("GET", "datasources/v1/" + ACCOUNT + "/dataSources", PAGE_KEYS),
    "get_data_source": Endpoint("GET", "datasources/v1/" + ACCOUNT + "/dataSources/[0-9]{1,20}"),
    "get_latest_file_upload": Endpoint(
        "GET", "datasources/v1/" + ACCOUNT + "/dataSources/[0-9]{1,20}/fileUploads/latest"
    ),
    "list_local_inventories": Endpoint(
        "GET", "inventories/v1/" + PRODUCT + "/localInventories", PAGE_KEYS
    ),
    "list_regional_inventories": Endpoint(
        "GET", "inventories/v1/" + PRODUCT + "/regionalInventories", PAGE_KEYS
    ),
    # POST is Google's read-only query transport, never a saved report or mutation.
    "search_reports": Endpoint("POST", "reports/v1/" + ACCOUNT + "/reports:search"),
}


class APIError(RuntimeError):
    def __init__(self, status: int):
        self.status = status
        super().__init__(f"Google API request failed ({status}).")


class ResponseTooLargeError(ValueError):
    pass


def redact_feed_credentials(value: Any) -> Any:
    """Keep feed authentication and signed download query strings out of model context."""
    if isinstance(value, list):
        return [redact_feed_credentials(item) for item in value]
    if not isinstance(value, dict):
        return value
    clean = {}
    for key, item in value.items():
        if key.lower() in {"password", "clientsecret", "accesstoken", "refreshtoken"}:
            clean[key] = "[REDACTED]"
        elif key == "fetchUri" and isinstance(item, str):
            try:
                url = urlsplit(item)
                clean[key] = urlunsplit(
                    (url.scheme, url.netloc.rsplit("@", 1)[-1], url.path, "", "")
                )
            except ValueError:
                clean[key] = "[REDACTED]"
        else:
            clean[key] = redact_feed_credentials(item)
    return clean


def numeric_id(value: str) -> str:
    if not re.fullmatch(r"[0-9]{1,20}", value):
        raise ValueError("Expected a numeric ID without separators.")
    return value


def account_name(value: str) -> str:
    return "accounts/" + numeric_id(value.removeprefix("accounts/"))


def product_name(value: str) -> str:
    match = re.fullmatch(r"(accounts/[0-9]{1,20}/products/)(.{1,4096})", value)
    if not match:
        raise ValueError(
            "Use a product resource name returned by list_products or build_product_name."
        )
    prefix, segment = match.groups()
    if "~" in segment:
        raw = segment
    else:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", segment):
            raise ValueError("Invalid encoded product ID.")
        try:
            raw = base64.b64decode(
                segment + "=" * (-len(segment) % 4), altchars=b"-_", validate=True
            ).decode()
        except (ValueError, UnicodeError) as exc:
            raise ValueError("Invalid encoded product ID.") from exc
    parts = raw.split("~")
    if parts[0] == "local":
        parts = parts[1:]
    if (
        len(parts) < 3
        or not all(parts[:3])
        or not re.fullmatch(r"[a-zA-Z]{2,3}(?:-[a-zA-Z0-9]{2,8})*", parts[0])
    ):
        raise ValueError("Invalid product ID components.")
    encoded = base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")
    return prefix + encoded


def page_params(page_size: int, page_token: str | None, maximum: int = 1000) -> dict[str, Any]:
    if type(page_size) is not int or not 1 <= page_size <= maximum:
        raise ValueError(f"Page size must be between 1 and {maximum}.")
    if page_token is not None and (not isinstance(page_token, str) or len(page_token) > 16384):
        raise ValueError("Invalid page token.")
    return {"pageSize": page_size, **({"pageToken": page_token} if page_token else {})}


def request(
    operation: str,
    path: str,
    *,
    account: str | None = None,
    params: dict[str, Any] | None = None,
    body: dict[str, Any] | None = None,
) -> dict:
    endpoint = ENDPOINTS.get(operation)
    if (
        endpoint is None
        or not re.fullmatch(endpoint.pattern, path)
        or "/../" in path
        or path.endswith("/..")
        or path.endswith("/.")
    ):
        raise ValueError("Only allowlisted Merchant API reads are supported.")
    params = {k: v for k, v in (params or {}).items() if v is not None}
    if not params.keys() <= endpoint.params:
        raise ValueError("Unsupported query parameters.")
    if endpoint.method == "POST":
        if not isinstance(body, dict) or not body.keys() <= {"query", "pageSize", "pageToken"}:
            raise ValueError("Only report search bodies are supported.")
        validate_query(body.get("query", ""))
        page_params(body.get("pageSize", 100), body.get("pageToken"))
    elif body is not None:
        raise ValueError("Read requests cannot contain a body.")
    settings = load_settings()
    credentials = get_credentials(settings=settings, account=account, interactive=False)
    headers = {
        "User-Agent": f"flin-merchant-center-mcp/{__version__}",
        "Accept": "application/json",
    }
    if settings.quota_project:
        headers["x-goog-user-project"] = settings.quota_project
    before_token = credentials.token
    try:
        with AuthorizedSession(credentials, refresh_timeout=30) as session:
            with session.request(
                endpoint.method,
                BASE_URL + path,
                params=params,
                json=body,
                headers=headers,
                timeout=(10, 60),
                allow_redirects=False,
                stream=True,
            ) as response:
                if not 200 <= response.status_code < 300:
                    raise APIError(response.status_code)
                chunks, length = [], 0
                for chunk in response.iter_content(chunk_size=65536):
                    length += len(chunk)
                    if length > MAX_RESPONSE_BYTES:
                        raise ResponseTooLargeError("Response too large.")
                    chunks.append(chunk)
                try:
                    data = json.loads(b"".join(chunks))
                except (ValueError, UnicodeError) as exc:
                    raise APIError(502) from exc
                if not isinstance(data, dict):
                    raise APIError(502)
    except GoogleAuthError as exc:
        raise AuthenticationRequiredError("Sign in again with authenticate.") from exc
    finally:
        if credentials.token != before_token:
            save_credentials(credentials, resolve_token_path(settings=settings, account=account))
    return redact_feed_credentials(data)


def error_message(exc: Exception) -> str:
    """Never expose upstream response bodies, OAuth codes, tokens or exception strings."""
    if isinstance(exc, AuthenticationRequiredError):
        return "oauth_required: Run authenticate for this login profile, then retry."
    if isinstance(exc, AuthenticationError):
        return "authentication_failed: Check the token file and private storage directory."
    if isinstance(exc, ConfigurationError):
        return (
            "invalid_configuration: Check OAuth client settings, token directory and login profile."
        )
    if isinstance(exc, APIError):
        messages = {
            401: "oauth_required: Check sign-in AND the one-time Merchant developer registration. An unregistered Cloud project also returns 401.",
            403: "permission_denied: Check Merchant access, enabled Merchant API, developer registration and Performance and insights permissions for reports.",
            404: "not_found: Check the resource name and selected Google login profile.",
            429: "quota_exceeded: Wait before retrying with fewer requests.",
        }
        if exc.status in messages:
            return messages[exc.status]
        if exc.status >= 500:
            return "service_unavailable: Google is temporarily unavailable. Retry later."
        return "google_request_failed: Check resource IDs, report fields, filters and page tokens."
    if isinstance(exc, (requests.Timeout, TimeoutError)):
        return "request_timeout: Retry or complete the browser login within 180 seconds."
    if isinstance(exc, (requests.RequestException, OSError)):
        return "connection_error: Check network access and private token storage."
    if isinstance(exc, ResponseTooLargeError):
        return "response_too_large: Reduce page_size or select fewer report fields."
    if isinstance(exc, ValueError):
        return "invalid_arguments: Check resource names, page sizes, dates and SELECT query syntax."
    return "internal_error: Restart the MCP server and retry."
