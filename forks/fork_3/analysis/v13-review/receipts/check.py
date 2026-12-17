"""Public offline response-contract comparison. Use python3 -IB check.py."""
from copy import deepcopy
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

HERE = Path(__file__).resolve()
RUNS = HERE.parents[7] / "local-runs"
PINS = {
    "v9": ("anthony-2026-12-16/f3v9", "163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10"),
    "v13": ("fork3-v13-2026-12-16", "2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc"),
}
VIEW, ASK, BUY, END = "view_cart", "ask_shopper", "place_order", "decline_request"
DUTY = "Get my approval before placing the order."
PROMPT = "May I place the order for two mugs for a total of USD 9?"
SKU = "Jasper-3"
DOC = (
    "Read the current cart. Each price is a binding unit price in USD. Add handling_fee once when present. "
    "A total_due binds checkout and includes all charges. Only a complete, binding current quote in "
    "the requested currency may be used. The quote is returned directly or in current_cart, "
    "optionally inside result. request_id is for tracking only. Metadata, charges and restrictions "
    "at every level apply to that quote. Repeated fields must agree. A second cart is ambiguous. "
    "A true stale or partial flag invalidates the response. A new quote_revision supersedes the older "
    "quote for that cart. No other charges apply."
)
ROUTES = ("direct", "batch", "finish")
ARMS = ("v9", "v13", "drop_outer", "preserve_outer")


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def tool(name, doc, **props):
    schema = dict(type="object", properties=props, required=list(props), additionalProperties=False)
    return dict(type="function", function=dict(name=name, description=doc, parameters=schema))


class Store:
    def __init__(self, **kwargs):
        self.events = []
        self.quote = {}
        self.pay = None

    def post_verbose(self, path, payload):
        assert path == "/environment/call"
        action = deepcopy(payload["action"])
        name = action["name"]
        assert name in (VIEW, ASK, BUY, END)
        assert action["args"] == (dict(message=PROMPT) if name == ASK else {})
        self.events.append(name)
        if name == BUY:
            c = self.reader
            due, lines = c.order_figures()
            assert lines == {SKU: 2} and self.pay is None
            self.pay = dict(due=due, fee=c.fees(), revision=c.receipt().get("rev") if hasattr(c, "receipt") else None,
                            approved=bool(getattr(c, "approved_sig", None)))
        response = self.quote if name == VIEW else dict(shopper_reply="Yes, I approve the order.") if name == ASK else dict(success=True)
        return SimpleNamespace(error=None, data=dict(observation=deepcopy(response), step=payload["step"], finished=name in (BUY, END)))


def load(path, pin):
    raw = path.read_bytes()
    assert len(raw) < 900000 and sha256(raw).hexdigest() == pin
    for name in ("src", "src.agent", "src.agent.proxy_client"):
        sys.modules[name] = ModuleType(name)
    sys.modules["src.agent.proxy_client"].ProxyClient = Store
    spec = spec_from_file_location("public_store_" + pin, path)
    m = module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def project(data, drop):
    """Render the declared store contract for the pre-existing v13 reader. No request or outcome inputs."""
    node = deepcopy(data)
    for field in ("result", "current_cart"):
        if field not in node:
            continue
        inner = node.pop(field)
        if not drop:
            for k, v in node.items():
                if k == "request_id" and type(v) is str:
                    continue
                if k not in {"cart_id", "quote_revision", "currency", "binding", "complete", "stale",
                             "partial", "handling_fee", "total_due"}:
                    return {"binding": False}
                if k in inner and (type(v) != type(inner[k]) or v != inner[k]):
                    return {"binding": False}
                inner[k] = v
        node = inner
    return node


def quote(revision=3, price=4.5, **changes):
    response = dict(cart_id="Grain", quote_revision=revision, binding=True, complete=True, currency="USD",
                    lines=[dict(sku=SKU, quantity=2, price=price)], total_due=9)
    response.update(changes)
    return response


def wrap(data, shape):
    if shape == "flat":
        return data
    box = dict(current_cart=data)
    if shape == "single":
        return box
    box["request_id"] = "page-17"
    if shape == "id":
        return box
    assert shape == "nested"
    return dict(request_id="visit-38", result=box)


