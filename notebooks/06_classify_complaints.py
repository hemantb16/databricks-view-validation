# Databricks notebook source
# MAGIC %md
# MAGIC # 06 · Classify complaint descriptions
# MAGIC
# MAGIC Compares three classifiers on 100 complaints with reference labels (`docs/eval/complaint_labels.csv`):
# MAGIC 1. **keyword**: hand-written word list (baseline)
# MAGIC 2. **tfidf_lr**: scikit-learn TF-IDF + logistic regression, trained on the other complaints with the
# MAGIC    generator's categories (runs on serverless CPU, no model service needed)
# MAGIC 3. **ai_classify**: Databricks AI Function on a Databricks-hosted model, *only if this workspace allows it*.
# MAGIC    Free Edition documents "certain models not available" without a list, so the notebook probes it and
# MAGIC    records the outcome instead of assuming. Free Edition has no payment method, so it cannot bill.
# MAGIC
# MAGIC First run (no labels yet) writes the label sheet; fill it, commit, pull, and run again.

# COMMAND ----------

import os, sys
sys.path.insert(0, os.path.abspath("../src"))
import pandas as pd
from qkpi.engine import SparkEngine
from qkpi.classify import run_evaluation
from qkpi.generate import CATEGORIES

dbutils.widgets.text("catalog", "workspace")
engine = SparkEngine(spark, dbutils.widgets.get("catalog"))
LABELS = ", ".join(f"'{c}'" for c in CATEGORIES)

# COMMAND ----------

# Probe: is ai_classify usable in this workspace?
try:
    probe = spark.sql(f"SELECT ai_classify('Oil is dripping from the seal', array({LABELS})) AS p").first().p
    availability = f"ai_classify available; probe answered {probe!r}"
except Exception as e:
    availability = "ai_classify not available: " + str(e).splitlines()[0][:300]
print(availability)
with open("../results/ai_classify_availability.txt", "w", newline="\n") as f:
    f.write(availability + "\n")


def ai_predict(texts):
    spark.createDataFrame(pd.DataFrame({"i": range(len(texts)), "t": texts})).createOrReplaceTempView("eval_texts")
    rows = spark.sql(f"SELECT i, ai_classify(t, array({LABELS})) AS p FROM eval_texts ORDER BY i").collect()
    return [str(r.p) if r.p in CATEGORIES else "unclassified" for r in rows]

# COMMAND ----------

complaints = engine.query_df("SELECT * FROM {catalog}.qkpi_silver.customer_complaints ORDER BY complaint_id")
status = run_evaluation(complaints, "../docs/eval/complaint_labels.csv", "../results",
                        ai_predict if availability.startswith("ai_classify available") else None)
print(status)
display(pd.read_csv("../results/ai_eval_summary.csv" if status.startswith("evaluated")
                    else "../results/ai_eval_answer_key_summary.csv"))
