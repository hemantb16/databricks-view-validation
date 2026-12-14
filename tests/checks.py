"""The validation suite: which tests run against which object.

The same entity checks run on the raw bronze tables (to show they catch the planted problems)
and on the gold views (which must pass, because silver removed the problems).
KPI checks follow the interface in docs/kpi_contract.md.
"""
from qkpi.validate import custom, not_null, references, rule, same_rows_as, totals_match, unique

B, G = "qkpi_bronze", "qkpi_gold"
VIEW_SOURCE = {  # gold base view -> the silver table it must match row for row
    "v_production_orders": "qkpi_silver.production_orders",
    "v_inspections": "qkpi_silver.inspections",
    "v_scrap": "qkpi_silver.scrap",
    "v_customer_complaints": "qkpi_silver.customer_complaints",
}


def entity_checks(orders, inspections, scrap, complaints):
    """Checks that apply to the four entities, whether stored as bronze table or gold view."""
    return [
        unique(orders, ["order_id"]),
        not_null(orders, "order_id", ["order_id", "plant", "line", "product_family"]),
        rule(orders, "order_id", "quantity_produced > 0", "quantity_produced <= 0"),
        rule(orders, "order_id", "end_ts >= start_ts", "end_ts < start_ts"),

        unique(inspections, ["inspection_id"]),
        not_null(inspections, "inspection_id", ["inspection_id", "order_id", "result"]),
        rule(inspections, "inspection_id", "result in (pass, rework, fail)",
             "result NOT IN ('pass', 'rework', 'fail')"),
        references(inspections, "inspection_id", "order_id", orders, "order_id"),

        unique(scrap, ["scrap_id"]),
        not_null(scrap, "scrap_id", ["scrap_id", "order_id", "scrapped_quantity"]),
        rule(scrap, "scrap_id", "scrapped_quantity > 0", "scrapped_quantity <= 0"),
        references(scrap, "scrap_id", "order_id", orders, "order_id"),
        # Reconciliation: all scrap booked on an order may not exceed what the order produced.
        custom(scrap, "scrap_not_above_produced", "reconciliation",
               f"SELECT DISTINCT s.scrap_id FROM {{catalog}}.{scrap} s "
               f"JOIN (SELECT order_id, max(quantity_produced) AS q FROM {{catalog}}.{orders} GROUP BY order_id) o "
               f"ON s.order_id = o.order_id "
               f"JOIN (SELECT order_id, sum(scrapped_quantity) AS total FROM {{catalog}}.{scrap} GROUP BY order_id) t "
               f"ON s.order_id = t.order_id WHERE t.total > o.q"),

        unique(complaints, ["complaint_id"]),
        not_null(complaints, "complaint_id", ["complaint_id", "product_family", "complaint_date", "description"]),
    ]


def kpi_checks():
    grains = {
        "kpi_scrap_rate": ["month", "plant", "product_family"],
        "kpi_first_pass_yield": ["month", "plant", "product_family"],
        "kpi_complaint_rate": ["month", "product_family"],
    }
    checks = []
    for view, grain in grains.items():
        v = f"{G}.{view}"
        checks += [
            unique(v, grain),
            not_null(v, "concat_ws('|', " + ", ".join(f"CAST({c} AS STRING)" for c in grain) + ")",
                     grain + ["numerator", "denominator", "rate"]),
            rule(v, "CAST(month AS STRING)", "rate between 0 and 1", "rate < 0 OR rate > 1"),
            rule(v, "CAST(month AS STRING)", "rate = numerator / denominator",
                 "denominator = 0 OR abs(rate - numerator / denominator) > 1e-9", "reconciliation"),
        ]
    sv = "{catalog}.qkpi_gold"
    # Reconciliation against the base views. These assume the definitions in docs/kpi_contract.md;
    # change them here if the KPI definitions in docs/kpi_definitions.md differ.
    checks += [
        totals_match(f"{G}.kpi_scrap_rate", "total scrap = v_scrap", f"SELECT sum(numerator) FROM {sv}.kpi_scrap_rate",
                     f"SELECT sum(scrapped_quantity) FROM {sv}.v_scrap"),
        totals_match(f"{G}.kpi_scrap_rate", "total produced = v_production_orders",
                     f"SELECT sum(denominator) FROM {sv}.kpi_scrap_rate",
                     f"SELECT sum(quantity_produced) FROM {sv}.v_production_orders"),
        totals_match(f"{G}.kpi_first_pass_yield", "inspected orders = v_inspections",
                     f"SELECT sum(denominator) FROM {sv}.kpi_first_pass_yield",
                     f"SELECT count(DISTINCT order_id) FROM {sv}.v_inspections"),
        totals_match(f"{G}.kpi_complaint_rate", "total complaints = v_customer_complaints",
                     f"SELECT sum(numerator) FROM {sv}.kpi_complaint_rate",
                     f"SELECT count(*) FROM {sv}.v_customer_complaints"),
    ]
    return checks


def suite():
    bronze = entity_checks(f"{B}.production_orders", f"{B}.inspections", f"{B}.scrap", f"{B}.customer_complaints")
    gold = entity_checks(f"{G}.v_production_orders", f"{G}.v_inspections", f"{G}.v_scrap",
                         f"{G}.v_customer_complaints")
    row_counts = [same_rows_as(f"{G}.{v}", key, src) for (v, src), key in
                  zip(VIEW_SOURCE.items(), ["order_id", "inspection_id", "scrap_id", "complaint_id"])]
    return bronze + gold + row_counts + kpi_checks()