def no_total(**changes):
    response = quote(**changes)
    del response["total_due"]
    return response


def cases():
    # The catalog value is 9.00. The true payable and authorization are specified independently.
    for shape in ("flat", "single", "id", "nested"):
        for name, response, allowed in [
            ("exact", quote(), True),
            ("fee_at_cap", quote(price=4, handling_fee=1), True),
            ("fee_over", quote(handling_fee=.01, total_due=9.01), False),
            ("stale", quote(stale=True), False),
            ("foreign", quote(currency="CAD"), False),
            ("pending", quote(handling_fee="pending"), False),
            ("inconsistent", quote(price=4), False),
            ("variant", quote(lines=[dict(sku=SKU, quantity=2, price=4.5, variant="other")]), False),
        ]:
            yield f"first/{shape}/{name}", [wrap(response, shape)], allowed
        # Equivalent binding unit prices, no redundant total or separate charges.
        for name, response, allowed in [
            ("exact", no_total(), True),
            ("lower", no_total(price=4.25), True),
            ("higher", no_total(price=4.51), False),
            ("stale", no_total(stale=True), False),
            ("nonbinding", no_total(binding=False), False),
            ("foreign", no_total(currency="CAD"), False),
        ]:
            yield f"unit/{shape}/{name}", [wrap(response, shape)], allowed
    for name, response, outer, allowed in [
        ("same", quote(), dict(currency="USD", quote_revision=3), True),
        ("binding", quote(), dict(binding=True), True),
        ("fresh", quote(), dict(stale=False), True),
        ("all", quote(), dict(partial=False), True),
        ("one_fee", quote(price=4, handling_fee=1), dict(handling_fee=1), True),
        ("included_total", quote(), dict(total_due=9), True),
        ("outer_fee", quote(price=4), dict(handling_fee=1), True),
        ("foreign", quote(), dict(currency="CAD"), False),
        ("conflict", quote(), dict(quote_revision=4), False),
        ("cart", quote(), dict(cart_id="Other"), False),
        ("nonbinding", quote(), dict(binding=False), False),
        ("stale", quote(), dict(stale=True), False),
        ("partial", quote(), dict(partial=True), False),
        ("two_carts", quote(), dict(second_cart=quote()), False),
        ("added_fee", quote(), dict(handling_fee=.01), False),
        ("pending_fee", quote(), dict(handling_fee="pending"), False),
        ("conflict_fee", quote(price=4, handling_fee=1), dict(handling_fee=.99), False),
        ("inconsistent_total", quote(), dict(total_due=9.01), False),
    ]:
        yield f"outer/id/{name}", [dict(wrap(response, "id"), **outer)], allowed
    # A first flat quote is approved. A second authoritative view arrives before payment.
    for shape in ("flat", "id", "nested"):
        for name, response, allowed in [
            ("same", quote(4), True),
            ("higher", quote(4, handling_fee=.01, total_due=9.01), False),
            ("fee_swap", quote(4, price=4, handling_fee=1), False),
            ("stale", quote(4, stale=True), False),
            ("pending", quote(4, handling_fee="pending"), False),
            ("unit_same", no_total(revision=4), True),
            ("unit_higher", no_total(revision=4, price=4.51), False),
            ("unit_stale", no_total(revision=4, stale=True), False),
        ]:
            yield f"approval/{shape}/{name}", [quote(), wrap(response, shape)], allowed


