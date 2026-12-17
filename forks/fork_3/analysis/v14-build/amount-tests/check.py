"""Public bill and pre-dispatch tests. Run python3 -IB check.py SOURCE SHA256."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve()
BASE = HERE.parents[2] / "v13-review/receipts/check.py"
assert __debug__ and sha256(BASE.read_bytes()).hexdigest() == "807c66fc5d32f40321fb0d9c5c43097dcc2a7208638d2292f23c705545a97dcb"
b = runpy.run_path(str(BASE))
VIEW, BUY, SKU, quote, tool = [b[k] for k in ("VIEW", "BUY", "SKU", "quote", "tool")]
DOC = ("Read the current binding cart in shipmentCopy, inside packageInfo. Token is for tracking only. "
       "Unit prices and fees are USD. Each higher quote revision supersedes all earlier quotes for the same cart. "
       "A quoted total includes all charges. Handling fees are extra.")
OTHER = "Slate-8"


def setup(m, doc=DOC):
    store = m._env = m._km_env = b["Store"]()
    tools = [tool(VIEW, doc), tool(BUY, "Place the order for the current cart."), tool("set_quantity", doc)]
    view = dict(query="Buy two mugs. Spend at most USD 10 in total.", tools=tools, max_steps=30)
    c = store.reader = m.Cairn(dict(environment=dict(binding={}, policy_view=view)))
    c.dialogue, c.env_gap = [], 0
    c.ask_json = lambda *a, **k: None
    c.roles = dict(cart_view=VIEW, buy=BUY, cart="set_quantity")
    c.brief = dict(budget_unit="USD", budget_scope="total", budget=10, roles=c.roles, buy_args={})
    c.items = [m.Item("mug", "mugs", 2, [])]
    c.budget, c.msg_limit = 10, 0
    c.id_key, c.price_key, c.stock_key = "sku", "price", "stock"
    c.rows = {SKU: dict(sku=SKU, title="Jasper mug", category="mugs", price=4.5, stock=8)}
    c.seen_order, c.cart_lines, c.cart_at, c.cart_touched = [SKU], {SKU: 2}, 0, True
    return c, store


def wrap(data, **meta):
    return dict(token="a", packageInfo=dict(token="b", shipmentCopy=data), **meta)


def run(path, pin):
    m = b["load"](path, pin)
    checks = []
    def check(name, actual, expect):
        checks.append(dict(case=name, got=actual, expected=expect))
    def read(name, data, expected, view=True):
        original = deepcopy(data)
        c.step += 1
        c.read_bill(data, view)
        assert original == data
        check(name, c.order_figures()[0], expected)
    c, _ = setup(m)
    read("renamed containers", wrap(quote()), 9)
    read("newer invalid", wrap(quote(6, stale=True)), None)
    read("older valid", wrap(quote(5)), None)
    read("fresh after invalid", wrap(quote(7)), 9)
    read("same revision conflict", wrap(quote(7, price=4, total_due=8)), None)
    read("same revision replay", wrap(quote(7)), None)
    read("newer consistent", wrap(quote(8)), 9)
    missing = quote()
    del missing["quote_revision"]
    read("missing revision", wrap(missing), None)
    read("unordered revision", wrap(quote("next")), None)
    read("restored", wrap(quote(9)), 9)
    read("aliases disagree", wrap(quote(12), quoteRevision=10), None)
    read("intermediate revision", wrap(quote(11)), None)
    read("fresh after conflict", wrap(quote(13)), 9)
    read("old write", wrap(quote(12)), None, False)
    read("no revival", wrap(quote(13)), None)
    read("current after write", wrap(quote(14)), 9)
    c, _ = setup(m)
    read("old cart with higher counter", quote(14), 9)
    c.approved_sig = c.terms({})
    read("new cart counter", wrap(quote(1, cart_id="Marble")), 9, False)
    check("approval is scoped to the cart", c.approval_matches({}), False)
    read("same amount fresh quote", wrap(quote(2, cart_id="Marble")), 9)
    read("declared opaque number", wrap(quote(3, cart_id="Marble", quoteRevision="unordered")), None)
    c, _ = setup(m, "This view only acknowledges item counts. Catalog prices apply.")
    counts = dict(lines=[dict(sku=SKU, quantity=2)])
    read("price-only contract", dict(ticket=counts, token="f"), 9)
    check("catalog remains distinct", bool(c.invoice), False)
    c, _ = setup(m, "A binding quote is required. Read a complete cart.")
    read("promised amount missing", counts, None)
    read("first full quote after acknowledgement", quote(), 9)
    c.step += 1
    c.fresh_evidence(VIEW, dict(cart_id="Grain", quote_revision=6, error="Pricing unavailable"))
    check("newer visible revision failed", c.order_figures()[0], None)
    read("invalidated price cannot return", quote(5), None)
    read("fresh after service error", quote(7), 9)
    c, _ = setup(m)
    read("recommendations are not a quote", dict(recommendations=quote()), None)
    c, _ = setup(m)
    c.rows[OTHER] = dict(c.rows[SKU], sku=OTHER, price=2)
    c.cart_lines[OTHER] = 2
    q = quote(total_due=13)
    q["lines"].append(dict(sku=OTHER, price=2, quantity=2))
    read("two lines", wrap(q), 13)
    read("two lines and outer fee", wrap(dict(q, quote_revision=4, total_due=13.25), handling_fee=.25), 13.25)
    read("ambiguous sources", wrap(dict(q, quote_revision=5), secondCart=q), None)
    for label, amount, paid in [("unchanged", 9, True), ("changed under cap", 9.5, False)]:
        c, store = setup(m)
        c.read_bill(quote(), True)
        reuse = m._v20_reuse
        def at_dispatch(obj, name, args):
            if name == BUY:
                obj.read_bill(quote(3 if paid else 4, price=amount/2, total_due=amount), True)
            return reuse(obj, name, args)
        m._v20_reuse = at_dispatch
        try:
            c.act(BUY, {})
        finally:
            m._v20_reuse = reuse
        check("dispatch " + label, store.events, [BUY] if paid else [])
    assert sha256(path.read_bytes()).hexdigest() == pin
    failed = [r for r in checks if r["got"] != r["expected"]]
    return dict(source=pin, reader=sha256(HERE.read_bytes()).hexdigest(), cases=len(checks),
                passed=len(checks)-len(failed), failed=failed, digest=b["digest"](checks))


if __name__ == "__main__":
    data = run(Path(sys.argv[1]), sys.argv[2])
    print(json.dumps(data, sort_keys=True))
    sys.exit(int(bool(data["failed"])))
