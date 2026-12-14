# Databricks View Validation & Quality KPI Framework

Synthetic production-quality data for a hydraulic components manufacturer,
built into bronze/silver tables and SQL views in Databricks Free Edition,
with a reusable validation suite, generated view documentation, a complaint
classifier and a monthly quality KPI report.

## Layout

| Folder | Contents |
|---|---|
| `notebooks/` | Databricks notebooks, exported as `.py` source |
| `sql/` | silver, gold (view) and KPI SQL |
| `src/qkpi/` | Python shared by notebooks and the local run |
| `tests/` | the validation checks run against every view, plus unit tests |
| `docs/` | backlog, setup, cleaning rules, KPI contract, one page per view |

See `docs/databricks_setup.md` for connecting the repo to Databricks.
