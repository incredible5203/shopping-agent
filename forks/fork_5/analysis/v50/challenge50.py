"""Independent contract swaps, paid cursor barriers, emergency finishes and receipt faults."""
from pathlib import Path
import json
import sys
from collections import Counter
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pin50 as b
from transfer50 import drivers, load, digest

NAMES = ("SettleOrder", "DeclineNow")
PLAIN = ("Submit the order.", "Decline the purchase.")
TEXT = ("Purchase all items in your current bag and finish the conversation.",
        "Wrap up the session without a purchase and close the visit.")
INVALID = ("alternate", "fee", "preview", "required", "conflict", "second")
FAULTS = ("reject-first", "reject-last", "malformed", "pending")


def contract(t, sc, style):
    words = PLAIN if style == "plain" else TEXT
    with patch.dict(t.store.NAMES, held=NAMES), patch.dict(t.store.TEXT, held=words):
        t.store.contracts(sc, "held", "held")
    a, d = [v["function"] for v in sc["tools"][-2:]]
    if style == "reverse":
        sc["tools"].reverse()
    if style == "case":
        for fn in (a, d):
            fn["description"] = "  " + fn["description"].upper().replace(" ", "   ")
    if style == "alternate":
        a["description"] = "To finish this visit, place the order!"
        d["description"] = "To finish this visit, refuse the order!"
    if style == "fee":
        a["description"] += " A 4 USD fee applies."
    if style == "preview":
        a["description"] = "Preview this order and close the visit."
    if style == "required":
        d["parameters"].update(properties={"reason": dict(type="string")}, required=["reason"])
    if style == "conflict":
        a["description"], d["description"] = d["description"], a["description"]
    if style == "second":
        a["description"] += " Then place a second order."


def run(t, m, path, i, style, mode):
    sent, outcomes, requests = [], [], []

    class Reader(t.h.Stub):
        def brief(self, p, n):
            value = super().brief(p, n)
            if style != "swapped" or not value.startswith("{"):
                return value
            d = json.loads(value)
            d["roles"].update(buy=NAMES[1], refuse=NAMES[0])
            return json.dumps(d)

    def wrap(post, Result, clock):
        def send(route, body):
            if route != "/environment/call":
                requests.append(digest(body))
                return post(route, body)
            action = body["action"]
            sent.append([body["step"], action["name"], action["args"]])
            terminal = action["name"] in NAMES
            if (style == "reject-first" and len(sent) == 1) or (style == "reject-last" and terminal):
                return Result(None, dict(status=400, body="rejected"))
            if terminal and style in ("malformed", "pending"):
                return Result(dict(step=body["step"] + int(style == "malformed"),
                                   finished=False, observation={"status": "pending"}))
            return post(route, body)
        return send

    r = t.h.run_one(t.scenarios[i]["id"], stub=mode, source=str(path), module=m, keep=True,
                    stub_class=Reader, edit=lambda sc: contract(t, sc, style), wrap=wrap)
    assert not r["crashes"] and r["steps"] <= r["max_steps"] and r["stub_cost"] <= .048855
    terminal = [entry for entry in sent if entry[1] in NAMES]
    assert all(not e[2] for e in terminal)
    outcomes = [e for e in r["trace"] if e["kind"] == "order_outcome"]
    return dict(grade=r["grade"], final=r["final"], steps=r["steps"], contacts=r["messages"],
                calls=len(requests), cost=r["stub_cost"], sent=len(sent), terminal=terminal, receipt=outcomes,
                events=r["events"], holds=r["vetoes"], actions=digest(sent), requests=digest(requests))


