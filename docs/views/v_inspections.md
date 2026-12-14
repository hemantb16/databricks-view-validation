# `qkpi_gold.v_inspections`

| | |
|---|---|
| **Purpose** | Quality inspections with the plant, product family and month of the order they belong to; the base for first pass yield. |
| **Owner** | Hemant |
| **Grain** | One row per inspection. Reworked orders have more than one inspection. |
| **Source tables** | `qkpi_silver.inspections`, `v_production_orders` |
| **Refresh** | View, evaluated on every query, so it is as fresh as silver. Silver is rebuilt by the job `qkpi_refresh` (monthly, see `docs/report_and_job.md`). |
| **SQL** | `sql/gold/01_base_views.sql` |

## Logic

Inner join of silver inspections to `v_production_orders` on `order_id`. Because silver already removed orphan inspections (R06), the join drops no rows, and the row-count test proves that. `order_month` is the order's month, not the inspection's, so an order and all of its inspections land in the same month.

## Columns

| Column | Type | Meaning |
|---|---|---|
| inspection_id | string | business key |
| order_id | string | inspected order |
| inspection_ts | timestamp | when it was inspected |
| result | string | pass, rework or fail |
| defect_code | string | D01–D05 when not passed, otherwise null |
| inspector_shift | string | early, late, night |
| plant, line, product_family, order_month | | copied from the order |

## Tests

Same rows as silver (catches a join that silently drops rows), unique `inspection_id`, no nulls in id/order/result, result in the allowed values, every `order_id` exists in `v_production_orders`.

## Latest test status

Generated from `qkpi_quality.test_results` by `notebooks/05_export_results`; do not edit by hand.

<!-- test-status:start -->
Run `521e98343651` at 2026-12-14 16:03:52 UTC on Databricks (Spark SQL, Delta): 5 pass

| Test | Category | Status | Failing rows |
|---|---|---|---|
| `result in (pass, rework, fail)` | business_rule | pass | 0 |
| `references(order_id -> v_production_orders.order_id)` | referential | pass | 0 |
| `row_count_matches(inspections)` | row_count | pass | 0 |
| `unique(inspection_id)` | uniqueness | pass | 0 |
| `not_null(inspection_id, order_id, result)` | nan | pass | 0 |
<!-- test-status:end -->
