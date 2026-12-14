# Databricks View Validation & Quality KPI Framework

A fictional manufacturer of hydraulic components tracks production quality across
three plants and four product families. This project takes twelve months of synthetic
data through bronze and silver Delta tables into SQL views, then tests every view
with a reusable validation suite, documents the views, and reports three quality KPIs:
scrap rate, first pass yield and complaint rate. It also evaluates a classifier for
free-text customer complaints.

It runs in **Databricks Free Edition**. The same SQL also runs locally on DuckDB, so
the pipeline can be checked without a workspace.

Numbers in this file are filled in by `scripts/build_readme.py` from the CSV files in
`results/`, which the pipeline writes. None is typed by hand.

<!-- gen:run:start -->
Run `521e98343651` on **Databricks (Spark SQL, Delta)**, 2026-12-14 16:03:52 UTC.
<!-- gen:run:end -->

The same code also runs locally on DuckDB, and the two runs reconcile exactly: all 50
tests have the same status, failing-row count and failing keys, and the detection
table and all eight monthly KPI tables are identical.

## Architecture

```mermaid
flowchart LR
    G[Generator<br/>seeded synthetic data<br/>+ planted problems] --> B[(Bronze<br/>raw Delta tables)]
    G --> M[(planted_problems<br/>manifest)]
    B --> S[(Silver<br/>cleaned tables)]
    B --> Q[(Quarantine<br/>rejected rows + rule)]
    S --> V[Gold views<br/>base views + KPI views]
    B --> T{Validation suite<br/>tests/checks.py}
    V --> T
    T --> R[(test_results)]
    R --> D[docs/views/*.md<br/>latest test status]
    R --> X[Detection table]
    M --> X
    V --> P[Monthly Q-KPI report]
    S --> C[Complaint classifier<br/>evaluation]
```

| Layer | Unity Catalog schema | What it holds |
|---|---|---|
| Bronze | `workspace.qkpi_bronze` | source rows exactly as delivered, plus `_ingested_at` |
| Silver | `workspace.qkpi_silver` | rows that passed every cleaning rule; `quarantine` lists the rest |
| Gold | `workspace.qkpi_gold` | views: four base views and the three KPI views |
| Quality | `workspace.qkpi_quality` | `planted_problems`, `cleaning_log`, `test_results` |

Row counts per object:

<!-- gen:rows:start -->
| layer | object | rows |
|---|---|---|
| bronze | production_orders | 6015 |
| bronze | inspections | 6367 |
| bronze | scrap | 1991 |
| bronze | customer_complaints | 1142 |
| silver | production_orders | 5977 |
| silver | inspections | 6315 |
| silver | scrap | 1966 |
| silver | customer_complaints | 1137 |
| silver | quarantine | 120 |
| gold | v_production_orders | 5977 |
| gold | v_inspections | 6315 |
| gold | v_scrap | 1966 |
| gold | v_customer_complaints | 1137 |
| gold | kpi_scrap_rate | 144 |
| gold | kpi_first_pass_yield | 144 |
| gold | kpi_complaint_rate | 48 |
<!-- gen:rows:end -->

## Planted data problems and what caught them

The generator plants duplicates, nulls, orphan keys, negative quantities, reversed
timestamps and scrap above the produced quantity, and records every one of them by
key in `qkpi_quality.planted_problems`. The same checks run on bronze (where they
must fail) and on the gold views (where they must pass). Because every test stores
the keys of the rows that failed, each planted problem can be matched to the test
that found it, and to the silver rule that removed it.

<!-- gen:detection:start -->
85 of 85 planted problems caught by at least one bronze test; 85 of 85 removed by a silver rule.

