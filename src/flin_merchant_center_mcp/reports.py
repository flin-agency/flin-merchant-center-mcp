"""Bounded Merchant Center Query Language read queries and useful presets."""

import re
from datetime import date

from .report_fields import REPORT_FIELDS


def validate_query(query: str) -> str:
    if not isinstance(query, str) or not 1 <= len(query) <= 100_000:
        raise ValueError("Invalid query length.")
    # Replace literals before checking control words; allow titles such as 'Delete me'.
    structure = re.sub(r"'(?:\\.|''|[^'\\])*'|\"(?:\\.|\"\"|[^\"\\])*\"", "'value'", query)
    if not re.match(r"\s*SELECT\s+", structure, re.I):
        raise ValueError("Use one SELECT query.")
    if re.search(
        r";|--|/\*|\*/|\b(?:INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|MERGE|GRANT|REVOKE|EXEC|UNION|JOIN)\b",
        structure,
        re.I,
    ):
        raise ValueError("Only one read-only SELECT query is supported.")
    tables = re.findall(r"\bFROM\s+([a-z_]+)\b", structure, re.I)
    if len(tables) != 1 or tables[0] not in REPORT_FIELDS:
        raise ValueError("Use a supported Merchant API report table.")
    return query.strip()


def date_range(start_date: str, end_date: str) -> str:
    if not all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) for s in (start_date, end_date)):
        raise ValueError("Dates must be YYYY-MM-DD.")
    start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    if start > end:
        raise ValueError("Start date must not be after end date.")
    return f"BETWEEN '{start.isoformat()}' AND '{end.isoformat()}'"


def country_code(country: str) -> str:
    country = country.upper()
    if not re.fullmatch(r"[A-Z]{2}", country):
        raise ValueError("Use a two-letter country code.")
    return country


def performance_query(
    start_date: str, end_date: str, *, by_product: bool = True, marketing_method: str | None = None
) -> str:
    fields = ["date", "marketing_method"]
    if by_product:
        fields += ["offer_id", "title"]
    fields += ["clicks", "impressions", "click_through_rate"]
    query = (
        "SELECT "
        + ", ".join(fields)
        + " FROM product_performance_view WHERE date "
        + date_range(start_date, end_date)
    )
    if marketing_method is not None:
        if marketing_method not in {"ADS", "ORGANIC", "AFFILIATE"}:
            raise ValueError("Marketing method must be ADS, ORGANIC or AFFILIATE.")
        query += f" AND marketing_method = '{marketing_method}'"
    return query + " ORDER BY clicks DESC"


def issues_query(status: str | None = None) -> str:
    query = (
        "SELECT id, offer_id, title, aggregated_reporting_context_status, item_issues "
        "FROM product_view"
    )
    if status is not None:
        if status not in {"NOT_ELIGIBLE_OR_DISAPPROVED", "PENDING", "ELIGIBLE_LIMITED", "ELIGIBLE"}:
            raise ValueError("Unsupported product status.")
        query += f" WHERE aggregated_reporting_context_status = '{status}'"
    return query


def price_query(country: str) -> str:
    return (
        "SELECT id, offer_id, title, report_country_code, price, benchmark_price "
        "FROM price_competitiveness_product_view "
        f"WHERE report_country_code = '{country_code(country)}'"
    )


def best_sellers_query(country: str, report_date: str, granularity: str) -> str:
    date_range(report_date, report_date)
    day = date.fromisoformat(report_date)
    if granularity not in {"WEEKLY", "MONTHLY"}:
        raise ValueError("Use WEEKLY or MONTHLY.")
    if (granularity == "WEEKLY" and day.weekday() != 0) or (
        granularity == "MONTHLY" and day.day != 1
    ):
        raise ValueError("Use Monday for weekly reports or first day of month for monthly reports.")
    return (
        "SELECT report_date, report_granularity, report_country_code, report_category_id, "
        "title, brand, rank, previous_rank, relative_demand, inventory_status "
        "FROM best_sellers_product_cluster_view "
        f"WHERE report_country_code = '{country_code(country)}' "
        f"AND report_granularity = '{granularity}' AND report_date = '{report_date}' "
        "ORDER BY rank ASC"
    )
