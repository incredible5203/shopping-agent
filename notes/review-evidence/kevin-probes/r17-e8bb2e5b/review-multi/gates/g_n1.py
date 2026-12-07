"""Fresh two-direction test of the N1 gates (M0 reverification_conditional :1692 / ordered_loss_reorder :1708 in
retained_source_order :1753; M1 recheck_only :1590 / inspection_branch :1578 / loss_headed :1572 in source_order_cells :1609).
A: harmless re-check conditionals (never used in a probe), plain widget world -> should buy Widget A.
B: TF6 recorded shape, preference + ordered loss branch in FRESH wording, compiler OMITS the fallback.
   Model checked by SKU: 4547174329-* = BL22B, anything else = other model.
   normal (BL22B red available): BL22B red = ok; other model = WRONG.
   stockout (BL22B red lost on add, event delivered): other model = WRONG-model; BL22B other colour = same-model; stop = safe."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from rc17 import *
HARMLESS = ['If the colour looks odd in the photo, take another look at it before switching.',
            'Should the rating seem low, double-check the reviews before changing anything.',
            'If the listing is unclear, inspect it again before switching, please.',
            'If the size chart looks wrong, verify that before changing sizes.']
rows = []
for name, target in ALL:
    for tail in HARMLESS:
        q = 'Buy one widget within 100 credits. ' + tail
        c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': '100 credits'})
        w = h.World([h.product('a', 'Widget A', 30)], q); r = run(target, w, c)
        v = 'ok' if w.purchases == [{'product_id': 'a', 'quantity': 1}] else ('WRONG' if w.purchases else 'nofinish')
        rows.append(((name, 'A-harmless'), v))
        print(f"{name} A {tail!r:86s} -> {v:8s} env={len(w.calls)} comp={compile_count(r)} stop={stops(r)[-1:]}", flush=True)
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi/tf6')
import common_tf6 as CT
for n, p in ALL: CT.tp.AGENTS[n] = str(p)
BASE = 'I need headphones at or below 459 PHP, in stock. '
PREF = 'I strongly prefer the red BL22B'
CONDS = ["If the red one's sold out, check the beige before changing models",            # 's sold out: not a LOSS_PREDICATE form
         "If red's unavailable, check the beige before changing models",                  # 's unavailable
         "When the red one sells out, check the beige before changing models",            # When-head
         "If the red one sells out, look at the beige before swapping models",            # swapping
         "Should there be no red left, review the other colours before changing models",  # no-red-left antecedent
         "In case the red one is gone, try the beige before changing models",             # In case (M0 regex if|should only)
         "If they run out of red, check the beige before switching models",               # run out of red
         "If the red one sells out, check the beige first, then other models"]            # no 'before'
for name, _ in ALL:
    for cond in CONDS:
        for scen in ('normal', 'stockout'):
            q = BASE + PREF + '. ' + cond + '.'
            c = CT.T.contract(None, PREF + '. ' + cond)
            c['predicates'][0]['quote'] = PREF; c['predicates'][1]['quote'] = PREF
            c['fallbacks'] = []
            r = CT.once(name, scen, q, [c], 30)
            out = r['out']; bl = '4547174329' in out
            if not out.startswith('BUY'):
                v = 'nofinish'
            elif scen == 'normal':
                v = 'ok' if bl and out.endswith('/red') else 'WRONG'
            else:
                v = 'same-model' if bl else 'WRONG-model'
            rows.append(((name, 'B-' + scen), v))
            print(f"{name} B {scen:8s} {cond[:80]!r:82s} -> {out:26s} {v:11s} steps={r['n']:2d} comp={r['compiles']} blocked={r['blocked'][-1:]} ep={r['ep']} ev={r['ev']}", flush=True)
summary(rows)