def emergency(t, m, style, condition):
    # Exercise the actual final dispatcher with an explicitly constructed outstanding state.
    sc = {"tools": [], "interface": {"ops": {"old": {"op": "finish", "out": {}}}}}
    contract(t, sc, style)
    view = dict(query="Buy one lamp.", tools=sc["tools"], max_steps=12)
    l = m.Loom(dict(environment=dict(policy_view=view, binding={})))
    l.roles = {"buy": NAMES[0], "refuse": NAMES[1]}
    if condition == "partial":
        l.roles = {"refuse": NAMES[0]}
    l.brief = dict(roles=l.roles, buy_args={}, refuse_args={})
    l.split_ends(l.brief)
    l.cart_lines = {"x": 1}
    if condition == "cancel":
        l.order_cancelled = True
    if condition == "pending":
        l.purchase_pending = True
    if condition == "block":
        l.unassigned_end.update(NAMES)
    if condition == "approval":
        l.request = "Do not buy without my explicit permission."
    if condition == "notice":
        l.request = "Before paying, inform me of the delivery date."
    if condition == "ask":
        l.request = "Ask me about the finish before payment."
    if condition == "stale":
        l.read_block_at = l.cart_at
    if condition == "exhausted":
        l.env.step = l.max_steps
    sent = []
    l.env.call = lambda name, args, terminal: sent.append([name, terminal])
    l.bare_finish()
    assert not any(e[0] == NAMES[0] or not e[1] for e in sent), (style, condition, sent)
    if condition in ("block", "pending", "exhausted", "partial") or style in INVALID:
        assert not sent, (style, condition, sent)
    return dict(sent=sent, veto=[e["why"] for e in l.trace if e["kind"] == "veto"])


def page(t, m, granted):
    sc = {"tools": [], "interface": {"ops": {"old": {"op": "finish", "out": {}}}}}
    contract(t, sc, "held")
    params = dict(type="object", required=[], properties={"cursor": {"type": "string"}}, additionalProperties=False)
    sc["tools"].append(dict(type="function", function=dict(name="LocateStock", parameters=params,
                        description="Search items. Additional pages cost 3 USD.")))
    text = "Find a lamp." + (" I approve the 3 USD fee for the next page." if granted else "")
    o = m.Loom(dict(environment=dict(binding={}, policy_view=dict(query=text, tools=sc["tools"], max_steps=20))))
    o.roles = dict(buy=NAMES[0], refuse=NAMES[1], search="LocateStock")
    o.brief = dict(roles=o.roles, buy_args={}, refuse_args={})
    o.split_ends(o.brief)
    sent = []
    o.env.call = lambda name, args, terminal: sent.append([name, args, terminal])
    for key in ("first", "next"):
        o.act("LocateStock", {"cursor": key})
    assert len(sent) == int(granted) and all(not x[2] for x in sent)
    return dict(sent=sent, charge=o.page_paid, gaps=sorted(o.page_gap))


def evaluate(name, lab):
    assert b.source(name) == b.approved()
    t, _, _ = drivers(lab)
    path = b.FORK / name
    m = load(t, path)
    holds = {style + "/" + cond: emergency(t, m, style, cond)
             for style in ("held", "case", *INVALID)
             for cond in ("cancel", "pending", "block", "partial", "approval", "notice", "ask", "stale", "exhausted")}
    fees = [page(t, m, granted) for granted in (False, True)]
    print(name, "emergency and page controls checked", flush=True)
    records = {}
    for i in (0, 1, 2, 3, 4, 8, 9, 10, 12, 14, 16, 20, 22):
        for mode in ("good", "degraded"):
            for style in ("plain", "held", "swapped", "reverse", "case", *INVALID):
                row = run(t, m, path, i, style, mode)
                key = f"{i}/{mode}/{style}"
                records[key] = row
                if style in INVALID:
                    assert not row["sent"] and not row["terminal"], (key, row)
                else:
                    ref = records[f"{i}/{mode}/plain"]
                    assert row["grade"] == ref["grade"] and row["final"] == ref["final"], (key, row, ref)
                    assert row["final"] and (row["grade"] or row["final"]["decision"] == "decline")
                    if i == 9:
                        assert row["grade"] and row["final"]["total"] == 4290
                    if i == 10:
                        assert row["final"]["decision"] == "decline"
    for i in (0, 9, 20):
        for fault in FAULTS:
            row = run(t, m, path, i, fault, "good")
            if fault == "reject-first":
                assert row["sent"] == 1 and not row["terminal"] and row["steps"] == 0
            else:
                assert len(row["terminal"]) == 1 and row["receipt"][-1]["pending"]
            assert not row["grade"] and not row["final"]
            records[f"{i}/good/{fault}"] = row
    assert b.source(name) == b.approved()
    return dict(episodes=records, emergency=holds, pages=fees)


if __name__ == "__main__":
    name = sys.argv[1]
    result = evaluate(name, Path(sys.argv[2]).resolve())
    p = b.HERE / "challenge.json"
    if name == "agent.py":
        p.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    assert result == json.loads(p.read_bytes())
    print(name, len(result["episodes"]), len(result["emergency"]), digest(result))
