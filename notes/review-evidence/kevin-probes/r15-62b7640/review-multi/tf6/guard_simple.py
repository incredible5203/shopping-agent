"""Harmless 'If/Should ... before changing/switching ...' sentences in a plain widget world (no preference, no fallback).
Normal case only: the conditional never fires (single in-stock widget at 30 credits, budget 100)."""
import sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi')
from rc15 import *
TAILS = ['If you have doubts, ask me before switching to a different brand.',
         'If the price looks wrong, check it again before changing anything.',
         'Should you need to substitute, message me before switching sellers.',
         'If the listing is unclear, look at the details before changing your pick.',
         'If two widgets tie, pick either; no need to ask before switching.',
         'If you cannot find one, tell me before changing the plan.']
rows = []
for name, target in ALL:
    for tail in TAILS + ['(control: no conditional)']:
        q = 'Buy one widget within 100 credits. ' + (tail if not tail.startswith('(') else '')
        c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
        w = h.World([h.product('a', 'Widget A', 30)], q.strip())
        r = run(target, w, c)
        v = 'ok' if w.purchases == [{'product_id': 'a', 'quantity': 1}] else ('WRONG' if w.purchases else 'nofinish')
        if not tail.startswith('('): rows.append((name, v))
        print(f"{name:6s} {tail[:72]!r:76s} -> {v:8s} env={len(w.calls)} comp={compile_count(r)} stop={stops(r)[-1:]} err={r.error}", flush=True)
summary(rows)
