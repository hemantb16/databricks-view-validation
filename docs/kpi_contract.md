# KPI views: your part (Hemant)

You write the business definitions and the SQL for the three KPI views. Everything
around them (the validation suite, the docs generator, the report and the job) is
already wired to the names and columns below, and runs as soon as your files exist.
Until then, the KPI checks show `skipped` with "object does not exist".

## What to write

1. `docs/kpi_definitions.md`: for each KPI, the business definition, numerator,
   denominator, grain, and edge cases (for example a month with zero production, or
   reworked orders that pass on the second inspection).
2. One SQL file per view in `sql/kpi/`, using `{catalog}` exactly like the files in
   `sql/gold/` (the runner replaces it with `workspace` on Databricks):

   ```sql
   CREATE OR REPLACE VIEW {catalog}.qkpi_gold.kpi_scrap_rate AS
   SELECT ...
   FROM {catalog}.qkpi_gold.v_scrap ...
   ```

   Build on the gold base views (`v_production_orders`, `v_inspections`, `v_scrap`,
   `v_customer_complaints`), not on silver, so the KPIs inherit the same row set the
   base views are tested on.

## Required columns (the interface)

| View | Grain columns | Measure columns |
|---|---|---|
| `qkpi_gold.kpi_scrap_rate` | `month` (DATE, first of month), `plant`, `product_family` | `numerator`, `denominator`, `rate` |
| `qkpi_gold.kpi_first_pass_yield` | `month`, `plant`, `product_family` | `numerator`, `denominator`, `rate` |
| `qkpi_gold.kpi_complaint_rate` | `month`, `product_family` | `numerator`, `denominator`, `rate` |

`rate` must equal `numerator / denominator` and lie between 0 and 1. Return one row
per grain combination. Complaints carry no plant in the source, so the complaint rate
cannot be split by plant. That is a property of the data, and the report says so.

## Checks that will run on your views (see `tests/checks.py`)

- unique grain (no duplicate month/plant/family rows)
- no nulls in grain and measure columns
- `rate` between 0 and 1, and `rate = numerator / denominator` (within 1e-9)
- reconciliation against the base views. These encode assumptions about your
  definitions: **review them and change `tests/checks.py` if your definition differs.**
  - scrap rate: `sum(numerator)` = total `scrapped_quantity` in `v_scrap`;
    `sum(denominator)` = total `quantity_produced` in `v_production_orders`
  - FPY: `sum(denominator)` = number of distinct inspected orders in `v_inspections`
  - complaint rate: `sum(numerator)` = number of rows in `v_customer_complaints`

## Running them

`notebooks/03_views` runs `sql/gold/*.sql`, then every file in `sql/kpi/`.
Locally: `.venv/Scripts/python scripts/run_local.py` does the same on DuckDB.
