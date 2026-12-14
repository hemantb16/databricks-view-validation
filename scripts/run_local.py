"""Run the whole pipeline locally on DuckDB, using the same SQL and Python as the notebooks.

    .venv/Scripts/python scripts/run_local.py

Writes local/workspace.duckdb (git-ignored) and the result files in results/.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from qkpi.engine import DuckEngine  # noqa: E402
from qkpi.bronze import load_bronze  # noqa: E402
from qkpi.validate import run_checks, save_results  # noqa: E402
from qkpi.export import export_results  # noqa: E402
from tests.checks import suite  # noqa: E402
from qkpi.docs import update_view_docs  # noqa: E402
from qkpi.classify import run_evaluation  # noqa: E402
from qkpi.report import build_report, missing_views  # noqa: E402


def run_sql_dir(engine, folder):
    for f in sorted((ROOT / folder).glob("*.sql")):
        engine.run_file(f)


def main():
    db = ROOT / "local" / "workspace.duckdb"
    db.unlink(missing_ok=True)
    engine = DuckEngine(db)
    counts, n_planted = load_bronze(engine)
    print("bronze:", counts, "planted:", n_planted)
    run_sql_dir(engine, "sql/silver")
    run_sql_dir(engine, "sql/gold")
    run_sql_dir(engine, "sql/kpi")
    save_results(engine, run_checks(engine, suite()))
    results, summary = export_results(engine, ROOT / "results")
    print(results.groupby(["layer", "status"]).size().to_string())
    print("docs updated:", update_view_docs(results, ROOT / "docs" / "views"))
    complaints = engine.query_df("SELECT * FROM {catalog}.qkpi_silver.customer_complaints ORDER BY complaint_id")
    print("AI evaluation:", run_evaluation(complaints, ROOT / "docs" / "eval" / "complaint_labels.csv",
                                           ROOT / "results"))
    if build_report(engine, ROOT / "results", ROOT / "docs" / "img" / "qkpi_report.png") is None:
        print("report skipped, KPI views missing:", missing_views(engine))
    return engine


if __name__ == "__main__":
    main()
