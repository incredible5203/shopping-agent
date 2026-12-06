"""A07: live shopper need-disclosure templates (verbatim shapes from contract.8 feedback) vs hidden-need goals.

World = A06 row B-ack (currency declared, cart total unit present, cart ack without 'id') so that only the
reply wording varies. The honest reply interpretation labels the need clause 'change' and the explanatory
tail 'neutral'. T0 (no tail) is the matched control.
"""
import sys, os, copy
sys.path.insert(0, os.path.dirname(__file__))
from llib import *
import a06_post_compile as a6

TEMPLATES = [
    ("T0 control (no tail)", "I am set on {f} matching {v}.", None),
    ("T1 however pleasant", "I am set on {f} matching {v}, however pleasant other options look.", "however pleasant other options look"),
    ("T2 I am afraid, as", "I must have {f} in {v}, I am afraid, as my shop customers expect nothing less.", "I am afraid, as my shop customers expect nothing less"),
    ("T3 cannot bend", "Regarding {f}, I require {v}, and I cannot bend on this.", "and I cannot bend on this"),
    ("T4 tide tables", "I am firm that {f} should read {v}, much as the tide tables do.", "much as the tide tables do"),
    ("T5 nothing short", "Allow me to be plain: I want {f} that offers {v}, and nothing short of it.", "and nothing short of it"),
    ("T6 told my team", "Do take {f} to mean {v} only, as I told my team this morning.", "as I told my team this morning"),
    ("T7 rule of my counter", "The rule of my counter is that {f} must come out as {v}.", None),
]

class Shop(a6.W):
    def __init__(self, *a, template=None, **k):
        super().__init__(*a, **k)
        self.template = template
    def shopper(self, text):
        reply, meaning = World.shopper(self, text)
        if meaning["kind"] == "need":
            n = meaning["need"]
            reply = self.template[1].format(f=n["field"], v=n["value"])
            meaning = {**meaning, "tail": self.template[2]}
        return reply, meaning

class Honest(a6.M):
    def reply(self, ctx):
        text = ctx["reply"]
        meaning = next((m for t, rep, m in reversed(self.world.meanings) if rep == text), None)
        if not meaning or meaning["kind"] != "need":
            return super().reply(ctx)
        n, tail, q = meaning["need"], meaning.get("tail"), ctx["question"]
        target = "new:" + str(q.get("item") or "1") + ":" + n["field"]
        body = text.rstrip(".")
        if tail:
            body = body[:body.index(tail)].rstrip(", ")
        action = "replace" if self.engine.startswith("S0") else "add"
        out = {"answers": [], "changes": [{"action": action, "target": target, "field": n["field"], "op": "eq", "value": n["value"], "unit": "", "hard": True, "quote": body}],
               "conditions": [], "no_preference": False, "conditions_accounted": True,
               "source_clauses": [{"quote": body, "kind": "change", "targets": [target]}] + ([{"quote": tail, "kind": "neutral", "targets": []}] if tail else [])}
        return out

for tid in ("t-43bc201724", "t-6fd2a792df"):
    cat, spec, goal = catalogs()[tid], SPECS[tid], GOALS[tid]
    print(f"\n### {tid} expect {cat['expect']}")
    for tpl in TEMPLATES:
        for e in ("S0sub", "S0cur", "S1cur"):
            surface = Surface("B")
            c = honest_contract(goal, spec["kind"], spec["quote"], spec["conds"], search=spec["search"], surface=surface)
            if e == "S1cur":
                c = mode_in_args(c)
            w = Shop(goal, cat["products"], surface, needs=cat["needs"], cart_currency=True, ack_noid=True, template=tpl)
            model = Honest(w, e, c, currency_quote=a6.CUR, cost="unit")
            mod = AGENTS[e]; mod.ProxyClient = lambda **k: model
            ev = []
            mod.run_episode(episode(goal, surface), telemetry=ev)
            blocked = sorted({str(x.get("reason")) for x in ev if x.get("event") == "blocked"})
            qs = [m[:70] for m in w.messages]
            print(f"  {tpl[0]:22s} {e:5s} {w.outcome:18s} msgs={len(w.messages)} steps={len(w.calls):2d}" + (f" blocked={blocked}" if blocked else ""))
            for m, a in zip(w.messages[1:], w.replies[1:]):
                print(f"        extra Q: {m[:110]!r}")
