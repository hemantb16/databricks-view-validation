from qkpi.generate import generate


def test_same_seed_same_data():
    a, ma = generate(7)
    b, mb = generate(7)
    assert all(a[k].equals(b[k]) for k in a) and ma.equals(mb)


def test_every_planted_problem_is_really_in_the_data():
    t, m = generate()
    o = t["production_orders"]
    for row in m.itertuples():
        if row.problem_type == "duplicate":
            key = "order_id" if row.table_name == "production_orders" else "inspection_id"
            assert (t[row.table_name][key] == row.record_key).sum() == 2
    neg = m[(m.table_name == "production_orders") & (m.problem_type == "negative_quantity")]
    assert (o[o.order_id.isin(neg.record_key)].quantity_produced < 0).all()
    assert not m.duplicated(["table_name", "record_key"]).any()  # one problem per row
