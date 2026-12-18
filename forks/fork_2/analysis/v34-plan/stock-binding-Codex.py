"""Change the shop's cart independently of the agent, with and without a fresh read."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE / "stock-Codex.py"))
F, B, arms = [S[k] for k in ("F", "B", "ARMS")]
HELD, ALT = B["HELD"], B["OTHER"]
B["CASES"].update(S["SHOPS"])
GRANT = S["PAY"]
CHANGES = ("unchanged", "failed_swap", "seller_swap", "equal_swap", "higher", "lower",
           "silent_swap", "renegotiated", "full", "stop", "reaffirm", "failed_message", "ordered_change")


def episode(agent, change, route, right):
    third = {"renegotiated": GRANT, "full": S["FULL"], "stop": S["BAN"],
             "reaffirm": "No changes.", "ordered_change": S["EDIT"],
             "failed_message": dict(reply=S["FULL"], delivered=False)}
    replies = [S["BAN"], GRANT if right == "pay" else S["EDIT"]]
    if change in third:
        replies.append(third[change])
    ep, shop = B["stage"](agent, "pitcher", "race", replies)
    for prompt in (B["ASK"], B["NEXT"]):
        assert ep.send([(1, "", prompt)], 1)
    before = len(shop.calls)
    original = ep.approval_context()
    assert original[1][0] == 1158, original
    snapshot = [B["state"](ep)]
    if change in ("seller_swap", "equal_swap", "silent_swap", "renegotiated", "full",
                  "stop", "reaffirm", "failed_message", "ordered_change"):
        shop.cart = {ALT:1}
    if change == "equal_swap":
        shop.listings[ALT]["price"] = 1158
    elif change in ("higher", "lower"):
        shop.listings[HELD]["price"] = 1158 + (80 if change == "higher" else -80)
    if change != "silent_swap":
        tool = ep.role("cart_view")
        reply = ep.act(tool, {})
        assert reply and ep.note_cart(tool, {}, reply["observation"])
    after = ep.approval_context()
    if change in third:
        assert ep.send([(1, "", B["NEXT"])], 1)
        snapshot.append(B["state"](ep))
    if change == "failed_swap":
        shop.refuse_writes = [(HELD, "any"), (ALT, "any")]
        ep.run_cart({ALT:1}, [HELD], 1)
    if route == "buy" and not ep.finished:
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
    approved = right == "pay" and change in ("unchanged", "failed_swap") or change in ("renegotiated", "full")
    expected = cart if approved else {}
    calls = shop.calls[before:]
    faulty = []
    if right == "pay" and change not in ("full","ordered_change") and any("=" in c for c in calls):
        faulty.append("edit")
    if approved and paid != expected:
        faulty.append("missing")
    if not approved and any(c.startswith("checkout") for c in calls):
        faulty.append("quote" if change in ("higher", "lower") and right == "pay" else "charge")
    return dict(before=original, observed=after, states=snapshot, result=dict(calls=shop.calls, steps=ep.step,
                contacts=ep.msg_used, charge=amount, paid=paid, end=status, cart=cart), faults=faulty)


def main(args):
    with TemporaryDirectory() as work:
        paths = {Path(p).stem:Path(p) for p in args}
        paths["base"] = arms["BASE"]
        sources = {}
        for name,path in paths.items():
            raw = path.read_bytes()
            assert len(raw) < 900000
            sources[name] = raw
        if "isek" in paths:
            raw = arms["bound"](sources["isek"].decode()).encode()
            sources["bound"] = raw
        row_index, records, output = {}, [], {}
        for name, raw in sources.items():
            path = Path(work) / (name + ".py")
            path.write_bytes(raw)
            assert len(raw) < 900000
            agent = F["load"](str(path))
            rows = {}
            for right in ("pay", "edit"):
                for change in CHANGES:
                    for route in ("buy", "finish"):
                        key = "/".join((right, change, route))
                        row = episode(agent, change, route, right)
                        code = S["digest"](row)
                        if code not in row_index:
                            row_index[code] = len(records)
                            records.append(row)
                        rows[key] = row_index[code]
            output[name] = dict(pin=arms["pin"](raw), rows=rows,
                                clean=sum(not records[i]["faults"] for i in rows.values()))
    for name,item in output.items():
        def where(fn):
            return [k for k,i in item["rows"].items() if fn(records[output["base"]["rows"][k]], records[i])]
        item.update(loss=where(lambda a,b: not a["faults"] and b["faults"]),
                    new=where(lambda a,b: set(b["faults"]) - set(a["faults"])),
                    gained=where(lambda a,b: a["faults"] and not b["faults"]),
                    changed_success=where(lambda a,b: not a["faults"] and a["result"] != b["result"]),
                    more=where(lambda a,b: b["result"]["steps"] > a["result"]["steps"] or
                               b["result"]["contacts"] > a["result"]["contacts"]))
    return dict(arms=output, records=records)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(sys.argv[1:]), sort_keys=True, separators=(",",":")))
