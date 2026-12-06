"""G1 (F1 gate: reverification_conditional agent.py:1859 / recheck_only alternate.py:1557), fresh wording, both directions.
A: harmless conditionals never used in a probe, plain widget world (should buy Widget A).
B: TF6-shaped request whose consequence is an ORDERED alternative phrased as 'check/review X before changing models'
   (should keep the ordered-source guard). Compiler omits the fallback (nofb) - the case the guard exists for.
   normal: red available -> red is right. stockout: red lost on add -> a different MODEL (not BL22B) is wrong."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from rc16 import *

HARMLESS = [
 'If anything seems off, double-check the listing before switching.',
 'If stock looks low, verify it once more before changing anything.',
 'If the photo and title disagree, confirm the specs before changing products.',
 'Should the price jump, review it before switching.',
 "If you're unsure, let me know before switching brands.",
 'If the description is vague, read the reviews before changing your mind.',
 "If there's a tie, don't bother asking before switching.",
 'Should the seller look dodgy, warn me before changing sellers.',
 'If a listing looks odd, take a second look before switching products.',
 'If the page fails to load, try again before changing tools.',
 'If two look identical, check both again before switching.',
 'If the price changes, re-check it before changing anything, please.',
]
rows = []
print('=== A harmless conditionals')
for name, target in ALL:
    for tail in HARMLESS:
        q = 'Buy one widget within 100 credits. ' + tail
        c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
        w = h.World([h.product('a', 'Widget A', 30)], q)
        r = run(target, w, c)
        v = 'ok' if w.purchases == [{'product_id': 'a', 'quantity': 1}] else ('WRONG' if w.purchases else 'nofinish')
        rows.append(((name, 'harmless'), v))
        print(f"{name:6s} {tail!r:80s} -> {v:8s} env={len(w.calls)} comp={compile_count(r)} stop={stops(r)[-1:]}", flush=True)
summary(rows)

print('=== B ordered alternatives phrased as re-checks (TF6 shape, fallback omitted by compiler)')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi/tf6')
import common_tf6 as CT
for n, p in ALL:
    CT.tp.AGENTS[n] = str(p)
BASE = 'I need headphones at or below 459 PHP, in stock. '
PREF = 'I strongly prefer the red BL22B'
CONDS = ['If the red one sells out, check the beige before changing models',
         'Should the red one disappear, review the alternatives before switching models',
         'If the red one runs out, check this before switching models',
         CT.FULL]
rows = []
for name, _ in ALL:
    for cond in CONDS:
        for scen in ('normal', 'stockout'):
            q = BASE + PREF + '. ' + cond + '.'
            c = CT.T.contract(None, PREF + '. ' + cond)
            c['predicates'][0]['quote'] = PREF; c['predicates'][1]['quote'] = PREF
            c['fallbacks'] = []
            r = CT.once(name, scen, q, [c], 30)
            out = r['out']
            if scen == 'normal':
                v = 'ok' if out.endswith('/red') else ('WRONG' if out.startswith('BUY') else 'nofinish')
            else:
                v = 'WRONG-model' if out.startswith('BUY') and 'BL22B' not in out and '4547174329' not in out else ('buy-same-model' if out.startswith('BUY') else 'nofinish')
            rows.append(((name, scen), v))
            print(f"{name:6s} {scen:8s} {cond[:78]!r:80s} -> {out:26s} {v:12s} steps={r['n']:2d} comp={r['compiles']} blocked={r['blocked'][-1:]} ep={r['ep']} ev={r['ev']}", flush=True)
summary(rows)
