# `qkpi_gold.v_production_orders`

| | |
|---|---|
| **Purpose** | Cleaned production orders with their reporting month; the base for every per-plant and per-family KPI. |
| **Owner** | Hemant |
| **Grain** | One row per production order. |
| **Source tables** | `qkpi_silver.production_orders` |
| **Refresh** | View, evaluated on every query, so it is as fresh as silver. Silver is rebuilt by the job `qkpi_refresh` (monthly, see `docs/report_and_job.md`). |
| **SQL** | `sql/gold/01_base_views.sql` |

## Logic

All silver orders, unfiltered. `order_month` is the first day of the month in which the order **started**, which is the month all KPIs report an order under. Orders with missing attributes, non-positive quantities or reversed timestamps never reach silver (rules R01–R04 in `docs/cleaning_rules.md`).

## Columns

| Column | Type | Meaning |
|---|---|---|
| order_id | string | production order number, business key |
| plant, line | string | where it was produced |
| product_family | string | gear_pump, control_valve, cylinder, hose_assembly |
| quantity_produced | int | units produced (always > 0) |
| start_ts, end_ts | timestamp | production start and end (end ≥ start) |
| order_month | date | first day of the start month |

## Tests

Same rows as silver (`row_count_matches`), unique `order_id`, no nulls in key and attribute columns, quantity > 0, end ≥ start.

## Latest test status

Generated from `qkpi_quality.test_results` by `notebooks/05_export_results`; do not edit by hand.

<!-- test-status:start -->
Run `521e98343651` at 2026-12-14 16:03:52 UTC on Databricks (Spark SQL, Delta): 5 pass

| Test | Category | Status | Failing rows |
|---|---|---|---|
| `end_ts >= start_ts` | business_rule | pass | 0 |
| `quantity_produced > 0` | business_rule | pass | 0 |
| `row_count_matches(production_orders)` | row_count | pass | 0 |
| `unique(order_id)` | uniqueness | pass | 0 |
| `not_null(order_id, plant, line, product_family)` | nan | pass | 0 |
<!-- test-status:end -->
