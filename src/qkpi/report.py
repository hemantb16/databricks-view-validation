"""Step 8: monthly Q-KPI report from the three KPI views (tables as CSV, one PNG of small multiples).

Rates are re-aggregated as sum(numerator) / sum(denominator), never as an average of rates:
averaging would give a small plant the same weight as a big one.
"""
from pathlib import Path

import pandas as pd

KPIS = {  # view -> (title, dimensions it can be split by)
    "kpi_scrap_rate": ("Scrap rate", ["plant", "product_family"]),
    "kpi_first_pass_yield": ("First pass yield", ["plant", "product_family"]),
    "kpi_complaint_rate": ("Complaint rate", ["product_family"]),  # complaints carry no plant
}
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600"]  # fixed categorical order (validated palette)
INK, MUTED = "#1f1f1f", "#8a8a8a"


def missing_views(engine):
    return [v for v in KPIS if not engine.exists(f"{{catalog}}.qkpi_gold.{v}")]


def monthly(engine, view, dim=None):
    by = f", {dim}" if dim else ""
    return engine.query_df(f"""
        SELECT month{by}, sum(numerator) AS numerator, sum(denominator) AS denominator,
               sum(numerator) / sum(denominator) AS rate
        FROM {{catalog}}.qkpi_gold.{view} GROUP BY month{by} ORDER BY month{by}""")


def build_report(engine, out_dir, img_path):
    """Writes results/qkpi_monthly_*.csv and the chart; returns None if a KPI view is missing."""
    if missing_views(engine):
        return None
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = Path(out_dir)
    tables = {}
    for view, (title, dims) in KPIS.items():
        for dim in [None] + dims:
            df = monthly(engine, view, dim)
            df.to_csv(out / f"qkpi_monthly_{view}_{dim or 'total'}.csv", index=False, lineterminator="\n")
            tables[(view, dim)] = df

    panels = [("kpi_scrap_rate", "plant"), ("kpi_first_pass_yield", "plant"), ("kpi_complaint_rate", "product_family")]
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), dpi=150)
    for ax, (view, dim) in zip(axes, panels):
        df = tables[(view, dim)]
        df["month"] = pd.to_datetime(df["month"])
        ends = []
        for color, (name, g) in zip(SERIES, df.groupby(dim, sort=True)):
            ax.plot(g.month, g.rate, color=color, lw=2)
            ends.append([g.rate.iloc[-1], name.replace("PLANT_", "").replace("_", " ").lower(), g.month.iloc[-1]])
        # Spread end labels so they never overlap: at least 6 % of the y-range apart.
        lo, hi = df.rate.min(), df.rate.max()
        gap = (hi - lo) * 0.06
        ends.sort()
        for i in range(1, len(ends)):
            ends[i][0] = max(ends[i][0], ends[i - 1][0] + gap)
        for y, label, x in ends:
            ax.annotate(label, (x, y), xytext=(4, 0), textcoords="offset points", va="center", fontsize=8, color=INK)
        ax.set_title(f"{KPIS[view][0]} by {dim.replace('_', ' ')}", loc="left", fontsize=10, color=INK)
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=1 if view != "kpi_complaint_rate" else 3))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b"))
        ax.grid(axis="y", color="#e6e6e6", lw=0.6)
        for s in ["top", "right", "left"]:
            ax.spines[s].set_visible(False)
        ax.tick_params(colors=MUTED, labelsize=8, length=0)
        ax.margins(x=0.02)
    fig.tight_layout(w_pad=4)
    Path(img_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(img_path, facecolor="white")
    plt.close(fig)
    return tables
