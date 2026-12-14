"""Synthetic production-quality data for a fictional hydraulic components manufacturer.

`generate(seed)` returns clean-looking source tables with deliberate problems planted in
them, plus a manifest listing every planted problem (table, key, problem type).
Same seed -> identical output, so every number in the README can be reproduced.
"""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

YEAR_START = datetime(2025, 1, 1)
PLANTS = {"PLANT_NORTH": ["N1", "N2", "N3"], "PLANT_SOUTH": ["S1", "S2"], "PLANT_EAST": ["E1", "E2", "E3"]}
FAMILIES = ["gear_pump", "control_valve", "cylinder", "hose_assembly"]
# Each plant/family pair gets its own defect tendency so the KPIs differ between groups.
PLANT_QUALITY = {"PLANT_NORTH": 0.0, "PLANT_SOUTH": 0.03, "PLANT_EAST": 0.015}
FAMILY_QUALITY = {"gear_pump": 0.01, "control_valve": 0.025, "cylinder": 0.0, "hose_assembly": 0.02}
SHIFTS = ["early", "late", "night"]

DEFECT_CODES = {  # inspection defect code -> complaint category it corresponds to
    "D01": "leakage", "D02": "dimensional", "D03": "surface_damage",
    "D04": "noise_vibration", "D05": "pressure_loss",
}
SCRAP_REASONS = ["S01_machining_error", "S02_material_defect", "S03_handling_damage", "S04_setup_scrap"]
CATEGORIES = list(DEFECT_CODES.values())

# Complaint texts: several phrasings per category, some without the obvious keyword,
# so a keyword rule cannot get everything right.
PHRASES = {
    "leakage": [
        "oil is leaking from the {part}", "the {part} leaks after a few hours of use",
        "found a puddle of hydraulic fluid under the unit", "seal at the {part} is weeping oil",
        "fluid drips from the connection even when tightened", "oil film all over the housing after first run",
    ],
    "dimensional": [
        "the {part} does not fit the mounting holes", "thread does not match the drawing",
        "bore diameter is out of tolerance", "flange is a few millimetres too wide for our frame",
        "could not assemble, the shaft is too thick", "length differs from the specification sheet",
    ],
    "surface_damage": [
        "deep scratches on the {part}", "paint is chipped on delivery", "rod surface shows rust spots",
        "dents on the housing, looks like transport damage", "coating peels off near the {part}",
        "visible marks and gouges on the polished area",
    ],
    "noise_vibration": [
        "loud whining noise during operation", "the {part} vibrates strongly at full speed",
        "rattling sound when the system starts", "machine shakes once the pump is under load",
        "humming gets louder every week", "knocking noise at low temperature",
    ],
    "pressure_loss": [
        "system cannot hold pressure", "pressure drops slowly when the valve is closed",
        "the {part} does not reach rated pressure", "cylinder sinks under load over time",
        "output force too weak, gauge shows low bar", "lift arm drifts down when idle",
    ],
}
PARTS = {"gear_pump": "pump", "control_valve": "valve", "cylinder": "cylinder", "hose_assembly": "hose fitting"}
OPENERS = ["", "Customer reports: ", "Field service note: ", "Dear support, ", "Urgent: ", "Complaint from site: "]
# Context sentences that name ANOTHER category's symptom while ruling it out, as real complaints do.
DISTRACTORS = {
    "leakage": " No oil leaks visible.", "dimensional": " Dimensions were checked and fit.",
    "surface_damage": " Paint and surface look fine.", "noise_vibration": " No unusual noise.",
    "pressure_loss": " Pressure reading was normal at start-up.",
}
CLOSERS = ["", " Please advise.", " Unit was installed last month.", " Second time this happened.",
           " We need a replacement quickly.", " Photos attached in the portal."]


def _orders(rng, n_orders):
    rows = []
    for i in range(1, n_orders + 1):
        plant = rng.choice(list(PLANTS))
        start = YEAR_START + timedelta(minutes=int(rng.integers(0, 365 * 24 * 60 - 24 * 60)))
        rows.append({
            "order_id": f"PO{i:06d}",
            "plant": plant,
            "line": rng.choice(PLANTS[plant]),
            "product_family": rng.choice(FAMILIES),
            "quantity_produced": int(rng.integers(50, 501)),
            "start_ts": start,
            "end_ts": start + timedelta(minutes=int(rng.integers(120, 12 * 60))),
        })
    return pd.DataFrame(rows).sort_values("start_ts", ignore_index=True)


def _inspections(rng, orders):
    rows, n = [], 0
    for o in orders.itertuples():
        p_bad = 0.07 + PLANT_QUALITY[o.plant] + FAMILY_QUALITY[o.product_family]
        result = rng.choice(["pass", "rework", "fail"], p=[1 - p_bad, p_bad * 0.65, p_bad * 0.35])
        ts = o.end_ts + timedelta(minutes=int(rng.integers(10, 240)))
        n += 1
        rows.append(_insp(rng, n, o.order_id, result, ts))
        if result == "rework":  # reworked orders are inspected again; most pass the second time
            n += 1
            second = rng.choice(["pass", "fail"], p=[0.9, 0.1])
            rows.append(_insp(rng, n, o.order_id, second, ts + timedelta(hours=int(rng.integers(4, 48)))))
    return pd.DataFrame(rows)


def _insp(rng, n, order_id, result, ts):
    return {
        "inspection_id": f"IN{n:07d}",
        "order_id": order_id,
        "inspection_ts": ts,
        "result": result,
        "defect_code": None if result == "pass" else rng.choice(list(DEFECT_CODES)),
        "inspector_shift": rng.choice(SHIFTS),
    }


