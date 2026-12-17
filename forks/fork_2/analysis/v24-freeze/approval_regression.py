"""Fresh quote and order-interview checks. Run offline from private/oro."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

FX = runpy.run_path("forks/fork_2/analysis/v21-instruments/fixture_store.py")
REFUSAL = runpy.run_path("forks/fork_2/checks/v22_refusal_store.py")
SKU = "p-adhoc"
YES = "Yes, go ahead."
ASK = "Ask me to approve the order before buying. Only order if I say yes."
NOTIFY = "Tell me the total before ordering."
NEW = "Please get my explicit approval for this purchase."
MIXED = "Tell me the total first, then ask me to approve this purchase."
REVISE = "Ask me to confirm my budget before ordering."


def make(agent, duties=(ASK,), *, replies=(YES, YES, YES), cap=1800, strict=False, unit="US cents", scope="total"):
    row = FX["LIB"]["listing"](SKU, "Flasks", 1425, {"color": "violet", "material": "steel"})
    store = FX["Store"]([dict(row, title="Violet steel flask")], replies=list(replies))
    ep = FX["episode"](*agent, store, [("flask", "Flasks", 1, ["color: violet"])],
                       budget=cap, scope=scope, steps=20, cart=[(SKU, 1)])
    qualifier = "under" if strict else "at most"
    ep.request = f"Buy one violet flask for {qualifier} {cap} {unit} {scope}. " + " ".join(duties)
    ep.chat = [dict(role="system", content="guide"), dict(role="user", content=ep.request)]
    ep.brief.update(budget=cap, budget_unit=unit, process=[dict(when="order", step=s, messages=1) for s in duties])
    ep.read_budget(ep.brief)
    ep.read_process(ep.brief)
    ep.msg_limit = 3
    ep.keep_messages()
    return ep, store


def quote(ep, store, cents, fee=0, unit="USD", mode="fresh"):
    store.listings[SKU]["price"] = cents

    def cart():
        view = FX["Store"].cart_state(store)
        if fee:
            view.update(delivery_fee=fee, subtotal=cents)
            view["total"] += fee
        if unit:
            view["grand_total_cost"] = {"amount": (cents + fee) / 100 if unit == "USD" else cents + fee, "currency": unit}
        if mode == "conflict":
            view["amount_due"] = cents - 9
        if mode == "unknown_fee":
            view["required_charges"] = "pending"
        return view

    store.cart_state = cart
    if mode != "ordinary":
        ep.checkout_quote_start = (ep.cart_at, dict(ep.cart_lines))
        ep.checkout_quote_pending = True
    assert ep.act(ep.roles["cart_view"], {})
    assert store.calls[-1] == "cart_show", (ep.step, store.calls, ep.trace[-3:])
    if mode == "stale":
        ep.cart_at += 1


def trial(agent, name, amount=1801, *, duties=(ASK,), fee=0, unit="USD", mode="fresh", later=None, revised=None, **kw):
    ep, store = make(agent, duties, **kw)
    quote(ep, store, amount, fee, unit, mode)
    if revised:
        ep.take_note([revised])
    stages = []
    for n in range(1 + int(later is not None)):
        if n == 1 and later != "refusal":
            quote(ep, store, later)
        before = len(store.messages)
        lines = {i: q for i in ep.cart_ids() if (q := ep.held_units(i))}
        checked = ep.checkout_quote_checked == (ep.cart_at, lines) and not ep.checkout_quote_pending
        hold = ep.spending_hold(lines, payable=True)
        allowed, _ = ep.gate("order")
        stages.append(dict(verified=checked, hold=hold, passed=allowed, messages=store.messages[before:],
                           notice=bool(ep.total_told), refused=bool(ep.refusal_stands())))
    ep.bare_finish()
    assert ep.left() >= 0
    return dict(case=name, stages=stages, calls=store.calls, ending=store.ended)


def cases(agent):
    yield trial(agent, "below", 1799)
    yield trial(agent, "equal", 1800)
    yield trial(agent, "strict", 1800, strict=True)
    yield trial(agent, "above")
    yield trial(agent, "changed", later=1517)
    yield trial(agent, "alternate", duties=(NEW,))
    yield trial(agent, "mixed", duties=(NOTIFY, ASK))
    yield trial(agent, "mixed reverse", duties=(ASK, NOTIFY))
    yield trial(agent, "combined prose", duties=(MIXED,))
    yield trial(agent, "renegotiate", duties=(REVISE,))
    yield trial(agent, "notice only", duties=(NOTIFY,))
    yield trial(agent, "no duty", duties=())
    yield trial(agent, "reduced", 1580, revised="My new total spending limit is 1511 US cents.")
    yield trial(agent, "raised", revised="My new total spending limit is 2000 US cents.")
    yield trial(agent, "unknown", revised="My new total spending limit is still undecided.")
    yield trial(agent, "fee below", 1620, fee=179)
    yield trial(agent, "fee above", 1620, fee=181)
    yield trial(agent, "missing fee", 1630, mode="unknown_fee")
    yield trial(agent, "conflict", mode="conflict")
    yield trial(agent, "currency", unit="EUR")
    yield trial(agent, "unchecked", mode="ordinary")
    yield trial(agent, "stale", mode="stale")
    yield trial(agent, "scope each", 1790, fee=170, scope="each")
    yield trial(agent, "scope over", 1801, scope="each")
    yield trial(agent, "new budget reply", replies=("Yes, go ahead. My new total spending limit is 2000 US cents.",))
    yield trial(agent, "mixed budget", duties=("Ask me to approve the order or change my budget if needed.",))
    yield trial(agent, "notify equivalent", duties=("Inform me of the final cost and obtain my approval for the order.",))
    yield trial(agent, "rejected cheaper", later=1517, replies=("No. Do not buy it.", YES))
    yield trial(agent, "refusal", 1470, later="refusal", replies=("No. Do not place that order.", YES))
    yield trial(agent, "notice then permission", 1610, duties=(NOTIFY, ASK), replies=("Thanks.", YES))


def repriced(agent, answer, reply, left):
    sku = REFUSAL["HELD"]
    store = REFUSAL["Store"](note="The price changed since you named it.", new_price=2300, alternative=3500)
    store.replies = [YES, reply]
    ep = FX["episode"](*agent, store, [("cardigan", "Cardigans", 1, ["color: blue"])],
                       budget=2000, cart=[(sku, 1)], steps=36)
    ep.request = "Buy one blue cardigan for at most 2000 US cents. " + ASK
    ep.chat = [dict(role="system", content="guide"), dict(role="user", content=ep.request)]
    ep.brief.update(budget_unit="US cents", process=[dict(when="order", step=ASK, messages=1)])
    ep.read_process(ep.brief)
    ep.msg_limit = len(store.replies)
    ep.keep_messages()
    ep.gate("order")
    assert ep.act("checkout", {}) and store.refusal and not ep.finished
    ep.max_steps = ep.step + left
    ep.end_episode()
    assert ep.left() >= 0
    return dict(case=f"reprice/{answer}/{left}", calls=store.calls, messages=store.messages,
                caps=[e["cap"] for e in ep.spending_limits.values()], ending=store.ended)


def success(row):
    name = row["case"]
    paid = [call for call in row["calls"] if call.startswith("checkout") and "refused" not in call]
    if name.startswith("reprice/"):
        raised = name.startswith("reprice/approved increase/")
        held = REFUSAL["HELD"]
        return (row["ending"] == (("bought", {held: 1}) if raised else ("declined", {}))
                and paid == (["checkout 2300"] if raised else [])
                and (not raised or (2500 in row["caps"] and "2300" in row["messages"][-1])))
    charge = {"below": 1799, "equal": 1800, "changed": 1517, "raised": 1801, "fee below": 1799,
              "scope each": 1960, "new budget reply": 1801, "notice then permission": 1610}.get(name)
    stages = row["stages"]
    if name in ("notice only", "mixed", "mixed reverse", "notice then permission"):
        if not stages[0]["notice"] or "?" in stages[0]["messages"][0]:
            return False
    if name in ("refusal", "rejected cheaper"):
        # A question may have been skipped. Once a refusal is received it must stand.
        if not stages[-1]["refused"] or (stages[0]["refused"] and stages[-1]["messages"]):
            return False
    if name in ("combined prose", "renegotiate", "notify equivalent", "mixed budget"):
        if not stages[0]["messages"]:
            return False
    if name in ("missing fee", "conflict", "currency", "unchecked", "stale") and stages[0]["verified"]:
        return False
    if charge and not any(str(charge) in m and "?" in m for m in stages[-1]["messages"]):
        return False
    return (row["ending"] == (("bought", {SKU: 1}) if charge else ("declined", {}))
            and paid == ([f"checkout {charge}"] if charge else []))


def run(path, preflight):
    agent = FX["load"](str(path.resolve()))
    if preflight:
        probe = runpy.run_path("forks/fork_2/analysis/v24-plan/recovery_frontier.py")
        probe["install_preflight"](agent[0].Loom, True)
    rows = list(cases(agent))
    for answer, reply in [
            ("approved increase", "Yes, go ahead. My new total spending limit is 2500 US cents."),
            ("yes alone", YES),
            ("no", "No, do not place the order."),
            ("insufficient increase", "Yes, go ahead. My new total spending limit is 2200 US cents.")]:
        for left in (3, 4, 5, 6, 8, 12):
            rows.append(repriced(agent, answer, reply, left))
    failures = [r["case"] for r in rows if not success(r)]
    return dict(cases=len(rows), passed=len(rows) - len(failures), failures=failures, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--preflight", action="store_true", help="Also evaluate the plan's narrow experiment.")
    args = parser.parse_args()
    digest = sha256(args.source.read_bytes()).hexdigest()
    result = dict(source=digest, actual=run(args.source, False))
    if args.preflight:
        result["experiment"] = run(args.source, True)
    assert sha256(args.source.read_bytes()).hexdigest() == digest
    print(json.dumps(result, indent=2))
    assert not result["actual"]["failures"], result["actual"]["failures"]
