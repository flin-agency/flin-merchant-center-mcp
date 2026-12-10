import asyncio
import base64
import inspect
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from threading import Event
from unittest.mock import Mock
from uuid import UUID

import pytest
from anyio import fail_after
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.server.fastmcp.exceptions import ToolError

from flin_merchant_center_mcp import client, server

SAMPLES = {
    "merchant_id": "123",
    "name": "accounts/123/products/de~CH~sku123",
    "data_source_id": "456",
    "policy_id": "789",
    "query": "SELECT id FROM product_view",
    "start_date": "2026-12-01",
    "end_date": "2026-12-09",
    "report_date": "2026-12-07",
    "country": "CH",
}
DATA_TOOLS = set(client.ENDPOINTS) | {
    "get_product_performance",
    "get_product_issues",
    "get_price_competitiveness",
    "get_price_insights",
    "get_best_sellers",
    "get_non_product_performance",
}


@pytest.fixture
def recorded(monkeypatch):
    mock = Mock(return_value={"results": [], "nextPageToken": "next"})
    monkeypatch.setattr(server, "request", mock)
    return mock


@pytest.mark.parametrize("name", sorted(DATA_TOOLS))
def test_every_tool_matches_google_discovery_contract(recorded, name):
    func = getattr(server, name)
    args = {
        key: SAMPLES[key]
        for key, param in inspect.signature(func).parameters.items()
        if param.default is inspect.Parameter.empty
    }
    output = func(**args, account="work")
    operation, path = recorded.call_args.args
    options = recorded.call_args.kwargs
    endpoint = client.ENDPOINTS[operation]
    assert re.fullmatch(endpoint.pattern, path)
    assert options["account"] == "work"
    assert output["pagination"]["has_more"] is True
    assert output["data"]["nextPageToken"] == "next"
    UUID(output["call_id"])
    assert datetime.fromisoformat(output["retrieved_at"]).tzinfo is not None
    contracts = json.loads(
        (Path(__file__).parent / "fixtures/merchant-v1-contracts.json").read_text()
    )["methods"]
    matches = [
        entry
        for entry in contracts.values()
        if entry["httpMethod"] == endpoint.method
        and re.fullmatch(re.sub(r"\\\{[^}]+\\\}", r"[^?]+", re.escape(entry["path"])), path)
    ]
    assert matches, (operation, path)
    assert any(
        set(options.get("params", {})) <= set(entry["parameters"])
        and set(options.get("body", {})) <= set(entry.get("body_fields", []))
        for entry in matches
    )
    if "query" in output:
        table = re.search(r"FROM (\w+)", output["query"])[1]
        fields = output["query"].split("SELECT ")[1].split(" FROM ")[0].split(", ")
        assert set(fields) <= server.REPORT_FIELDS[table].keys()


def test_report_pagination_preserves_query(recorded):
    first = server.get_product_performance("1", "2026-12-01", "2026-12-09", page_size=7)
    second = server.get_product_performance(
        "1", "2026-12-01", "2026-12-09", page_size=7, page_token="next"
    )
    assert first["query"] == second["query"]
    assert recorded.call_args.kwargs["body"]["pageToken"] == "next"
    assert recorded.call_args.kwargs["body"]["pageSize"] == 7
    assert first["call_id"] != second["call_id"]


def test_product_name_special_sku():
    value = server.build_product_name("123", "de", "CH", "Grösse/50%~blau")
    segment = value["name"].rsplit("/", 1)[-1]
    assert (
        base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4)).decode()
        == "de~CH~Grösse/50%~blau"
    )
    assert client.product_name(value["name"]) == value["name"]


async def test_annotations_and_tool_surface():
    tools = await server.mcp.list_tools()
    assert {tool.name for tool in tools} == DATA_TOOLS | {
        "health_check",
        "connection_status",
        "authenticate",
        "build_product_name",
        "describe_report_table",
    }
    for tool in tools:
        assert tool.annotations.readOnlyHint == (tool.name != "authenticate")
        assert tool.annotations.destructiveHint is False


def test_local_status_does_not_use_network_or_auth(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    credentials = Mock(side_effect=AssertionError("must not authenticate"))
    monkeypatch.setattr(server, "get_credentials", credentials)
    status = server.connection_status()
    assert status["live_access"] == "not_checked"
    assert status["configuration_status"] == "incomplete"
    credentials.assert_not_called()


def test_errors_are_redacted_with_call_id(recorded):
    recorded.side_effect = RuntimeError("private-token")
    with pytest.raises(ToolError) as exc:
        server.list_accounts()
    assert "private-token" not in str(exc.value)
    assert "call_id=" in str(exc.value) and "checked_at=" in str(exc.value)


async def test_slow_google_does_not_block_event_loop(monkeypatch):
    started, release = Event(), Event()

    def slow(*args, **kwargs):
        started.set()
        assert release.wait(timeout=5)
        return {}

    monkeypatch.setattr(server, "request", slow)
    task = asyncio.create_task(server.mcp.call_tool("list_accounts", {}))
    try:
        assert await asyncio.to_thread(started.wait, 3)
        await asyncio.wait_for(server.mcp.call_tool("describe_report_table", {}), 1)
    finally:
        release.set()
        await task


async def test_real_stdio_handshake_without_credentials():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GOOGLE_")}
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "flin_merchant_center_mcp"], env=env
    )
    with fail_after(20):
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            listing = await session.list_tools()
            assert len(listing.tools) == len(DATA_TOOLS) + 5
            status = await session.call_tool("connection_status", {})
            assert not status.isError
            assert "not_checked" in status.content[0].text
            result = await session.call_tool("list_accounts", {"page_size": 1})
            assert result.isError
            assert "invalid_configuration" in result.content[0].text
