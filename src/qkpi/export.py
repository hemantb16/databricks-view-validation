"""Write the latest run's results as CSV files in results/, so docs and README read real numbers from the repo."""
from pathlib import Path

from qkpi.validate import detection_table

LAYER_TABLES = {
    "bronze": ["production_orders", "inspections", "scrap", "customer_complaints"],
    "silver": ["production_orders", "inspections", "scrap", "customer_complaints", "quarantine"],
    "gold": ["v_production_orders", "v_inspections", "v_scrap", "v_customer_complaints",
             "kpi_scrap_rate", "kpi_first_pass_yield", "kpi_complaint_rate"],
}


def latest_results(engine):
    return engine.query_df("""
        SELECT * FROM {catalog}.qkpi_quality.test_results
        WHERE run_id = (SELECT max_by(run_id, run_ts) FROM {catalog}.qkpi_quality.test_results)
        ORDER BY layer, object_name, test_name""")


def export_results(engine, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    results = latest_results(engine)
    results.to_csv(out / "test_results_latest.csv", index=False)

    manifest = engine.query_df("SELECT * FROM {catalog}.qkpi_quality.planted_problems ORDER BY ALL")
    quarantine = engine.query_df("SELECT * FROM {catalog}.qkpi_silver.quarantine")
    detail, summary = detection_table(manifest, results, quarantine)
    detail.to_csv(out / "planted_problems.csv", index=False)
    summary.to_csv(out / "detection_summary.csv", index=False)

    engine.query_df("SELECT * FROM {catalog}.qkpi_quality.cleaning_log ORDER BY ALL").to_csv(
        out / "cleaning_log.csv", index=False)

    counts = []
    for layer, objs in LAYER_TABLES.items():
        for o in objs:
            t = f"{{catalog}}.qkpi_{layer}.{o}"
            if engine.exists(t):
                counts.append({"layer": layer, "object": o, "rows": engine.sql(f"SELECT count(*) FROM {t}")[0][0]})
    import pandas as pd
    pd.DataFrame(counts).to_csv(out / "row_counts.csv", index=False)
    return results, summary