| table_name | problem_type | planted | caught_by_tests | test_names | removed_in_silver | silver_rule |
|---|---|---|---|---|---|---|
| customer_complaints | null_key_attribute | 5 | 5 | not_null(complaint_id, product_family, complaint_date, description) | 5 | R02_missing_attribute |
| inspections | duplicate | 8 | 8 | unique(inspection_id) | 8 | R01_duplicate |
| inspections | null_key_attribute | 6 | 6 | not_null(inspection_id, order_id, result) | 6 | R02_missing_attribute |
| inspections | orphan_key | 12 | 12 | references(order_id -> production_orders.order_id) | 12 | R06_orphan_order |
| production_orders | dates_out_of_order | 9 | 9 | end_ts >= start_ts | 9 | R04_dates_out_of_order |
| production_orders | duplicate | 15 | 15 | unique(order_id) | 15 | R01_duplicate |
| production_orders | negative_quantity | 6 | 6 | quantity_produced > 0 | 6 | R03_non_positive_qty |
| production_orders | null_key_attribute | 8 | 8 | not_null(order_id, plant, line, product_family) | 8 | R02_missing_attribute |
| scrap | negative_quantity | 4 | 4 | scrapped_quantity > 0 | 4 | R03_non_positive_qty |
| scrap | orphan_key | 7 | 7 | references(order_id -> production_orders.order_id) | 7 | R06_orphan_order |
| scrap | scrap_exceeds_produced | 5 | 5 | scrap_not_above_produced | 5 | R07_scrap_exceeds_order |
<!-- gen:detection:end -->

Silver cleaning rules (`docs/cleaning_rules.md`) and the rows each one quarantined:

<!-- gen:cleaning:start -->
| source_table | reject_reason | rows_quarantined |
|---|---|---|
| customer_complaints | R02_missing_attribute | 5 |
| inspections | R01_duplicate | 8 |
| inspections | R02_missing_attribute | 6 |
| inspections | R06_orphan_order | 38 |
| production_orders | R01_duplicate | 15 |
| production_orders | R02_missing_attribute | 8 |
| production_orders | R03_non_positive_qty | 6 |
| production_orders | R04_dates_out_of_order | 9 |
| scrap | R03_non_positive_qty | 4 |
| scrap | R06_orphan_order | 16 |
| scrap | R07_scrap_exceeds_order | 5 |
<!-- gen:cleaning:end -->

## Test results

Each check is a SQL query that returns the failing rows. Categories: row count vs
source, nulls on key columns, uniqueness, referential integrity, reconciliation
(scrap never above produced, KPI totals equal the base views), and business rules
(rates between 0 and 1). Results are appended to the Delta table
`qkpi_quality.test_results` with view name, test name, status, number of failing
rows, failing keys and run timestamp. `skipped` means the object does not exist
yet. The KPI checks wait for the KPI views (see below).

<!-- gen:tests:start -->
50 tests in this run.

| layer | fail | pass |
|---|---|---|
| bronze | 11 | 4 |
| gold | 0 | 35 |

Failing bronze tests (expected: bronze holds the planted problems):

| object_name | test_name | category | failing_rows |
|---|---|---|---|
| qkpi_bronze.production_orders | unique(order_id) | uniqueness | 15 |
| qkpi_bronze.production_orders | not_null(order_id, plant, line, product_family) |  | 8 |
| qkpi_bronze.production_orders | quantity_produced > 0 | business_rule | 6 |
| qkpi_bronze.production_orders | end_ts >= start_ts | business_rule | 9 |
| qkpi_bronze.inspections | unique(inspection_id) | uniqueness | 8 |
| qkpi_bronze.inspections | not_null(inspection_id, order_id, result) |  | 6 |
| qkpi_bronze.inspections | references(order_id -> production_orders.order_id) | referential | 12 |
| qkpi_bronze.scrap | scrapped_quantity > 0 | business_rule | 4 |
| qkpi_bronze.scrap | references(order_id -> production_orders.order_id) | referential | 7 |
| qkpi_bronze.scrap | scrap_not_above_produced | reconciliation | 9 |
| qkpi_bronze.customer_complaints | not_null(complaint_id, product_family, complaint_date, description) |  | 5 |
<!-- gen:tests:end -->

## Complaint classification

The complaint descriptions are classified into five defect categories by three
methods: a hand-written keyword list (baseline), TF-IDF with logistic regression
from scikit-learn (trained on the complaints outside the evaluation set), and the
Databricks AI Function `ai_classify`. The Free Edition docs say "certain models
not available" without listing them, so the notebook probes `ai_classify` first
and records the outcome. It worked in Free Edition at no cost.

