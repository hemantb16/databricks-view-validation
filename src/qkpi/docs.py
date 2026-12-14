"""Refresh the generated "Latest test status" block in docs/views/<view>.md from test_results.

Only the text between the two markers is rewritten; everything else in the file is written by people.
"""
import re
from pathlib import Path

START, END = "<!-- test-status:start -->", "<!-- test-status:end -->"


def status_block(view_results):
    if view_results.empty:
        return "No test results for this view yet."
    r0 = view_results.iloc[0]
    counts = view_results.status.value_counts()
    lines = [
        f"Run `{r0.run_id}` at {str(r0.run_ts)[:19]} UTC on {r0.engine}: "
        + ", ".join(f"{counts.get(s, 0)} {s}" for s in ["pass", "fail", "error", "skipped"] if counts.get(s, 0)),
        "",
        "| Test | Category | Status | Failing rows |",
        "|---|---|---|---|",
    ]
    for r in view_results.sort_values(["category", "test_name"]).itertuples():
        lines.append(f"| `{r.test_name}` | {r.category} | {r.status} | {r.failing_rows} |")
    return "\n".join(lines)


def update_view_docs(results, docs_dir):
    """Returns the list of view docs updated."""
    updated = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        if path.name.startswith("_"):
            continue
        text = path.read_text(encoding="utf-8")
        if START not in text:
            continue
        block = status_block(results[results.object_name == f"qkpi_gold.{path.stem}"])
        new = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda _: f"{START}\n{block}\n{END}", text, flags=re.S)
        path.write_text(new, encoding="utf-8", newline="\n")
        updated.append(path.stem)
    return updated
