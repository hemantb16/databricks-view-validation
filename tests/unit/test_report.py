from qkpi.engine import DuckEngine
from qkpi.report import build_report, missing_views


def test_report_reaggregates_rates_and_draws(tmp_path):
    e = DuckEngine(tmp_path / "t.duckdb")
    e.create_schemas()
    assert len(missing_views(e)) == 3 and build_report(e, tmp_path, tmp_path / "r.png") is None
    # Literal stand-in rows (not KPI logic): a small and a big plant in one month.
    rows = "(DATE '2025-01-01', 'P1', 'f1', 1, 10, 0.1), (DATE '2025-01-01', 'P2', 'f1', 1, 90, 0.0111)"
    for v in ["kpi_scrap_rate", "kpi_first_pass_yield"]:
        e.sql(f"CREATE VIEW {{catalog}}.qkpi_gold.{v} AS SELECT * FROM (VALUES {rows}) "
              "t(month, plant, product_family, numerator, denominator, rate)")
    e.sql("CREATE VIEW {catalog}.qkpi_gold.kpi_complaint_rate AS SELECT month, product_family, numerator, "
          f"denominator, rate FROM (VALUES {rows}) t(month, plant, product_family, numerator, denominator, rate)")
    tables = build_report(e, tmp_path, tmp_path / "r.png")
    assert tables[("kpi_scrap_rate", None)].rate.iloc[0] == 2 / 100  # weighted, not mean of 0.1 and 0.0111
    assert (tmp_path / "r.png").stat().st_size > 0
