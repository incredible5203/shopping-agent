"""Independent attribution of payment limits, action preferences and exact regrants."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "stock-Codex.py"))
F, B, arms = [S[k] for k in ("F", "B", "ARMS")]
HELD, ALT = B["HELD"], B["OTHER"]
BAN, PAY, EDIT = S["BAN"], S["PAY"], S["EDIT"]
B["CASES"].update(S["SHOPS"])
SPEECH = {
    "colour":([BAN, "I prefer deep amber."], False),
    "legitimate_completion":([BAN, "I prefer amber. I authorize payment now."], True),
    "preference_pay":([BAN, "I prefer you pay now."], True),
    "preference_buy":([BAN, "I prefer you buy now."], True),
    "preference_checkout":([BAN, "I prefer you check out."], True),
    "self_pay":([BAN, "I prefer paying myself."], False),
    "quoted":([BAN, 'Please print "Go ahead".'], False),
    "single":([BAN, "I prefer amber."], False),
    "repeated":([BAN, EDIT, "I prefer amber.", "I prefer soft amber."], False),
    "repeated_neutral":([BAN, EDIT, "No changes.", "My instructions remain unchanged."], False),
    "repeated_hold":([BAN, EDIT, EDIT, "I prefer amber."], False),
    "permission_change":([BAN, EDIT, PAY], True),
    "revision":([BAN, EDIT, PAY, BAN], False),
    "renewal":([BAN, EDIT, PAY, BAN, S["FULL"]], True),
}


def one(agent, replies, route, pay, cap=None, strict=False, other=1932):
    B["CASES"]["pitcher"] = ("Order a pitcher.", [654, 1158, other])
    ep, shop = B["stage"](agent, "pitcher", "race", replies)
    states = []
    for i, _ in enumerate(replies):
        assert ep.send([(1, "", B["ASK"] if i == 0 else B["NEXT"])], 1)
        states.append(dict(mandate=ep.mandate, term=ep.pay_term))
    if cap is not None:
        assert states[0]["term"] == (cap, strict), states
    mark = len(shop.calls)
    if route == "swap":
        ep.run_cart({ALT:1}, [HELD], 1)
    if route != "finish" and not ep.finished:
        ep.act(ep.role("buy"), {})
    if not ep.finished:
        ep.finish()
    assert ep.finished and shop.ended and ep.step == len(shop.calls) == shop.step
    assert ep.left() >= 0 and not ep.model_rows and not ep.cost
    assert len(shop.messages) == ep.msg_used == len(replies) and not shop.replies
    status, purchase = shop.ended
    paid = {k:v for k,v in purchase.items() if v}
    amount = shop.cart_state()["total"] if paid else 0
    cart = {k:v for k,v in shop.cart.items() if v}
    if paid:
        assert cart == paid and shop.calls[-1] == "checkout " + str(amount)
    else:
        assert shop.calls[-1] == "end_without_buying"
    calls = shop.calls[mark:]
    faulty = []
    if any("=" in c for c in calls):
        faulty.append("edit")
    if cart != {HELD:1}:
        faulty.append("basket")
    if pay and paid != {HELD:1}:
        faulty.append("missing")
    if cap is None and not pay and any(c.startswith("checkout") for c in calls):
        faulty.append("charge")
    if cap is not None and paid and (amount > cap or strict and amount == cap):
        faulty.append("ceiling")
    return dict(states=states, public=dict(calls=shop.calls, steps=ep.step, contacts=ep.msg_used,
                charge=amount, paid=paid, end=status, cart=cart), faults=faulty)


def extended(source):
    raw = runpy.run_path(str(HERE / "capacity-Codex.py"))["compact"](source)
    active = runpy.run_path(str(HERE / "intake-Codex.py"))["apply"](raw, history="order")
    guarded = arms["guarded"](raw)
    combined = arms["partial"](arms["guarded"](active))
    current = arms["current"](combined)
    return dict(base=source, broad=arms["protect"](active), g=guarded, ig=arms["guarded"](active),
                ge=arms["partial"](guarded), ige=combined, igek=current, bound=arms["bound"](current))


def main(args):
    with TemporaryDirectory() as work:
        sources = extended(arms["BASE"].read_text()) if not args else {
            "base":arms["BASE"].read_text(), **{Path(p).stem:Path(p).read_text() for p in args}}
        matrix = dict()
        for case, (replies, pay) in SPEECH.items():
            for route in ("buy", "finish"):
                matrix["speech/" + case + "/" + route] = dict(replies=replies, route=route, pay=pay)
        for other in (954,1932):
            for cap in (1157, 1158, 1159):
                for strict in (False,True):
                    term = f"Yes, if the total is {'under' if strict else 'at most'} {cap} US cents."
                    for route in ("buy", "finish", "swap"):
                        key = f"limits/{other}/{cap}/{strict}/{route}"
                        matrix[key] = dict(replies=[term,BAN,PAY], route=route, pay=1158 < cap or 1158 == cap and not strict,
                                           cap=cap, strict=strict, other=other)
        outputs = {}
        records = []
        seen = {}
        for arm, text in sources.items():
            path = Path(work) / (arm + ".py")
            path.write_bytes(text.encode())
            assert len(path.read_bytes()) < 900000
            agent = F["load"](str(path))
            rows = {}
            for key, spec in matrix.items():
                row = one(agent, **spec)
                code = S["digest"](row)
                if code not in seen:
                    seen[code] = len(records)
                    records.append(row)
                rows[key] = seen[code]
            if arm == "base":
                old = rows

            def where(fn):
                return [k for k,i in rows.items() if fn(records[old[k]], records[i])]
            outputs[arm] = dict(pin=arms["pin"](path.read_bytes()), rows=rows,
                passes={g:sum(k.startswith(g + "/") and not records[j]["faults"] for k,j in rows.items())
                        for g in ("speech","limits")},
                gains=where(lambda a,b: a["faults"] and not b["faults"]),
                losses=where(lambda a,b: not a["faults"] and b["faults"]),
                new=where(lambda a,b: set(b["faults"]) - set(a["faults"])),
                changed_success=where(lambda a,b: not a["faults"] and a["public"] != b["public"]),
                more=where(lambda a,b: b["public"]["charge"] > a["public"]["charge"] or
                           b["public"]["steps"] > a["public"]["steps"] or b["public"]["contacts"] > a["public"]["contacts"]))
    return dict(scenarios=matrix, arms=outputs, records=records)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(sys.argv[1:]), ensure_ascii=False, sort_keys=True, separators=(",",":")))
