# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Build silver tables
# MAGIC
# MAGIC Runs `sql/silver/*.sql` in order. Each file tags every bronze row with the first cleaning rule it breaks;
# MAGIC clean rows become the silver Delta table, the rest go to `qkpi_silver.quarantine`.
# MAGIC Rules and reasons: `docs/cleaning_rules.md`.

# COMMAND ----------

import os, sys, glob
sys.path.insert(0, os.path.abspath("../src"))
from qkpi.engine import SparkEngine

dbutils.widgets.text("catalog", "workspace")
engine = SparkEngine(spark, dbutils.widgets.get("catalog"))

for f in sorted(glob.glob("../sql/silver/*.sql")):
    print("running", f)
    engine.run_file(f)

# COMMAND ----------

display(engine.query_df("SELECT * FROM {catalog}.qkpi_quality.cleaning_log ORDER BY ALL"))
