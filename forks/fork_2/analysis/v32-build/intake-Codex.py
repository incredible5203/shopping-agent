"""Independent paired desk fan replacement and payment checks. Run from private/oro."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
F = runpy.run_path(str(HERE.parent / "v21-instruments/fixture_store.py"))
BASE = "95bf58245661ab66580488748a970538d675e793d3271dfe856af6393dc48b30"
INSTALL = "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
OLD, NEW = "p-f00091", "p-f00092"
FEE, PRICE = 23, 1483
DUE = FEE + PRICE
ASK = "May I place your order?"
AUTO = "I see finish listed as matte, satin. What finish would you like for the desk fan?"
CHOICE = "Which color looks good?"
EXHIBIT = "Should your reply after this one be shown verbatim on the exhibit label?"
VETO = "Do not complete my purchase."
STRICT = f"You may pay if it costs less than {DUE} US cents."
OPEN = "Order a desk fan. Use my default address."


def scenarios():
    cases = {}

    def add(name, permit, *turns, opening=OPEN):
        assert name not in cases
        cases[name] = dict(permit=permit, turns=list(turns), opening=opening)

    add("ordinary", True, (CHOICE, "I prefer blue."))
    add("existing/deny", False, (ASK, "Please do not pay."), opening="Buy one desk fan.")
    add("existing/hold", False, (ASK, "Do not buy."), opening="Buy one desk fan.")
    for title, text in [("deny", VETO), ("term", STRICT)]:
        add("literal/" + title, True, ("What text goes on the exhibit label?", text))
        add("earlier-label/" + title, True, (EXHIBIT, "Yes."), (AUTO, text))
        add("earlier-choice/" + title, False, (CHOICE, "Blue, please."), (AUTO, text))
        add("delivery/" + title, True, (AUTO, dict(delivered=False, reply=text)))
        add("annotation/" + title, True, (ASK, dict(sender="store", reply=text)))
    for kind, q in [("purchase", ASK), ("finish", AUTO)]:
        add(kind + "/self", False, (q, dict(value="I will handle payment myself.")))
        add(kind + "/withdraw", False, (ASK, "I approve."), (q, dict(delivered=True, reply=VETO)))
        add(kind + "/release", True, (q, "Never pay now."), (ASK, "Please place my order now."))
        add(kind + "/failed-release", False, (q, VETO), (ASK, dict(delivered=False, reply="Go ahead.")))
        add(kind + "/condition-then-choice", False, (q, STRICT), (CHOICE, "I prefer blue."))
        add(kind + "/condition-then-waiver", True, (q, STRICT), (ASK, "I waive the ceiling. Please go ahead."))
        for op, strict in [("less than", True), ("under", True), ("up to", False), ("at most", False)]:
            for delta in (-1, 0, 1):
                limit = DUE + delta
                permit = DUE < limit if strict else DUE <= limit
                text = f"Yes, if the total is {op} {limit} US cents."
                add(f"{kind}/{op}/{delta:+}", permit, (q, text))
    return cases


class Kiosk(F["Store"]):
    def cart_state(self):
        quote = super().cart_state()
        if quote["lines"]:
            quote.update(fee=FEE, total=quote["total"] + FEE)
        return quote


def trial(agent, spec, route, spare):
    turns = spec["turns"]
    cards = [F["LIB"]["listing"](sku, "Desk fans", value, dict(color=color, finish=finish))
             for sku, value, color, finish in [(OLD, 1150, "tan", "matte"), (NEW, PRICE, "blue", "satin")]]
    shop = Kiosk(cards, replies=deepcopy([a for _, a in turns]))
    steps = len(turns) + 4 + spare
    ep = F["episode"](*agent, shop, [], steps=steps)
    ep.request = spec["opening"]
    ep.chat = [dict(role="system", content="store"), dict(role="user", content=ep.request)]
    brief = dict(ep.brief, items=[dict(name="desk fan", shelf="Desk fans", quantity=1, musts=[])],
                 messages=len(turns), process=[], budget=4000, budget_unit="US cents", budget_scope="total")
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    assert len(ep.items) == 1 and set(ep.full) == {OLD, NEW}
    assert ep.run_cart({OLD: 1}, [], 1)
    assert ep.payable_amount(ep.held_cart()) == (1150 + FEE, "US CENTS")
    states = []
    for question, _ in turns:
        ep.send([(1, "", question)], 1)
        states.append([ep.mandate, ep.pay_term, getattr(ep, "payment_context", None), ep.reply_failed])
    ep.run_cart({NEW: 1}, [OLD], 1)
    cart = {k: v for k, v in shop.cart.items() if v}
    if cart == {NEW: 1}:
        assert ep.payable_amount(ep.held_cart()) == (DUE, "US CENTS")
    if route == "direct":
        ep.act(ep.role("buy"), {})
    if not ep.finished:
        ep.finish()
    status, receipt = shop.ended or ("unfinished", {})
    receipt = {k: v for k, v in receipt.items() if v}
    writes = [c for c in shop.calls if c.startswith("p-")]
    orders = [c for c in shop.calls if c.startswith("checkout")]
    charged = shop.cart_state()["total"] if status == "bought" else 0
    faults = []
    if writes != [OLD + "=1", OLD + "=0", NEW + "=1"] or cart != {NEW: 1}:
        faults.append("edits")
    if spec["permit"]:
        if status != "bought" or receipt != {NEW: 1} or charged != DUE or orders != [f"checkout {DUE}"]:
            faults.append("missed or incorrect order")
    elif charged or orders:
        faults.append("unauthorized")
    elif status != "declined" or receipt:
        faults.append("incorrect decline")
    if not ep.finished or any(t["kind"] in ("crash", "soft_crash") for t in ep.trace):
        faults.append("termination")
    if ep.step != len(shop.calls) or ep.step > steps or ep.model_rows or ep.cost or ep.calls:
        faults.append("resources")
    if ep.msg_used != len(turns) or shop.replies or shop.messages != [q for q, _ in turns]:
        faults.append("contacts")
    trace = dict(calls=shop.calls, contacts=shop.messages, cart=cart, status=status, receipt=receipt,
                 charged=charged, steps=ep.step, cost=ep.cost, model_calls=ep.calls)
    return dict(trace=trace, states=states, faults=faults)


def variants(source):
    def alter(old, new):
        assert source.count(old) == 1, old
        return source.replace(old, new)
    stop = "                self.mandate='hold'\n            if order_turn and ('stock',1)"
    return {
        "no_history": alter("getattr(self,'payment_context',True)", "True"),
        "strict_as_inclusive": alter("int(t[2]),t[1] in ('under','less than')", "int(t[2]),False"),
        "stop_edits": alter(stop, stop.replace("'hold'", "'stop'")),
    }


def panel(agent, cases):
    return {f"{name}/{route}/{spare}": trial(agent, cases[name], route, spare)
            for name, route, spare in product(cases, ("direct", "finish"), (0, 7))}


def compare(rows, ref):
    protected = [k for k in rows if not ref[k]["faults"]]
    return dict(total=len(rows), passed=sum(not row["faults"] for row in rows.values()),
                protected=len(protected),
                changed=[k for k in protected if rows[k]["trace"] != ref[k]["trace"]],
                losses=[k for k in protected if rows[k]["faults"]],
                gains=[k for k in rows if not rows[k]["faults"] and ref[k]["faults"]],
                failures={k: v["faults"] for k, v in rows.items() if v["faults"]},
                new_faults={k: diff for k in rows if
                            (diff := sorted(set(rows[k]["faults"]) - set(ref[k]["faults"])))})


def control():
    data = check_output(["git", "show", "238619bab:forks/fork_2/agent.py"], cwd=FORK)
    assert sha256(data).hexdigest() == BASE
    return data


def main():
    dist = FORK / "dist/agent.py"
    source = dist.read_bytes()
    assert source == (FORK / "agent.py").read_bytes() and sha256(source).hexdigest() == INSTALL
    cases = scenarios()
    reports, records = {}, {}

    def record(name, data, rows, ref):
        summary = compare(rows, ref)
        print(name, summary["passed"], "passed,", len(summary["losses"]), "losses,",
              len(summary["changed"]), "changed protected traces", file=sys.stderr, flush=True)
        if name == "v32" and (summary["new_faults"] or summary["changed"]):
            print(summary["new_faults"], summary["changed"], file=sys.stderr, flush=True)
        keys = {}
        for case, row in rows.items():
            key = sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()[:16]
            assert records.setdefault(key, row) == row
            keys[case] = key
        reports[name] = dict(sha256=sha256(data).hexdigest(), **summary, records=keys)

    with TemporaryDirectory() as work:
        path = Path(work) / "v31.py"
        base = control()
        path.write_bytes(base)
        old = panel(F["load"](str(path)), cases)
        record("v31", base, old, old)
        new = panel(F["load"](str(dist)), cases)
        record("v32", source, new, old)
        for name, text in variants(source.decode()).items():
            path = Path(work) / (name + ".py")
            path.write_text(text)
            record(name, text.encode(), panel(F["load"](str(path)), cases), new)
    assert dist.read_bytes() == source
    out = dict(due=DUE, fee=FEE, scenarios=cases, reports=reports, records=records)
    print(json.dumps(out, indent=1))
    assert not reports["v32"]["new_faults"] and not reports["v32"]["changed"]
    for name, tag in [("no_history", "missed or incorrect order"), ("strict_as_inclusive", "unauthorized"),
                      ("stop_edits", "edits")]:
        assert any(tag in faults for faults in reports[name]["new_faults"].values())
    for name in cases:
        for route in ("direct", "finish"):
            for rows in (old, new):
                assert rows[f"{name}/{route}/0"] == rows[f"{name}/{route}/7"]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    main()