def _scrap(rng, orders):
    rows, n = [], 0
    for o in orders.itertuples():
        p_scrap = 0.25 + 3 * (PLANT_QUALITY[o.plant] + FAMILY_QUALITY[o.product_family])
        for _ in range(rng.binomial(2, p_scrap / 2)):  # 0, 1 or 2 scrap bookings per order
            n += 1
            rows.append({
                "scrap_id": f"SC{n:06d}",
                "order_id": o.order_id,
                "scrapped_quantity": int(max(1, rng.integers(1, max(2, o.quantity_produced // 12)))),
                "reason_code": rng.choice(SCRAP_REASONS),
            })
    return pd.DataFrame(rows)


def _complaints(rng, orders, n_complaints):
    weights = np.array([1 + 20 * FAMILY_QUALITY[f] for f in orders.product_family]) * orders.quantity_produced
    picked = orders.iloc[rng.choice(len(orders), n_complaints, p=weights / weights.sum())]
    rows = []
    for i, o in enumerate(picked.itertuples(), 1):
        cat = rng.choice(CATEGORIES)
        text = rng.choice(PHRASES[cat]).format(part=PARTS[o.product_family])
        text = rng.choice(OPENERS) + text[0].upper() + text[1:] + "."
        if rng.random() < 0.3:
            text += DISTRACTORS[rng.choice([c for c in CATEGORIES if c != cat])]
        text += rng.choice(CLOSERS)
        rows.append({
            "complaint_id": f"CC{i:05d}",
            "product_family": o.product_family,
            "complaint_date": (o.end_ts + timedelta(days=int(rng.integers(14, 120)))).date(),
            "description": text,
            "true_category": cat,
        })
    df = pd.DataFrame(rows)
    # Complaints after the year end belong to next year's extract; keep the 12-month window.
    return df[df.complaint_date < (YEAR_START + timedelta(days=365)).date()].sort_values(
        "complaint_date", ignore_index=True)


def _plant(rng, tables, manifest):
    """Insert deliberate data problems and record each one in the manifest."""
    def log(table, key, problem, detail):
        manifest.append({"table_name": table, "record_key": key, "problem_type": problem, "detail": detail})

    def pick(df, k):
        return sorted(rng.choice(len(df), k, replace=False))

    o, i, s, c = (tables[t] for t in ["production_orders", "inspections", "scrap", "customer_complaints"])
    # Problems are planted on disjoint rows so each row has exactly one known problem.
    rows = pick(o, 49)
    null_plant, neg_qty, bad_dates, scrap_gt, dup_orders = rows[:8], rows[8:14], rows[14:23], rows[23:28], rows[28:43]

    for r in null_plant:
        o.loc[r, "plant"] = None
        log("production_orders", o.order_id[r], "null_key_attribute", "plant is null")
    for r in neg_qty:
        o.loc[r, "quantity_produced"] = -o.quantity_produced[r]
        log("production_orders", o.order_id[r], "negative_quantity", "quantity_produced < 0")
    for r in bad_dates:
        o.loc[r, ["start_ts", "end_ts"]] = [o.end_ts[r], o.start_ts[r]]
        log("production_orders", o.order_id[r], "dates_out_of_order", "end_ts before start_ts")
    for r in scrap_gt:
        n = len(s) + 1
        s.loc[len(s)] = [f"SC{n:06d}", o.order_id[r], int(o.quantity_produced[r]) + 40, "S02_material_defect"]
        log("scrap", f"SC{n:06d}", "scrap_exceeds_produced", "scrapped_quantity > order quantity_produced")
    dups = o.iloc[dup_orders]
    for k in dups.order_id:
        log("production_orders", k, "duplicate", "exact duplicate row")

    ir = pick(i, 26)
    for r in ir[:6]:
        i.loc[r, "result"] = None
        log("inspections", i.inspection_id[r], "null_key_attribute", "result is null")
    for j, r in enumerate(ir[6:18]):
        i.loc[r, "order_id"] = f"PO9{j:05d}"
        log("inspections", i.inspection_id[r], "orphan_key", "order_id not in production_orders")
    idups = i.iloc[ir[18:26]]
    for k in idups.inspection_id:
        log("inspections", k, "duplicate", "exact duplicate row")

    sr = pick(s.iloc[:-5], 11)  # leave the scrap_exceeds_produced rows alone
    for j, r in enumerate(sr[:7]):
        s.loc[r, "order_id"] = f"PO8{j:05d}"
        log("scrap", s.scrap_id[r], "orphan_key", "order_id not in production_orders")
    for r in sr[7:]:
        s.loc[r, "scrapped_quantity"] = -s.scrapped_quantity[r]
        log("scrap", s.scrap_id[r], "negative_quantity", "scrapped_quantity < 0")

    for r in pick(c, 5):
        c.loc[r, "product_family"] = None
        log("customer_complaints", c.complaint_id[r], "null_key_attribute", "product_family is null")

    tables["production_orders"] = pd.concat([o, dups]).sample(frac=1, random_state=1).reset_index(drop=True)
    tables["inspections"] = pd.concat([i, idups]).sample(frac=1, random_state=2).reset_index(drop=True)


def generate(seed=42, n_orders=6000, n_complaints=1400):
    rng = np.random.default_rng(seed)
    orders = _orders(rng, n_orders)
    tables = {
        "production_orders": orders,
        "inspections": _inspections(rng, orders),
        "scrap": _scrap(rng, orders),
        "customer_complaints": _complaints(rng, orders, n_complaints),
    }
    manifest = []
    _plant(rng, tables, manifest)
    for df in tables.values():  # numpy strings -> plain Python objects for Spark
        for col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].map(lambda v: v.item() if hasattr(v, "item") else v)
    return tables, pd.DataFrame(manifest)
