import re

import pytest

from flin_merchant_center_mcp.report_fields import REPORT_FIELDS
from flin_merchant_center_mcp.reports import (
    best_sellers_query,
    date_range,
    issues_query,
    performance_query,
    price_query,
    validate_query,
)


@pytest.mark.parametrize(
    "query",
    [
        "DELETE FROM product_view",
        "SELECT id FROM product_view; DELETE FROM product_view",
        "SELECT id FROM product_view -- hi",
        "SELECT id FROM unknown_view",
        "SELECT id FROM product_view JOIN x",
        "SELECT id FROM product_view UNION SELECT id FROM product_view",
        "",
        "SELECT id",
    ],
)
def test_invalid_report_queries(query):
    with pytest.raises(ValueError):
        validate_query(query)


def test_keywords_in_literals_are_valid():
    query = "SELECT id, title FROM product_view WHERE title = 'Delete; -- / this product'"
    assert validate_query(query) == query


@pytest.mark.parametrize(
    "start,end",
    [
        ("2026-02-30", "2026-03-01"),
        ("2026-02-01", "2026-01-01"),
        ("20260101", "2026-01-02"),
        ("2026-01-01' OR 1=1", "2026-01-02"),
    ],
)
def test_date_validation(start, end):
    with pytest.raises(ValueError):
        date_range(start, end)


@pytest.mark.parametrize(
    "query",
    [
        performance_query("2026-12-01", "2026-12-09"),
        issues_query(),
        price_query("CH"),
        best_sellers_query("CH", "2026-12-07", "WEEKLY"),
    ],
)
def test_presets_use_real_google_fields(query):
    validate_query(query)
    table = re.search(r"FROM (\w+)", query)[1]
    fields = query.split("SELECT ")[1].split(" FROM ")[0].split(", ")
    assert set(fields) <= REPORT_FIELDS[table].keys()


@pytest.mark.parametrize(
    "day,granularity",
    [("2026-12-08", "WEEKLY"), ("2026-12-07", "MONTHLY"), ("2026-12-01", "DAILY")],
)
def test_best_sellers_requires_valid_period(day, granularity):
    with pytest.raises(ValueError):
        best_sellers_query("CH", day, granularity)


def test_country_and_status_reject_injection():
    with pytest.raises(ValueError):
        price_query("CH' OR 1=1")
    with pytest.raises(ValueError):
        issues_query("bad'")
