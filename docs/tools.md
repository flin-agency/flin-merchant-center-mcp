# Tools und Beispiele

Alle Listen liefern genau eine Seite. Für Folgeseiten `page_token` und identische übrige Parameter verwenden.

| Tool | Zweck |
| --- | --- |
| `connection_status` | Check local configuration and token state without network, refresh or browser. |
| `health_check` | Local health and version check. Does not verify live Google access or launch sign-in. |
| `authenticate` | Explicit Google browser sign-in on this computer (180s); saves private local tokens. |
| `build_product_name` | Construct a safe v1 product name for an SKU, including /, %, ~ and Unicode. |
| `list_accounts` | Discover accessible Merchant accounts (one page, max 500). Optional native account filter. |
| `list_account_issues` | Read account-level issues (max 100). For product disapprovals use get_product_issues. |
| `get_product` | Read a processed product including attributes and productStatus/itemLevelIssues. |
| `get_return_policy` | Read one existing online return policy. Reuse its ID from list_return_policies. |
| `search_reports` | Run a Merchant Center Query Language SELECT (one page, local cap 1000 rows). |
| `describe_report_table` | List Merchant v1 report tables or read field descriptions from a bundled Google schema. |
| `get_product_performance` | Clicks, impressions and CTR by date/marketing method, optionally product (one page). |
| `get_product_issues` | Report product statuses and item issues (one page). With no status, includes all products. |
| `get_price_competitiveness` | Read prices and Google benchmark prices for an ISO country such as CH (one page). |
| `get_price_insights` | Read suggested prices and predicted changes. Estimates only; never changes prices. |
| `get_best_sellers` | Read market bestsellers, not this shop's actual sales. Availability depends on eligibility. |
| `get_non_product_performance` | Read clicks, impressions and CTR of non-product pages. Inclusive account-timezone dates. |
| `get_account` | Read one Merchant account, including its name and timezone. |
| `get_business_info` | Read business information and customer service details. |
| `get_homepage` | Read the shop homepage and its claimed/verified state. |
| `get_shipping_settings` | Read shipping services, delivery times and costs. No updates. |
| `get_automatic_improvements` | Read automatic item improvement settings. |
| `get_autofeed_settings` | Read automatic website feed settings. |
| `get_developer_registration` | Read existing developer registration. Does not register or modify anything. |
| `list_subaccounts` | List subaccounts beneath an advanced Merchant account (one page, max 500). Follow nextPageToken. |
| `list_return_policies` | Read online return policies (one page, max 100). Follow nextPageToken. |
| `list_programs` | Read program participation and status (one page, max 1000). Follow nextPageToken. |
| `list_regions` | Read configured geographic regions (one page, max 1000). Follow nextPageToken. |
| `list_products` | Read processed products including native productStatus and itemLevelIssues (one page, max 1000). Follow nextPageToken. |
| `list_data_sources` | Read product feeds and other data sources (one page, max 1000). Follow nextPageToken. |
| `get_data_source` | Read a single data source configuration. |
| `get_latest_file_upload` | Read the latest existing file processing status, errors and warnings. Does not trigger a fetch. |
| `list_local_inventories` | Read localInventories for a product resource name (one page, local cap 1000). |
| `list_regional_inventories` | Read regionalInventories for a product resource name (one page, local cap 1000). |

## Beispielablauf

```text
connection_status()
authenticate(account="work")
list_accounts(account="work", page_size=100)
get_account(merchant_id="123456", account="work")
list_products(merchant_id="123456", account="work", page_size=50)
get_product_issues(merchant_id="123456", status="NOT_ELIGIBLE_OR_DISAPPROVED", account="work")
get_product_performance(merchant_id="123456", start_date="2026-12-01", end_date="2026-12-09", account="work")
get_price_competitiveness(merchant_id="123456", country="CH", account="work")
```

IDs und Zeiträume sind Beispiele. Konto-IDs aus den echten Discovery-Ergebnissen übernehmen.

## Eigene Berichte

Zuerst `describe_report_table(table="product_view")` für Feldbeschreibungen aufrufen.

```sql
SELECT id, offer_id, title, aggregated_reporting_context_status, item_issues
FROM product_view
WHERE aggregated_reporting_context_status = 'NOT_ELIGIBLE_OR_DISAPPROVED'
```

```sql
SELECT date, marketing_method, clicks, impressions, click_through_rate
FROM product_performance_view
WHERE date BETWEEN '2026-12-01' AND '2026-12-09'
ORDER BY clicks DESC
```

Die Abfrage mit `search_reports` senden. Performance-Abfragen benötigen einen Datumsfilter.
Google prüft Feldkombinationen und Konto-Berechtigungen. Je nach Report bestehen weitere
Filteranforderungen; die Beschreibungen von `describe_report_table` enthalten diese.

## Produktnamen

Am einfachsten den `name` aus `list_products` an `get_product` übergeben.
Für Artikelnummern mit Sonderzeichen erzeugt `build_product_name` einen Base64URL-Namen.
Report-IDs aus `product_view.id` können einen alten Kanalpräfix tragen. Deshalb nicht
blind als v1-Ressourcennamen übernehmen, sondern Sprache, Feed-Label und Offer-ID verwenden.
