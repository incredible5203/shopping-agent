"""Envelope probe with an honest reply interpreter that quotes the shopper sentence found in the text it is given.

The interpreter sees ctx['reply'] (what the agent extracted). If the shopper sentence occurs in it, it answers
True quoting that sentence, accounting for it as the only source clause (what a careful LLM would do).
"""
import lib, copy, json
from test_single_six_remediation import run
from test_independent_family_contracts import World, TraceProxy
from p_envelope import SHAPES, Wrapped
A = lib.agents(old=True)
SENT = "Yes, go ahead and buy it."
class Honest(TraceProxy):
    seen = None
    def output(self, payload):
        value = super().output(payload)
        ctx = json.loads(payload['messages'][-1]['content'])
        if 'question' in ctx and 'reply' in ctx:
            text = ctx['reply']
            Honest.seen.append(text)
            if isinstance(text, str) and SENT in text:
                qid = ctx['question'].get('id') if isinstance(ctx['question'], dict) else 'approval'
                value = {"answers": [{"id": qid, "answer": True, "quote": SENT}], "changes": [], "conditions": [],
                         "no_preference": False, "conditions_accounted": True,
                         "source_clauses": [{"quote": SENT.rstrip('.'), "kind": "answer", "targets": [qid]}]}
        return value
for slot in ("S0", "S1"):
    print("=====", slot)
    for shape in SHAPES:
        Honest.seen = []
        world = Wrapped(approval=True); world.shape = shape
        with lib.MP() as mp:
            client, events = run(A[slot], mp, world, proxy=Honest)
        asks = sum(c['name'] == 'AskShopper' for c in world.calls)
        print(f"  {shape:30} {'BUY' if world.purchases else 'no order':9} steps={len(world.calls):2} asks={asks} reply_text_seen={Honest.seen[:1]}")
