"""Compile robustness: plausible JSON-mode outputs for optional/absent request facts; repair diagnostics."""
from base7 import *
Q = "Buy one red widget. Ask me for approval before you buy."          # no budget, no money unit stated
def line2(label, which, r, extra=""):
    print(f"[{which}] {label:66s} -> {r['outcome']:10s} steps={r['steps']} req_calls={r['tasks'].get('single.request',0)} ep={r['episode']} {extra}")
def runcase(label, mutate, query=Q, products=None, reply_hook=None):
    for which, agent in AGENTS.items():
        w = World(products or [product("w1", "Red widget", 45)], query)
        c = contract(w, approval="Ask me for approval before you buy", budget=None)
        mutate(c)
        r = run(agent, w, c, **({"reply_hook": reply_hook} if reply_hook else {}))
        errs = [json.loads(p["messages"][-1]["content"]).get("validation_error") for p in r["_model"].requests if p["messages"][0]["content"].startswith("single.request")][1:]
        line2(label, which, r, f"repair_diag={str(errs)[:160]}")

runcase("baseline: budget null, money_unit ''", lambda c: c["rules"].update(money_unit=""))
runcase("no budget stated: budget null, money_unit null", lambda c: c["rules"].update(money_unit=None))
runcase("objective {'mode':'none','scope':null,'criteria':[],'quote':null}", lambda c: c.update(objective={"mode": "none", "scope": None, "criteria": [], "global": None, "quote": None}))
runcase("objective {'mode':'none','scope':null}", lambda c: c.update(objective={"mode": "none", "scope": None}))
runcase("rules.questions_limit null", lambda c: c["rules"].update(questions_limit=None))
runcase("rules.same_seller null, requires_quote null", lambda c: c["rules"].update(same_seller=None, requires_quote=None))
def kindcap(c): c["items"][0].update(kind="Widget", quote="red widget")
runcase("query 'Red widget' capitalised; kind 'widget'", lambda c: None, query="Red widget, please. Ask me for approval before you buy.")
runcase("opening_claims: null (optional)", lambda c: c.update(opening_claims=None))
runcase("conversions: null, number_formats: null (optional)", lambda c: c.update(conversions=None, number_formats=None))
runcase("clarifications: null, two products differ in size (optional question path)", lambda c: c.update(clarifications=None),
        products=[product("w1", "Red widget", 45, size="S"), product("w2", "Red widget", 50, size="L")])
QL = "Buy one red widget under 100 credits. Nothing found? Just say so, and don't offer a substitute."
def ledger(rows):
    def m(c):
        c["rules"]["budget"] = 100; c["rules"]["money_unit"] = "credits"; c["procedures"] = []
        out = []
        for text, kind, targets in rows:
            s = QL.index(text); out.append({"span": [s, s+len(text)], "quote": text, "kind": kind, "targets": targets})
        c["clauses"] = out
    return m
base = [("Buy one red widget", "hard", ["1", "c-color"]), ("under 100 credits.", "hard", ["budget"])]
runcase("ledger: Nothing-found sentence kind=context", ledger(base + [("Nothing found? Just say so, and don't offer a substitute.", "context", [])]), query=QL)
runcase("ledger: Nothing-found sentence kind=procedure targets=[]", ledger(base + [("Nothing found? Just say so, and don't offer a substitute.", "procedure", [])]), query=QL)
runcase("ledger: Nothing-found sentence kind=hard targets=['decline']", ledger(base + [("Nothing found? Just say so, and don't offer a substitute.", "hard", ["decline"])]), query=QL)
runcase("ledger: '?' of 'Nothing found?' left uncovered (two clauses)", ledger(base + [("Nothing found", "context", []), ("Just say so, and don't offer a substitute.", "context", [])]), query=QL)
