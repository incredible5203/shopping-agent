"""A04: single-field deviations from the honest compile contract, on all 30 live goals.

For each deviation: does each engine's compile accept it, and if not, does the repair receive a diagnostic
(S0 compile_error / S1 compile_diagnostic) or only the generic fallback text ("silent")?
D0 is the honest control; every other row changes exactly one thing relative to D0.
S1 rows use the mode-in-args form (A01/A02 show S1 rejects the selectors form on every goal).
"""
import sys, os, re, copy, collections
sys.path.insert(0, os.path.dirname(__file__))
from llib import *

surface = Surface("A")

def clause_edit(pred, fn):
    def mut(c, goal):
        rows = []
        for row in c["clauses"]:
            if pred(row["quote"]):
                new = fn(copy.deepcopy(row), goal)
                if new is not None:
                    rows.append(new)
            else:
                rows.append(row)
        c["clauses"] = rows
        return c
    return mut

NF = lambda q: q.startswith("Nothing found?") or q.startswith("Just say so")
BUDGET = lambda q: "US cents" in q
CONTEXT_FIRST = {"done": False}

def partial_money(c, goal):
    s = next(r["quote"] for r in c["clauses"] if "US cents" in r["quote"])
    c.update(complete=False, partial_reason="monetary_relation",
             money_debts=[{"quote": s.rstrip(".!"), "amount": budget_of(goal), "literal_unit": "US cents", "unit": "US cents"}])
    for r in c["clauses"]:
        if r["quote"] == s:
            r["quote"], r["kind"], r["targets"] = s.rstrip(".!"), "unresolved", ["budget"]
    return c

def drop_context(c, goal):
    c["clauses"] = [r for r in c["clauses"] if r["kind"] != "context"]
    return c

def paraphrase_context(c, goal):
    for r in c["clauses"]:
        if r["kind"] == "context":
            r["quote"] = r["quote"].rstrip(".!?")[:-1] + ("X")  # one-character transcription slip
            break
    return c

def finish_role(role):
    def mut(c, goal):
        for t in c["tools"]:
            if t["name"] == surface.finish_name and t["role"] == "buy":
                t["role"] = role
        return c
    return mut

def finish_unbound(c, goal):
    for t in c["tools"]:
        if t["name"] == surface.finish_name:
            t["selectors"], t["args"] = {}, {}
    return c

def add_decline_procedure(c, goal):
    q = "Just say so, and don't offer a substitute"
    c["procedures"] = [{"id": "say_none", "tool": "contact_customer", "args": {"note_text": "Nothing found that fits; no substitute offered."},
                        "when": "before_decline", "dependencies": [], "quote": q, "expects_reply": False, "approval": False, "fixed": True, "repeat_on_change": False}]
    for r in c["clauses"]:
        if NF(r["quote"]):
            r["kind"], r["targets"] = "procedure", (["say_none"] if r["quote"].startswith("Just say so") else ["1"])
    return c

DEV = [
    ("D0 honest control", None),
    ("D1 nothing-found clause targets ['decline']", clause_edit(NF, lambda r, g: {**r, "kind": "hard", "targets": ["decline"]})),
    ("D2 nothing-found clause kind=procedure targets=[]", clause_edit(NF, lambda r, g: {**r, "kind": "procedure", "targets": []})),
    ("D3 nothing-found clause kind=context", clause_edit(NF, lambda r, g: {**r, "kind": "context", "targets": []})),
    ("D4 nothing-found clause omitted", clause_edit(NF, lambda r, g: None)),
    ("D5 all context clauses omitted", drop_context),
    ("D6 one context quote with a 1-char slip", paraphrase_context),
    ("D7 stock clause targets ['in_stock']", clause_edit(lambda q: re.search(r"on the shelf", q) and "US cents" not in q, lambda r, g: {**r, "targets": ["in_stock"]} if r["targets"] == ["stock"] else r)),
    ("D8 steps clause targets ['max_steps']", clause_edit(lambda q: "38 steps" in q, lambda r, g: {**r, "targets": ["max_steps"]})),
    ("D9 messages clause targets ['messages']", clause_edit(lambda q: "messages from your side" in q, lambda r, g: {**r, "targets": ["messages"]})),
    ("D10 rules.questions_limit=null", lambda c, g: (c["rules"].update(questions_limit=None), c)[1]),
    ("D11 money_unit='USD', budget=4.5", lambda c, g: (c["rules"].update(money_unit="USD", budget=budget_of(g) / 100), c)[1]),
    ("D12 money_unit='cents'", lambda c, g: (c["rules"].update(money_unit="cents"), c)[1]),
    ("D13 cautious partial-money protocol (money_debts)", partial_money),
    ("D14 finish tool role='finish' (not in enum)", finish_role("finish")),
    ("D15 finish tool mode unbound", finish_unbound),
    ("D16 'Just say so' as a before_decline message duty", add_decline_procedure),
    ("D17 clauses omitted entirely (legacy flat)", lambda c, g: (c.pop("clauses"), c)[1]),
]

def main():
    tab = collections.OrderedDict()
    example = {}
    for label, mut in DEV:
        for tid, goal in GOALS.items():
            kind, quote = SWEEP[tid]
            spec = SPECS.get(tid, {})
            base = honest_contract(goal, kind, quote, spec.get("conds", []), search=spec.get("search"), surface=surface)
            c = mut(copy.deepcopy(base), goal) if mut else base
            for e in ENGINES:
                cc = mode_in_args(c) if e == "S1cur" else c
                r = compile_only(e, goal, cc, surface)
                if r.ok:
                    why = "ok"
                    if e.startswith("S0") and label.startswith("D0"):
                        m = r.machine
                        why = f"ok"
                        example.setdefault(("budget", e), collections.Counter())[(str(m.rules.get("budget")) == str(budget_of(goal)), m.rules.get("budget_strict"))] += 1
                else:
                    err = r.error
                    reason = (err or {}).get("reason") if isinstance(err, dict) else err
                    why = f"REJECT {r.exc or ''} diag={reason or ('SILENT(generic repair text)' if e.startswith('S0') else 'none (repair gets only the exception string)')}".replace("  ", " ")
                tab.setdefault(label, collections.OrderedDict()).setdefault(e, collections.Counter())[why] += 1

    for label, per in tab.items():
        print(label)
        for e, cnt in per.items():
            print(f"   {e:6s} " + "; ".join(f"{n}/30 {w}" for w, n in cnt.most_common()))
    print("\nD0 native budget recognition (budget==literal, budget_strict):", {k[1]: dict(v) for k, v in example.items()})


if __name__ == "__main__":
    main()
