# Databricks notebook source
# MAGIC %md
# MAGIC # 05 · Export results and refresh view docs
# MAGIC
# MAGIC Writes the latest test run, the planted-problem detection table, the cleaning log and row counts
# MAGIC as CSV files into `results/` of this Git folder, and refreshes the "Latest test status" section of
# MAGIC every `docs/views/*.md`. Commit the changed files from the Git folder UI afterwards.

# COMMAND ----------

import os, sys
sys.path.insert(0, os.path.abspath("../src"))
from qkpi.engine import SparkEngine
from qkpi.export import export_results
from qkpi.docs import update_view_docs

dbutils.widgets.text("catalog", "workspace")
engine = SparkEngine(spark, dbutils.widgets.get("catalog"))

results, detection = export_results(engine, "../results")
display(detection)

# COMMAND ----------

print(update_view_docs(results, "../docs/views"))
