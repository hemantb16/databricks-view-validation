# Databricks notebook source
# MAGIC %md
# MAGIC # 04 · Validate bronze tables and gold views
# MAGIC
# MAGIC Runs the suite in `tests/checks.py`: row counts vs source, nulls on key columns, uniqueness,
# MAGIC referential integrity, reconciliation (scrap never above produced, KPI totals = base views) and
# MAGIC business rules (rates between 0 and 1). Every check is a SQL query returning the failing rows.
# MAGIC Results are appended to the Delta table `qkpi_quality.test_results`, one row per test per run.
# MAGIC
# MAGIC Bronze is expected to **fail** (it holds the planted problems); gold views are expected to **pass**.

# COMMAND ----------

import os, sys
sys.path.insert(0, os.path.abspath("../src"))
sys.path.insert(0, os.path.abspath(".."))  # for tests/checks.py
from qkpi.engine import SparkEngine
from qkpi.validate import run_checks, save_results
from tests.checks import suite

dbutils.widgets.text("catalog", "workspace")
engine = SparkEngine(spark, dbutils.widgets.get("catalog"))

results = run_checks(engine, suite())
save_results(engine, results)
display(results.groupby(["layer", "status"]).size().reset_index(name="tests"))

# COMMAND ----------

# Gold must be clean: fail the job run if any gold test fails or errors (skipped = KPI view not written yet).
bad = results[(results.layer == "gold") & results.status.isin(["fail", "error"])]
display(results)
assert bad.empty, f"{len(bad)} gold tests failed:\n{bad[['object_name', 'test_name', 'status']]}"
