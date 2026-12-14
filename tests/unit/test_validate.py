from qkpi.engine import DuckEngine
from qkpi.validate import not_null, rule, run_checks, totals_match, unique


def test_checks_report_failing_keys_and_statuses(tmp_path):
    e = DuckEngine(tmp_path / "t.duckdb")
    e.create_schemas()
    # A hand-made KPI-shaped view with one duplicate grain row and one rate above 1.
    e.sql("""CREATE VIEW {catalog}.qkpi_gold.fake_kpi AS SELECT * FROM (VALUES
              (DATE '2025-01-01', 'A', 1, 4, 0.25), (DATE '2025-01-01', 'A', 1, 4, 0.25),
              (DATE '2025-02-01', 'B', 5, 4, 1.25)) t(month, grp, numerator, denominator, rate)""")
    v = "qkpi_gold.fake_kpi"
    r = run_checks(e, [
        unique(v, ["month", "grp"]),
        rule(v, "CAST(month AS STRING)", "rate 0..1", "rate < 0 OR rate > 1"),
        not_null(v, "grp", ["grp"]),
        totals_match(v, "sum numerator = 7", "SELECT sum(numerator) FROM {catalog}.qkpi_gold.fake_kpi", "SELECT 7"),
        rule("qkpi_gold.missing", "x", "anything", "1=1"),
        rule(v, "x", "broken sql", "no_such_column > 0"),
    ]).set_index("test_name")
    assert r.loc["unique(month, grp)", ["status", "failing_keys"]].tolist() == ["fail", "2025-01-01|A"]
    assert r.loc["rate 0..1", "failing_keys"] == "2025-02-01"
    assert r.loc["not_null(grp)", "status"] == "pass"
    assert r.loc["sum numerator = 7", "status"] == "pass"
    assert r.loc["anything", "status"] == "skipped"
    assert r.loc["broken sql", "status"] == "error"