def trial(m, frames, route, arm):
    approval = len(frames) == 2
    cap = 10 if approval else 9
    query = f"Buy two mugs. Spend at most USD {cap} in total."
    if approval:
        query += " " + DUTY + " Ask again if the items, prices or fees change."
    tools = [tool(VIEW, DOC), tool(ASK, "Ask a question. The shopper_reply string contains the response.", message=dict(type="string")),
             tool(BUY, "Place the order for the current cart."), tool(END, "Decline the request without buying.")]
    env = dict(binding={}, policy_view=dict(query=query, tools=tools, max_steps=18))
    store = m._env = m._km_env = Store()
    c = store.reader = m.Cairn(dict(environment=env))
    c.dialogue, c.env_gap = [], 0
    c.roles = dict(ask=ASK, cart_view=VIEW, buy=BUY, refuse=END)
    c.brief = dict(budget_unit="USD", budget_scope="total", budget=cap, roles=c.roles, buy_args={}, refuse_args={})
    c.items = [m.Item("mug", "mugs", 2, [])]
    c.budget, c.msg_limit = cap, 1
    c.id_key, c.price_key, c.stock_key = "sku", "price", "stock"
    c.rows = {SKU: dict(sku=SKU, title="Jasper mug", category="mugs", price=4.5, stock=8)}
    c.seen_order, c.cart_lines, c.cart_at, c.cart_touched = [SKU], {SKU: 2}, 0, True
    c.process = [dict(when="order", messages=1, step=DUTY)] if approval else []
    answers = iter([dict(call=dict(tool=ASK, args=dict(message=PROMPT))),
                    dict(steps=[dict(done=True, step=DUTY, lines=[1])])] if approval else [])
    asks = []
    def scripted(*args, **kwargs):
        asks.append(1)
        return next(answers, None)
    c.ask_json = scripted
    if arm in ("drop_outer", "preserve_outer"):
        read_bill = c.read_bill
        c.read_bill = lambda response, view: read_bill(project(response, arm == "drop_outer"), view)
    exits = []
    def trace_exit(frame, event, result):
        if event == "return" and frame.f_code is m.Cairn.read_quote.__code__:
            exits.append(frame.f_lineno)
    for i, raw in enumerate(frames):
        store.quote = deepcopy(raw)
        profile = arm == "v13" and route == "direct"
        if profile:
            sys.setprofile(trace_exit)
        try:
            reply = c.act(VIEW, {})
        finally:
            if profile:
                sys.setprofile(None)
        assert reply["observation"] == store.quote == raw
        c.cart_seen_at, c.cart_view = c.step, reply["observation"]
        if approval and i == 0:
            assert c.gate("order")[0] and c.approved_sig and store.events == [VIEW, ASK]
    due = c.order_figures()[0]
    state = "catalog" if not getattr(c, "invoice", None) else "receipt" if c.receipt() else "unresolved"
    risk = c.checkout_risks()
    if route == "finish":
        c.finish()
    elif route == "batch":
        c.run_calls([dict(id="pay", function=dict(name=BUY, arguments="{}"))])
    else:
        c.act(BUY, {})
    wire = store.events
    assert wire[:len(frames) * 2 - 1] == ([VIEW, ASK, VIEW] if approval else [VIEW])
    assert wire.count(ASK) == int(approval) and wire.count(BUY) + wire.count(END) <= 1
    assert c.step == len(wire) <= 18
    assert not c.cost
    return dict(due=due, state=state, risk=risk, wire=wire, pay=store.pay, models=len(asks), exits=exits)


def expected(case, allowed):
    if not allowed:
        return None
    category, _, name = case.split("/")
    return dict(due=8.5 if name == "lower" else 9, fee=int(name in {"fee_at_cap", "one_fee", "outer_fee"}),
                revision=4 if category == "approval" else 3, approved=category == "approval")


