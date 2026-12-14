"""Fill the generated blocks of README.md from the CSV files in results/.

Every number in the README comes from these files, which the pipeline run writes.
Text outside the <!-- gen:NAME:start/end --> markers is written by hand.

    .venv/Scripts/python scripts/build_readme.py
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def md(df):
    cols = list(df.columns)
    rows = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    rows += ["| " + " | ".join("" if pd.isna(v) else str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(rows)


def blocks():
    tr = pd.read_csv(RES / "test_results_latest.csv", keep_default_na=False, dtype={"run_id": str})  # "null" is a category name
    r0 = tr.iloc[0]
    run = f"Run `{r0.run_id}` on **{r0.engine}**, {str(r0.run_ts)[:19]} UTC."
    b = {}
    b["run"] = run

    rc = pd.read_csv(RES / "row_counts.csv")
    b["rows"] = md(rc)

    summary = tr.pivot_table(index="layer", columns="status", values="test_name", aggfunc="count", fill_value=0)
    b["tests"] = (f"{len(tr)} tests in this run.\n\n" + md(summary.reset_index()) +
                  "\n\nFailing bronze tests (expected: bronze holds the planted problems):\n\n" +
                  md(tr[(tr.layer == "bronze") & (tr.status == "fail")][["object_name", "test_name", "category", "failing_rows"]]))

    det = pd.read_csv(RES / "detection_summary.csv")
    b["detection"] = (f"{det.caught_by_tests.sum()} of {det.planted.sum()} planted problems caught by at least one "
                      f"bronze test; {det.removed_in_silver.sum()} of {det.planted.sum()} removed by a silver rule.\n\n"
                      + md(det))
    b["cleaning"] = md(pd.read_csv(RES / "cleaning_log.csv"))

    if (RES / "ai_eval_summary.csv").exists():
        ai = ("Evaluated on the 100 reference labels, assigned from each description alone without the generator's category. `generator_answer_key` shows how often the "
              "labels agree with the category the generator intended.\n\n" + md(pd.read_csv(RES / "ai_eval_summary.csv")))
        prefix = "ai_eval"
    else:
        ai = ("**Hand labels not done yet.** Until they are, this is the check against the generator's own "
              "categories on the same 100 rows. It shows the code works; it is not the final evaluation.\n\n"
              + md(pd.read_csv(RES / "ai_eval_answer_key_summary.csv")))
        prefix = "ai_eval_answer_key"
    avail = RES / "ai_classify_availability.txt"
    ai += "\n\nDatabricks `ai_classify`: " + (avail.read_text().strip() if avail.exists()
                                             else "not probed yet (run `notebooks/06_classify_complaints`).")
    names = {"keyword": "keyword baseline", "ai_classify": "Databricks ai_classify", "tfidf_lr": "TF-IDF + logistic regression"}
    for key, title in names.items():
        f = RES / f"{prefix}_confusion_{key}.csv"
        if f.exists():  # ai_classify exists only after a Databricks run
            cm = pd.read_csv(f, index_col=0).reset_index().rename(columns={"index": ""})
            ai += f"\n\nConfusion matrix, {title} (rows = label, columns = predicted):\n\n" + md(cm)
    err = pd.read_csv(RES / f"{prefix}_errors.csv")
    ai += "\n\nExample errors (up to 5 per classifier):\n\n" + (md(err) if len(err) else "none")
    b["ai"] = ai

    img = ROOT / "docs" / "img" / "qkpi_report.png"
    b["report"] = ("![Monthly Q-KPI report](docs/img/qkpi_report.png)" if img.exists() else
                   "Not generated yet: the three KPI views (`docs/kpi_contract.md`) do not exist in this run.")
    shots = sorted((ROOT / "docs" / "img" / "screenshots").glob("*.png"))
    b["screenshots"] = "\n\n".join(f"![{p.stem}](docs/img/screenshots/{p.name})" for p in shots) or \
        "None yet; add PNGs to `docs/img/screenshots/` after a Databricks run and rebuild."
    return b


def main():
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    for name, content in blocks().items():
        start, end = f"<!-- gen:{name}:start -->", f"<!-- gen:{name}:end -->"
        assert start in text, f"marker {start} missing from README"
        text = re.sub(re.escape(start) + ".*?" + re.escape(end), lambda _: f"{start}\n{content}\n{end}", text, flags=re.S)
    path.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
