# Databricks notebook source
# MAGIC %md
# MAGIC # 07 · Monthly Q-KPI report
# MAGIC
# MAGIC Scrap rate, first pass yield and complaint rate by month, plant and product family, read from the three
# MAGIC KPI views. Rates are re-aggregated as `sum(numerator) / sum(denominator)`, never averaged.
# MAGIC Writes `results/qkpi_monthly_*.csv` and `docs/img/qkpi_report.png` into this Git folder.

# COMMAND ----------

import os, sys
sys.path.insert(0, os.path.abspath("../src"))
from qkpi.engine import SparkEngine
from qkpi.report import build_report, missing_views

dbutils.widgets.text("catalog", "workspace")
engine = SparkEngine(spark, dbutils.widgets.get("catalog"))

missing = missing_views(engine)
if missing:
    dbutils.notebook.exit(f"KPI views not created yet: {missing}. See docs/kpi_contract.md.")

tables = build_report(engine, "../results", "../docs/img/qkpi_report.png")

# COMMAND ----------

from PIL import Image
display(Image.open("../docs/img/qkpi_report.png"))

# COMMAND ----------

for (view, dim), df in tables.items():
    print(view, "by", dim or "total")
    display(df)
