# `qkpi_gold.v_scrap`

| | |
|---|---|
| **Purpose** | Scrap bookings with the order's plant, family, month and produced quantity; the base for the scrap rate. |
| **Owner** | Hemant |
| **Grain** | One row per scrap booking. An order can have several. |
| **Source tables** | `qkpi_silver.scrap`, `v_production_orders` |
| **Refresh** | View, evaluated on every query, so it is as fresh as silver. Silver is rebuilt by the job `qkpi_refresh` (monthly, see `docs/report_and_job.md`). |
| **SQL** | `sql/gold/01_base_views.sql` |

## Logic

Inner join of silver scrap to `v_production_orders`. `quantity_produced` is the order's total and repeats on every booking of that order, so **do not sum it from this view**; take produced quantity from `v_production_orders`.

## Columns

| Column | Type | Meaning |
|---|---|---|
| scrap_id | string | business key |
| order_id | string | order the scrap is booked on |
| scrapped_quantity | int | units scrapped (> 0) |
| reason_code | string | S01–S04 |
| plant, line, product_family, order_month, quantity_produced | | copied from the order |

## Tests

Same rows as silver, unique `scrap_id`, no nulls, quantity > 0, every order exists, and the reconciliation `scrap_not_above_produced`: all scrap booked on an order may not exceed what it produced.

## Latest test status

Generated from `qkpi_quality.test_results` by `notebooks/05_export_results`; do not edit by hand.

<!-- test-status:start -->
Run `521e98343651` at 2026-12-14 16:03:52 UTC on Databricks (Spark SQL, Delta): 6 pass

| Test | Category | Status | Failing rows |
|---|---|---|---|
| `scrapped_quantity > 0` | business_rule | pass | 0 |
| `scrap_not_above_produced` | reconciliation | pass | 0 |
| `references(order_id -> v_production_orders.order_id)` | referential | pass | 0 |
| `row_count_matches(scrap)` | row_count | pass | 0 |
| `unique(scrap_id)` | uniqueness | pass | 0 |
| `not_null(scrap_id, order_id, scrapped_quantity)` | nan | pass | 0 |
<!-- test-status:end -->
