# Databricks notebook source
# MAGIC %md
# MAGIC # 03 · Create gold views
# MAGIC
# MAGIC Runs `sql/gold/*.sql` (base views), then `sql/kpi/*.sql` (the three KPI views, written by Hemant).
# MAGIC A view stores only its SQL; it is evaluated on every query, so it always reflects current silver data.
# MAGIC See `docs/views_vs_tables.md`.

# COMMAND ----------

import os, sys, glob
sys.path.insert(0, os.path.abspath("../src"))
from qkpi.engine import SparkEngine

dbutils.widgets.text("catalog", "workspace")
engine = SparkEngine(spark, dbutils.widgets.get("catalog"))

for f in sorted(glob.glob("../sql/gold/*.sql")) + sorted(glob.glob("../sql/kpi/*.sql")):
    print("running", f)
    engine.run_file(f)

# COMMAND ----------

display(spark.sql(f"SHOW VIEWS IN {engine.catalog}.qkpi_gold"))