How to read the results: `ai_classify` gets its score zero-shot, with no training
data at all. TF-IDF scores higher only because it was trained on complaints written
from the same small set of phrasings as the test set. On real customer text, where
phrasings do not repeat, that advantage would largely disappear. The keyword list
fails mostly on complaints that describe a symptom without the obvious word
("lift arm drifts down") or mention another category only to rule it out
("no oil leaks visible"). All of `ai_classify`'s errors are the same confusion:
pressure loss described as movement ("cylinder sinks under load", "lift arm drifts
down") is read as a dimensional problem. Adding a short description to each
category label would be the first thing to try.

<!-- gen:ai:start -->
Evaluated on the 100 reference labels, assigned from each description alone without the generator's category. `generator_answer_key` shows how often the labels agree with the category the generator intended.

| classifier | n | correct | accuracy |
|---|---|---|---|
| keyword | 100 | 58 | 0.58 |
| tfidf_lr | 100 | 100 | 1.0 |
| ai_classify | 100 | 94 | 0.94 |
| generator_answer_key | 100 | 100 | 1.0 |

Databricks `ai_classify`: ai_classify available in Databricks Free Edition (run of 2026-12-14); accuracy row taken from notebooks/06_classify_complaints on Databricks.

Confusion matrix, keyword baseline (rows = label, columns = predicted):

|  | leakage | dimensional | surface_damage | noise_vibration | pressure_loss | unclassified |
|---|---|---|---|---|---|---|
| true:leakage | 15 | 0 | 0 | 0 | 0 | 1 |
| true:dimensional | 3 | 7 | 1 | 1 | 1 | 9 |
| true:surface_damage | 4 | 2 | 12 | 0 | 1 | 3 |
| true:noise_vibration | 2 | 0 | 1 | 14 | 0 | 2 |
| true:pressure_loss | 1 | 4 | 1 | 1 | 10 | 4 |
| true:unclassified | 0 | 0 | 0 | 0 | 0 | 0 |

Confusion matrix, Databricks ai_classify (rows = label, columns = predicted):

|  | leakage | dimensional | surface_damage | noise_vibration | pressure_loss | unclassified |
|---|---|---|---|---|---|---|
| true:leakage | 16 | 0 | 0 | 0 | 0 | 0 |
| true:dimensional | 0 | 22 | 0 | 0 | 0 | 0 |
| true:surface_damage | 0 | 0 | 22 | 0 | 0 | 0 |
| true:noise_vibration | 0 | 0 | 0 | 19 | 0 | 0 |
| true:pressure_loss | 0 | 6 | 0 | 0 | 15 | 0 |
| true:unclassified | 0 | 0 | 0 | 0 | 0 | 0 |

Confusion matrix, TF-IDF + logistic regression (rows = label, columns = predicted):

|  | leakage | dimensional | surface_damage | noise_vibration | pressure_loss | unclassified |
|---|---|---|---|---|---|---|
| true:leakage | 16 | 0 | 0 | 0 | 0 | 0 |
| true:dimensional | 0 | 22 | 0 | 0 | 0 | 0 |
| true:surface_damage | 0 | 0 | 22 | 0 | 0 | 0 |
| true:noise_vibration | 0 | 0 | 0 | 19 | 0 | 0 |
| true:pressure_loss | 0 | 0 | 0 | 0 | 21 | 0 |
| true:unclassified | 0 | 0 | 0 | 0 | 0 | 0 |

Example errors (up to 5 per classifier):

| classifier | description | label | predicted |
|---|---|---|---|
| keyword | Complaint from site: Dents on the housing, looks like transport damage. No oil leaks visible. Second time this happened. | surface_damage | leakage |
| keyword | Dear support, Length differs from the specification sheet. | dimensional | unclassified |
| keyword | Customer reports: Lift arm drifts down when idle. | pressure_loss | unclassified |
| keyword | Dear support, Cylinder sinks under load over time. Dimensions were checked and fit. Unit was installed last month. | pressure_loss | dimensional |
| keyword | Customer reports: The valve vibrates strongly at full speed. No oil leaks visible. Photos attached in the portal. | noise_vibration | leakage |
| ai_classify | Dear support, Cylinder sinks under load over time. Dimensions were checked and fit. Unit was installed last month. | pressure_loss | dimensional |
| ai_classify | Customer reports: Cylinder sinks under load over time. Photos attached in the portal. | pressure_loss | dimensional |
| ai_classify | Field service note: Lift arm drifts down when idle. Paint and surface look fine. We need a replacement quickly. | pressure_loss | dimensional |
| ai_classify | Dear support, Cylinder sinks under load over time. No unusual noise. Please advise. | pressure_loss | dimensional |
| ai_classify | Urgent: Cylinder sinks under load over time. Second time this happened. | pressure_loss | dimensional |
<!-- gen:ai:end -->

## Monthly Q-KPI report

<!-- gen:report:start -->
![Monthly Q-KPI report](docs/img/qkpi_report.png)
<!-- gen:report:end -->

The refresh runs as the Databricks job `qkpi_refresh` (silver → views → validate →
export → report), with a schedule for 06:00 on the 1st of every month (currently paused; resume it under Schedules & Triggers). The validate task
stops the job if any gold test fails, so a broken view never reaches the report. The
first run succeeded on Free Edition, every task green (screenshots 6 and 7 below). Setup and the dashboard
option: `docs/report_and_job.md`.

## Screenshots

<!-- gen:screenshots:start -->
![1_planted_problems](docs/img/screenshots/1_planted_problems.png)

![2_cleaning_log](docs/img/screenshots/2_cleaning_log.png)

![3_gold_views](docs/img/screenshots/3_gold_views.png)

![4_classifier_accuracy](docs/img/screenshots/4_classifier_accuracy.png)

![5_qkpi_report](docs/img/screenshots/5_qkpi_report.png)

![6_job_run](docs/img/screenshots/6_job_run.png)

![7_job_tasks](docs/img/screenshots/7_job_tasks.png)
<!-- gen:screenshots:end -->

## KPI definitions

Full definitions and edge cases: `docs/kpi_definitions.md`. SQL: `sql/kpi/`.

| KPI | Numerator | Denominator | Grain |
|---|---|---|---|
| Scrap rate | scrapped units | units produced | order month × plant × product family |
| First pass yield | orders whose first inspection passed | orders inspected | order month × plant × product family |
| Complaint rate | complaints received | units produced in the same month | month × product family |

An order counts in the month it started. Rates are combined across rows as
`sum(numerator) / sum(denominator)`, never as an average of rates.

## Run it in Databricks Free Edition

1. Connect this repo as a Git folder: `docs/databricks_setup.md`.
2. Run `notebooks/01_generate_bronze` once, then `02_silver`, `03_views`,
   `04_validate`, `05_export_results`, `06_classify_complaints` and `07_qkpi_report`.
   Each takes a `catalog` widget, defaulting to `workspace`.
3. Commit the updated `results/` and `docs/` from the Git folder, then run
   `scripts/build_readme.py` (locally or in a notebook cell) to refresh this file.

## Run it locally

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python scripts/run_local.py
.venv/Scripts/python scripts/build_readme.py
.venv/Scripts/python -m pytest
```

DuckDB stands in for Spark. One attached database file plays the role of the
`workspace` catalog, so the SQL files run unchanged. The two engines are wrapped in
`src/qkpi/engine.py`.

## Limitations

- **Synthetic data.** Complaint texts are built from a small set of phrasings, so a
  trained text model finds them much easier than real customer text. Defect rates are
  made up so that groups differ, and they are not industry figures.
- **Complaint rate warm-up.** Complaints arrive weeks after production, and the data
  starts in January with no earlier production, so the complaint rate climbs from near
  zero over the first months. That is an effect of where the data starts, not a quality
  trend.
- **Free Edition.** Serverless only, with a daily compute quota (compute stops for
  the day when it is exceeded), one 2X-Small SQL warehouse, at most 5 concurrent job
  tasks, and an unlisted set of hosted models. The data is kept small for this reason.
- **Free Edition data use.** Databricks may use data in Free Edition workspaces, which
  is one reason every row here is generated by code.

## Sources and licences

All data is generated by `src/qkpi/generate.py` (seed 42). No external dataset is used.
Software, all from PyPI: pandas, NumPy, scikit-learn (BSD-3-Clause), DuckDB (MIT),
matplotlib (matplotlib licence, BSD-style), pytest (MIT). Databricks Free Edition
is a free hosted service, with no payment method attached.
