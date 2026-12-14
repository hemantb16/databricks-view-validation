# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · Generate synthetic data into bronze
# MAGIC
# MAGIC Generates 12 months of production-quality data (fixed seed) with deliberate data problems,
# MAGIC and writes it as managed **Delta tables** in Unity Catalog schema `qkpi_bronze`.
# MAGIC
# MAGIC *Delta Lake* is the table format: Parquet files plus a transaction log, which gives ACID writes,
# MAGIC schema enforcement and time travel (`DESCRIBE HISTORY`, `VERSION AS OF`).
# MAGIC Every planted problem is listed in `qkpi_quality.planted_problems`, so step 5 can prove which test found it.

# COMMAND ----------

import os, sys
sys.path.insert(0, os.path.abspath("../src"))  # Git folder: notebook's cwd is its own folder

from qkpi.engine import SparkEngine
from qkpi.bronze import load_bronze

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("seed", "42")
engine = SparkEngine(spark, dbutils.widgets.get("catalog"))

# COMMAND ----------

counts, n_planted = load_bronze(engine, seed=int(dbutils.widgets.get("seed")))
print(counts, "planted problems:", n_planted)

# COMMAND ----------

display(spark.sql(f"""
  SELECT table_name, problem_type, count(*) AS n
  FROM {engine.catalog}.qkpi_quality.planted_problems
  GROUP BY ALL ORDER BY ALL"""))
