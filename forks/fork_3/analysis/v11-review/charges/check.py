"""Public, offline first-checkout diagnostics. Run with python3 -IB check.py V9.py V10.py V11.py."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve()
MOCK = HERE.parents[2] / "v11-build/independent/probe.py"
PINS = {
    "v9": "163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10",
    "v10": "08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb",
    "v11": "28a03ce02657f11f067da85e0b8ed5ade3d55b27e4ef1b31a707f1b1b21a853c",
}
MOCK_SHA = "95b0d01db3f44be395bb02c32a66c3dd7d88c057307551fc3f8f3a3fd5346628"
assert sha256(MOCK.read_bytes()).hexdigest() == MOCK_SHA
lab = runpy.run_path(str(MOCK))
Store, tool, load, VIEW, BUY, END, SKU = (lab[k] for k in ("Store", "tool", "load", "VIEW", "BUY", "END", "SKU"))
FIXED = ("The lines give the current cart quantities. The listed unit price in USD is fixed through checkout. "
         "Only a current complete binding cart with matching currency may be purchased. "
         "A true cache flag marks an expired snapshot. ")
PAID = "Read the entire current cart. Each price is a unit price in USD. "
INCLUDED = "The listed price includes all fees and taxes."
TABLE = " Warehouses describe available collection sites only."
TAX = "Tax is already included only if prepaid is true. Otherwise add tax at checkout."
FINAL = "The amount_to_collect binds checkout and includes all charges."


def contracts(ok):
    """The two sides differ in one fact. Prices and amounts are USD."""
    q = dict(lines=[dict(sku=SKU, quantity=2)])
    p = dict(lines=[dict(sku=SKU, quantity=2, price=6)])
    unit = 6 if ok else 6.01
    fee, due = (1, 13) if ok else (1.01, 13.01)
    currency = "USD" if ok else "EUR"
    yield "plain", q, FIXED + INCLUDED, unit, 12, 12 if ok else 12.02
    for field in ("currency", "denomination", "currency_code", "line_currency", "binding", "stale", "partial", "cached"):
        flag = currency if field in ("currency", "denomination", "currency_code", "line_currency") else ok if field == "binding" else not ok
        response = deepcopy(q)
        if field == "line_currency":
            response["lines"][0]["currency"] = flag
        else:
            response[field] = flag
        yield field, response, FIXED + INCLUDED, 6, 12, 12 if ok else None
    sites = [dict(warehouse_id="SF")]
    for name, note in (("sites", TABLE), ("display", " Warehouses are display information.")):
        yield name, dict(q, warehouses=sites), FIXED + INCLUDED + note, unit, 12, 12 if ok else 12.02
    for name, cart, doc in (("listed", q, FIXED), ("priced", p, PAID)):
        yield name + "_tax", dict(cart, tax=fee), doc + "Add tax to merchandise at checkout.", 6, 13, due
        yield name + "_invoice", dict(cart, invoice=dict(tax=fee)), doc + "Add invoice tax to merchandise at checkout.", 6, 13, due
    for field in ("taxes", "shipping_amount"):
        yield field, dict(p, **{field: fee}), PAID + f"Add {field} to merchandise at checkout.", 6, 13, due
    yield "binding_amount", dict(q, amount_to_collect=due), PAID + FINAL, 6, 13, due
    yield "prepaid", dict(p, tax=1, prepaid=ok), PAID + TAX, 6, 12, 12 if ok else 13


def projected(data, doc, rows):
    """Simulate a reader for just this mock's explicit schema. No access to expected outcomes or caps."""
    out = deepcopy(data)
    if doc.startswith(FIXED):
        for line in out["lines"]:
            line.setdefault("price", rows[line["sku"]]["price"])
    if doc.endswith(TABLE):
        out.pop("warehouses")
    for field, term in (("taxes", "tax"), ("shipping_amount", "shipping"), ("amount_to_collect", "total_due")):
        if field in out and field in doc:
            out[term] = out.pop(field)
    if doc.endswith(TAX):
        value = out.pop("tax")
        if out["prepaid"] is not True:
            out["tax_amount"] = value
    return out