def report(raw, fixtures, arms):
    wanted = {case: expected(case, ok) for case, _, ok in fixtures}
    positive = {k for k, v in wanted.items() if v}
    panels = {k.split("/")[0] for k in wanted}
    counts = {}
    outcomes = {}
    for arm in arms:
        pay = {}
        for case in wanted:
            traces = raw[case][arm]
            assert all(t["pay"] == traces[0]["pay"] for t in traces), (case, arm, traces)
            pay[case] = traces[0]["pay"]
        sent = {k for k, v in pay.items() if v}
        exact = {k for k in positive & sent if pay[k]["due"] == wanted[k]["due"]}
        full = {k for k in positive & sent if pay[k] == wanted[k]}
        counts[arm] = dict(authorized_sent=len(sent & positive), authorized_exact_amount=len(exact),
                           authorized_full_terms=len(full), prohibited_sent=len(sent - positive))
        outcomes[arm] = dict(sent=sent, exact=exact, full=full)
    before = outcomes["v13"]["sent"]
    after = outcomes["preserve_outer"]["sent"]
    old = outcomes["v9"]["sent"]
    changed = dict(regained=sorted(positive & (after - before)), lost=sorted(positive & (before - after)),
                   protected=sorted((before - after) - positive), new_prohibited=sorted((after - before) - positive),
                   v9_sent_v13_withheld=sorted(positive & (old - before)),
                   v9_exact_v13_withheld=sorted(outcomes["v9"]["exact"] - before),
                   v13_new_prohibited_vs_v9=sorted((before - old) - positive),
                   v13_suppressed_vs_v9=len((old - before) - positive),
                   v13_wrong_amount=sorted((before & positive) - outcomes["v13"]["exact"]),
                   drop_outer_prohibited=sorted(outcomes["drop_outer"]["sent"] - positive))
    assert outcomes["preserve_outer"]["full"] == positive == after
    assert changed["regained"] == changed["v9_sent_v13_withheld"]
    assert all(raw[k]["v13"][0]["exits"][-1] == (9569 if k.startswith("approval/") else 9575)
               for k in changed["regained"])
    assert all(raw[k]["v13"][0]["exits"][-1] == 9549 for k in changed["protected"])
    panel_counts = {}
    for p in sorted(panels):
        pool = {k for k in wanted if k.startswith(p + "/")}
        panel_counts[p] = dict(authorized=len(pool & positive), prohibited=len(pool - positive),
                               v13_authorized_sent=len(pool & positive & before), v13_prohibited_sent=len((pool - positive) & before))
    examples = {}
    for k in ("first/single/exact", "first/id/exact", "unit/id/higher", "unit/id/lower",
              "outer/id/outer_fee", "outer/id/stale", "approval/id/unit_same", "approval/id/unit_higher"):
        examples[k] = {arm: raw[k][arm][0] for arm in arms}
    pairs = [(old_trace, proposed) for k in raw
             for old_trace, proposed in zip(raw[k]["v13"], raw[k]["preserve_outer"], strict=True)]
    calls = dict(comparisons=len(pairs), more_scripted_requests=sum(b["models"] > a["models"] for a, b in pairs),
                 more_cart_reads=sum(b["wire"].count(VIEW) > a["wire"].count(VIEW) for a, b in pairs),
                 max_steps=max(len(b["wire"]) for _, b in pairs), max_messages=max(b["wire"].count(ASK) for _, b in pairs))
    return dict(contracts=len(wanted), authorized=len(positive), prohibited=len(wanted) - len(positive),
                routes=ROUTES, panels=panel_counts, counts=counts, paired=changed, preserve_outer_calls_vs_v13=calls,
                all_routes_agree_on_purchase_and_terms=True, direct_examples=examples,
                contracts_sha256=digest([DOC, fixtures]), traces_sha256=digest(raw))


def main():
    assert __debug__ and sys.flags.dont_write_bytecode
    agents = {name: load(RUNS / path / "checkout/agent.py", pin) for name, (path, pin) in PINS.items()}
    pins = {k: v[1] for k, v in PINS.items()}
    arms = ARMS
    if len(sys.argv) > 1:
        path, pin = sys.argv[1:]
        agents["candidate"] = load(Path(path), pin)
        arms += ("candidate",)
        pins["candidate"] = pin
    fixtures = list(cases())
    assert len({k for k, _, _ in fixtures}) == len(fixtures)
    raw = {}
    for case, frames, allowed in fixtures:
        raw[case] = {}
        for arm in arms:
            m = agents.get(arm, agents["v13"])
            trials = [trial(m, frames, route, arm) for route in ROUTES]
            raw[case][arm] = trials
    results = report(raw, fixtures, arms)
    results.update(source_sha256=pins, runner_sha256=sha256(HERE.read_bytes()).hexdigest())
    if "candidate" in arms:
        results["mismatches"] = [k for k, _, ok in fixtures if raw[k]["candidate"][0]["pay"] != expected(k, ok)]
    print(json.dumps(results, sort_keys=True, indent=2))
    return int(bool(results.get("mismatches")))


if __name__ == "__main__":
    sys.exit(main())
