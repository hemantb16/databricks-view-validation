# KPI views: interface

The three KPI views are defined in `docs/kpi_definitions.md` and created by the SQL
files in `sql/kpi/`. The validation suite, the docs generator, the report and the job
all depend on the names and columns below, so any change to a KPI view has to keep
this interface (or change those consumers with it).

The SQL uses `{catalog}` like the files in `sql/gold/`; the runner replaces it with
`workspace` on Databricks. The KPI views read the gold base views
(`v_production_orders`, `v_inspections`, `v_scrap`, `v_customer_complaints`), not
silver, so they cover exactly the rows the base views are tested on.

## Required columns (the interface)

| View | Grain columns | Measure columns |
|---|---|---|
| `qkpi_gold.kpi_scrap_rate` | `month` (DATE, first of month), `plant`, `product_family` | `numerator`, `denominator`, `rate` |
| `qkpi_gold.kpi_first_pass_yield` | `month`, `plant`, `product_family` | `numerator`, `denominator`, `rate` |
| `qkpi_gold.kpi_complaint_rate` | `month`, `product_family` | `numerator`, `denominator`, `rate` |

`rate` must equal `numerator / denominator` and lie between 0 and 1. Return one row
per grain combination. Complaints carry no plant in the source, so the complaint rate
cannot be split by plant. That is a property of the data, and the report says so.

## Checks on the KPI views (see `tests/checks.py`)

- unique grain (no duplicate month/plant/family rows)
- no nulls in grain and measure columns
- `rate` between 0 and 1, and `rate = numerator / denominator` (within 1e-9)
- reconciliation against the base views. They follow from the
  definitions; if a definition changes, change `tests/checks.py` with it.
  - scrap rate: `sum(numerator)` = total `scrapped_quantity` in `v_scrap`;
    `sum(denominator)` = total `quantity_produced` in `v_production_orders`
  - FPY: `sum(denominator)` = number of distinct inspected orders in `v_inspections`
  - complaint rate: `sum(numerator)` = number of rows in `v_customer_complaints`

## Running them

`notebooks/03_views` runs `sql/gold/*.sql`, then every file in `sql/kpi/`.
Locally: `.venv/Scripts/python scripts/run_local.py` does the same on DuckDB.
