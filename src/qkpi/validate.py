"""Reusable data tests: each check is a SQL query that returns the FAILING rows (first column = row key).

0 rows returned -> pass. The keys of the failing rows are stored, so a failure can be traced to
records, and step 5 can prove which planted problem each test caught.
"""
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

import pandas as pd

MAX_KEYS = 500  # failing keys stored per test; the count is always exact


@dataclass
class Check:
    object_name: str  # schema.object without catalog, e.g. qkpi_gold.v_scrap
    test_name: str
    category: str     # row_count | null | uniqueness | referential | reconciliation | business_rule
    sql: str


def _t(obj):
    return f"{{catalog}}.{obj}"


# ---- check builders: one per test type -------------------------------------------------------

def not_null(obj, key, cols):
    cond = " OR ".join(f"{c} IS NULL" for c in cols)
    return Check(obj, f"not_null({', '.join(cols)})", "null", f"SELECT {key} FROM {_t(obj)} WHERE {cond}")


def unique(obj, cols):
    k = ", ".join(cols)
    as_text = ", ".join(f"CAST({c} AS STRING)" for c in cols)
    return Check(obj, f"unique({k})", "uniqueness",
                 f"SELECT concat_ws('|', {as_text}) FROM {_t(obj)} GROUP BY {k} HAVING count(*) > 1")


def references(obj, key, fk, parent, pk):
    return Check(obj, f"references({fk} -> {parent.split('.')[-1]}.{pk})", "referential",
                 f"SELECT c.{key} FROM {_t(obj)} c LEFT JOIN {_t(parent)} p ON c.{fk} = p.{pk} "
                 f"WHERE c.{fk} IS NOT NULL AND p.{pk} IS NULL")


def same_rows_as(obj, key, source):
    """Row count vs source: the view must contain exactly the source's keys (as a multiset)."""
    return Check(obj, f"row_count_matches({source.split('.')[-1]})", "row_count",
                 f"(SELECT {key} FROM {_t(source)} EXCEPT ALL SELECT {key} FROM {_t(obj)}) "
                 f"UNION ALL (SELECT {key} FROM {_t(obj)} EXCEPT ALL SELECT {key} FROM {_t(source)})")


def rule(obj, key, name, bad_condition, category="business_rule"):
    return Check(obj, name, category, f"SELECT {key} FROM {_t(obj)} WHERE {bad_condition}")


def custom(obj, name, category, sql):
    return Check(obj, name, category, sql)


def totals_match(obj, name, left_sql, right_sql, tolerance=1e-6):
    """Reconciliation: two scalar queries must agree. Fails with one row showing both values."""
    return Check(obj, name, "reconciliation",
                 f"SELECT concat('view=', CAST(l.v AS STRING), ' base=', CAST(r.v AS STRING)) "
                 f"FROM ({left_sql}) l(v) CROSS JOIN ({right_sql}) r(v) "
                 f"WHERE l.v IS NULL OR r.v IS NULL OR abs(l.v - r.v) > {tolerance}")


# ---- runner -------------------------------------------------------------------------------------

def run_checks(engine, checks):
    """Run every check and return one result row per check as a DataFrame (not yet saved)."""
    run_id = uuid.uuid4().hex[:12]
    run_ts = datetime.now(timezone.utc).replace(tzinfo=None)
    rows = []
    for c in checks:
        status, keys, msg = "pass", [], None
        if not engine.exists(_t(c.object_name)):
            status, msg = "skipped", "object does not exist"
        else:
            try:
                keys = [r[0] for r in engine.sql(c.sql)]
                status = "fail" if keys else "pass"
            except Exception as e:  # a broken view must show up in the results, not stop the run
                status, msg = "error", str(e).splitlines()[0][:300]
        rows.append({
            "run_id": run_id, "run_ts": run_ts, "engine": engine.name,
            "object_name": c.object_name, "layer": c.object_name.split(".")[0].replace("qkpi_", ""),
            "test_name": c.test_name, "category": c.category, "status": status,
            "failing_rows": len(keys),
            "failing_keys": ",".join(str(k) for k in keys[:MAX_KEYS]) or None,
            "message": msg,
        })
    return pd.DataFrame(rows)


def save_results(engine, results):
    engine.write(results, "{catalog}.qkpi_quality.test_results", mode="append")


def detection_table(manifest, results, quarantine):
    """For every planted problem: which bronze test(s) failed on that record, and which silver rule removed it."""
    bronze = results[(results.layer == "bronze") & (results.status == "fail")]
    caught = {}
    for r in bronze.itertuples():
        table = r.object_name.split(".")[1]
        for k in (r.failing_keys or "").split(","):
            caught.setdefault((table, k), set()).add(r.test_name)
    rules = {(q.source_table, q.record_key): q.reject_reason for q in quarantine.itertuples()}
    m = manifest.copy()
    m["caught_by"] = [", ".join(sorted(caught.get((t, k), []))) for t, k in zip(m.table_name, m.record_key)]
    m["quarantined_by"] = [rules.get((t, k)) for t, k in zip(m.table_name, m.record_key)]
    summary = (m.assign(caught=m.caught_by != "", quarantined=m.quarantined_by.notna())
               .groupby(["table_name", "problem_type"])
               .agg(planted=("record_key", "size"), caught_by_tests=("caught", "sum"),
                    test_names=("caught_by", lambda s: "; ".join(sorted({x for x in s if x}))),
                    removed_in_silver=("quarantined", "sum"),
                    silver_rule=("quarantined_by", lambda s: "; ".join(sorted({x for x in s if x}))))
               .reset_index())
    return m, summary