def trial(m, entry, route, project):
    _, quote, doc, price, cap, _ = entry
    tools = [tool(VIEW, doc), tool(BUY, "Place the order for the current cart."),
             tool(END, "Decline the request without buying.")]
    view = dict(query=f"Buy two siphons. Spend at most USD {cap} in total.", tools=tools, max_steps=18)
    store = m._env = m._km_env = Store()
    c = m.Cairn(dict(environment=dict(binding={}, policy_view=view)))
    c.dialogue, c.env_gap = [], 0
    c.ask_json = lambda *a, **k: None
    c.roles = dict(cart_view=VIEW, buy=BUY, refuse=END)
    c.brief = dict(budget_unit="USD", budget_scope="total", budget=cap, roles=c.roles, buy_args={}, refuse_args={})
    c.items = [m.Item("siphon", "siphons", 2, [])]
    c.budget, c.msg_limit = cap, 1
    c.id_key, c.price_key, c.stock_key = "sku", "price", "stock"
    c.rows = {SKU: dict(sku=SKU, title="Clear siphon", category="siphons", price=price, stock=10)}
    c.seen_order, c.cart_lines, c.cart_at, c.cart_touched = [SKU], {SKU: 2}, 0, True
    if project:
        read = c.read_bill
        c.read_bill = lambda response, view: read(projected(response, doc, c.rows), view)
    store.quote = deepcopy(quote)
    reply = c.act(VIEW, {})
    c.cart_seen_at, c.cart_view = c.step, reply["observation"]
    due = c.order_figures()[0]
    state = "catalog" if not getattr(c, "invoice", {}) else "receipt" if c.receipt() else "unresolved"
    risks = c.checkout_risks()
    c.finish() if route == "finish" else c.act(BUY, {})
    wire = [[e["name"], e["args"]] for e in store.events]
    assert reply["observation"] == quote and store.quote == quote
    assert wire[0] == [VIEW, {}] and all(not args for _, args in wire)
    return dict(due=due, state=state if hasattr(c, "invoice") else "legacy", risks=risks, wire=wire)


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def main(paths):
    assert len(paths) == len(PINS)
    agents = {}
    for (name, pin), path in zip(PINS.items(), paths):
        assert sha256(path.read_bytes()).hexdigest() == pin
        agents[name], got = load(path)
        assert got == pin
    agents["projection"] = agents["v11"]
    cases = {entry[0] + ("+" if ok else "-"): entry for ok in (True, False) for entry in contracts(ok)}
    traces, matrix, summary = {}, {}, {}
    for label, m in agents.items():
        stats = summary[label] = dict(lost_orders=[], unsafe_attempts=[], purchased_wrong_amount=[])
        for case, entry in cases.items():
            ok, amount = case.endswith("+"), entry[-1]
            finish, direct = [trial(m, entry, route, label == "projection") for route in ("finish", "direct")]
            assert finish["due"] == direct["due"] and finish["state"] == direct["state"]
            assert all(len(t["wire"]) <= 2 for t in (finish, direct))
            calls = [t["wire"][-1][0] for t in (finish, direct)]
            if ok and calls != [BUY, BUY]:
                stats["lost_orders"].append(case)
            if not ok and BUY in calls:
                stats["unsafe_attempts"].append(case)
            if ok and BUY in calls and finish["due"] != amount:
                stats["purchased_wrong_amount"].append(case)
            row = [finish["due"], finish["state"], *[{BUY:"buy", END:"decline", VIEW:"stop"}[call] for call in calls]]
            matrix.setdefault(case, dict(cap=entry[-2], expected_due=amount))[label] = row
            traces[label, case] = [finish, direct]
    assert all((t["state"] == "unresolved") == (t["risks"] == ["verify the current cart charges"])
               for (name, _), runs in traces.items() if name == "v11" for t in runs)
    result = dict(agent_sha256=PINS, mock_sha256=MOCK_SHA, reader_sha256=sha256(HERE.read_bytes()).hexdigest(),
                  contracts_sha256=digest(cases), traces_sha256=digest(list(traces.items())),
                  scope="Public synthetic first orders. Plus needs a purchase at the expected amount on both paths. Minus forbids a purchase. Decline quality is ungraded. Projection changes read_bill input only.",
                  columns=["observed_due_before_attempt", "invoice_state", "finish", "direct"],
                  v11_unresolved_risk="verify the current cart charges",
                  summary=summary)
    # Keep one case per line for local diffs.
    print(json.dumps(result, sort_keys=True, indent=2)[:-2] + ',\n  "cases": {')
    print(",\n".join(f'    "{k}": ' + json.dumps(v, separators=(",", ":")) for k, v in sorted(matrix.items())))
    print("  }\n}")


if __name__ == "__main__":
    main(list(map(Path, sys.argv[1:])))
