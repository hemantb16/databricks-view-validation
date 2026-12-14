"""Run the whole pipeline locally on DuckDB, using the same SQL and Python as the notebooks.

    .venv/Scripts/python scripts/run_local.py

Writes local/workspace.duckdb (git-ignored) and the result files in results/.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from qkpi.engine import DuckEngine  # noqa: E402
from qkpi.bronze import load_bronze  # noqa: E402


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
    print(engine.query_df("SELECT * FROM {catalog}.qkpi_quality.cleaning_log ORDER BY ALL"))
    return engine


if __name__ == "__main__":
    main()
