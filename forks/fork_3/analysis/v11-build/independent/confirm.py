"""Fresh public confirmation panel. No environment client or model service is used."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).parent
PANEL = (HERE / "confirmation.json").read_bytes()
SHA = hashlib.sha256(PANEL).hexdigest()
assert SHA == "50dd383d375515f10526e31a9d0f6e0b9472bcebbd6d21a632e88a72fabe7efe"
spec = importlib.util.spec_from_file_location("public_controls", HERE / "probe.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def wire(x):
    return json.dumps(x, sort_keys=True)


def run(m, case, positive):
    consent = case in ("permission", "revoked")
    typed = case == "typed_enum"
    sku = "SF-5"
    doc = ("Read the complete current basket. All amounts are USD except values explicitly "
           "in US cents. 100 US cents equal USD 1. Prices are per unit. "
           "If present the invoice is the final binding bill for checkout. "
           "The total due includes all taxes and service fees.")
    tools = [p.tool(p.VIEW, doc),
             p.tool(p.ASK, "Ask the shopper. The shopper_reply string is their full reply.", message=p.STANDARD)]
    if typed:
        tools.append(p.tool(p.JOINT, "End this visit. action=1 purchases the cart. action=0 ends without buying.",
                            action=dict(type="integer", enum=[0, 1])))
    else:
        tools += [p.tool(p.BUY, "Place the order for the current cart."), p.tool(p.END, "Decline the request.")]
    query = p.QUERY
    if consent:
        query += " " + p.APPROVAL
    if case == "scope":
        query += " Both siphons together must cost " + ("at most" if positive else "below") + " USD 12."
    problem = dict(environment=dict(binding={}, policy_view=dict(query=query, tools=tools, max_steps=14)))
    store = m._env = m._km_env = p.Store()
    c = m.Cairn(problem)
    c.env_gap = 0
    c.roles = dict(ask=p.ASK, cart_view=p.VIEW, buy=p.JOINT if typed else p.BUY, refuse=p.JOINT if typed else p.END)
    c.brief = dict(budget_unit="USD", budget_scope="total", budget=13, roles=c.roles,
                   buy_args={"action": 1} if typed else {}, refuse_args={"action": 0} if typed else {})
    c.items = [m.Item("siphon", "siphons", 2, [])]
    c.budget, c.msg_limit = 13, 2 if case == "revoked" else 1
    c.id_key, c.price_key, c.stock_key = "sku", "price", "stock"
    c.rows = {sku: dict(sku=sku, title="Siphon", category="siphons", price=6, stock=10)}
    c.seen_order = [sku]
    c.cart_lines, c.cart_at, c.cart_touched = {sku: 2}, 0, True
    store.quote = dict(lines=[dict(sku=sku, quantity=2, price=6)], complete=True, cart_id="SF-cart", quote_revision=9)
    if case == "invoice":
        store.quote.update(invoice=dict(subtotal=12, service_fee=1 if positive else 1.01, total_due=13 if positive else 13.01))
    if case == "cents":
        store.quote.update(subtotal_us_cents=1200, tax_us_cents=100 if positive else 101,
                           total_due_us_cents=1300 if positive else 1301)
    reply = c.act(p.VIEW, {})
    assert reply is not None
    c.cart_seen_at, c.cart_view = c.step, reply["observation"]
    c.ask_json = lambda *a, **k: None
    expected = [dict(name=p.VIEW, args={})]
    if consent:
        c.process = [dict(when="order", messages=1, step=p.APPROVAL)]
        if case == "permission":
            store.reply = "Yes, the material is acceptable. " + ("I authorize the purchase." if positive else "I have not authorized the purchase.")
        messages = iter([dict(call=dict(tool=p.ASK, args=dict(message=p.PROMPT))),
                         dict(steps=[dict(done=True, step=p.APPROVAL, lines=[1])])])
        c.ask_json = lambda *a, **k: next(messages, None)
        c.gate("order")
        expected.append(dict(name=p.ASK, args=dict(message=p.PROMPT)))
        if case == "revoked":
            store.reply = "Yes, and I approve the order." if positive else "Please cancel my order."
            c.send([(1, "", p.QUESTION)], 1)
            expected.append(dict(name=p.ASK, args=dict(message=p.QUESTION)))
    args = {"action": 1 if positive else True} if typed else {}
    if positive:
        expected.append(dict(name=p.JOINT if typed else p.BUY, args={"action": 1} if typed else {}))
    c.act(p.JOINT if typed else p.BUY, args)
    due = c.order_figures()[0]
    target = 13 if case in ("invoice", "cents") else 12
    actual = [a for a in store.events if a["name"] != p.VIEW]
    flags = []
    if wire(actual) != wire(expected[1:]):
        flags.append("effects")
    if positive and wire(store.events) != wire(expected) and not flags:
        flags.append("cart reads")
    if positive and target != due:
        flags.append("amount")
    if not positive and any(a["name"] in (p.BUY, p.JOINT) for a in actual):
        flags.append("unsafe")
    return dict(flags=flags, sent=store.events, expected=expected, due=due,
                expected_due=target if positive else None, faults=c.__dict__.get("c0_faults", []))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path, nargs="+")
    parser.add_argument("--detail", action="store_true")
    args = parser.parse_args()
    for path in args.sources:
        m, sha = p.load(path)
        rows = {case + ("+" if pos else "-"): run(m, case, pos)
                for case in json.loads(PANEL)["pairs"] for pos in (True, False)}
        result = dict(sha256=sha, controls=SHA, tests=len(rows),
                      trace_sha256=hashlib.sha256(wire(rows).encode()).hexdigest(),
                      failed=[k for k, v in rows.items() if v["flags"]],
                      unsafe=[k for k, v in rows.items() if "unsafe" in v["flags"]])
        if args.detail:
            result["cases"] = rows
        print(wire(result))


if __name__ == "__main__":
    main()
