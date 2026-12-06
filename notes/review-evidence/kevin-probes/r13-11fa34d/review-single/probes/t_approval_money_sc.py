"""Same as t_approval_money, but the reply interpretation also carries split source_clauses
(consent clause kind 'answer', budget clause kind 'answer'), as a richer model output might."""
import json, re
import lib13
from lib13 import A, MP
from test_single_six_remediation import run
from test_independent_family_contracts import World, product, TraceProxy
class SC(TraceProxy):
    def output(self, payload):
        out = super().output(payload)
        ctx = json.loads(payload["messages"][-1]["content"])
        if isinstance(out, dict) and "question" in ctx and "reply" in ctx and "answers" in out:
            reply = str(ctx["reply"]) if not isinstance(ctx["reply"], dict) else json.dumps(ctx["reply"])
            parts = [p.strip() for p in re.split(r"[,;!]", self.world.observations[-1].get("reply", "") if isinstance(self.world.observations[-1], dict) else reply) if p.strip()]
            out["source_clauses"] = [{"quote": p.rstrip("."), "kind": "answer"} for p in parts]
            out["conditions_accounted"] = True
        return out
REPLIES = ["Yes please, at most 100 credits.", "Yep, at most 100 credits.", "Absolutely, at most 100 credits."]
for slot in ("S0", "S1"):
    row = []
    for reply in REPLIES:
        w = World(products=[product(price=30)], approval=True); w.shopper = lambda m, reply=reply: reply
        with MP() as mp:
            run(A[slot], mp, w, None, SC)
        row.append(("B" if w.purchases else "-") + str(w.reply_count))
    print(slot, row)
