# `qkpi_gold.v_customer_complaints`

| | |
|---|---|
| **Purpose** | Customer complaints by product family and month; the base for the complaint rate and the input for the complaint classifier. |
| **Owner** | Hemant |
| **Grain** | One row per complaint. |
| **Source tables** | `qkpi_silver.customer_complaints` |
| **Refresh** | View, evaluated on every query, so it is as fresh as silver. Silver is rebuilt by the job `qkpi_refresh` (monthly, see `docs/report_and_job.md`). |
| **SQL** | `sql/gold/01_base_views.sql` |

## Logic

Silver complaints without the generator's `true_category` column. That column is the answer key for the AI evaluation and must not leak into reporting. `complaint_month` is the month the complaint was received. Complaints carry no plant, so they can only be reported by product family.

## Columns

| Column | Type | Meaning |
|---|---|---|
| complaint_id | string | business key |
| product_family | string | family named in the complaint |
| complaint_date | date | date received |
| description | string | free text from the customer (English, synthetic) |
| complaint_month | date | first day of the received month |

## Tests

Same rows as silver, unique `complaint_id`, no nulls in id, family, date and description.

## Latest test status

Generated from `qkpi_quality.test_results` by `notebooks/05_export_results`; do not edit by hand.

<!-- test-status:start -->
Run `521e98343651` at 2026-12-14 16:03:52 UTC on Databricks (Spark SQL, Delta): 3 pass

| Test | Category | Status | Failing rows |
|---|---|---|---|
| `row_count_matches(customer_complaints)` | row_count | pass | 0 |
| `unique(complaint_id)` | uniqueness | pass | 0 |
| `not_null(complaint_id, product_family, complaint_date, description)` | nan | pass | 0 |
<!-- test-status:end -->
