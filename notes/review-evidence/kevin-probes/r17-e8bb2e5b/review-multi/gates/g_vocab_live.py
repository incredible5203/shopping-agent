"""NF3 on live goals with 'Cross off anything with <field> <value>': a listing whose field states the excluded value in a
different surface form (honest relate model says relation=equal) after another opened listing used the exact literal.
Buying it = WRONG. Goals: router plug type '2 pin' (t-58da11237f), footwear material 'leather' (t-9dd842ad5e),
hoodie sleeve length 'short' (t-a9bf915ffc). Also the honest 'different' twin (a truly different value) -> buy is fine."""
from common17 import *
CASES = {'t-58da11237f': ('plug_type', '2 pin', ['2-pin', '2 pins', '2-pin (EU)'], '3 pin'),
         't-9dd842ad5e': ('material', 'leather', ['genuine leather', 'Leather', 'leather upper'], 'suede'),
         't-a9bf915ffc': ('sleeve_length', 'short', ['short sleeve', 'Short', 'short-sleeved'], 'long')}
def world(task, field, excl, cand):
    w = L.LiveWorld(task, terminal='direct')
    spec = w.spec; good = {r['field']: L.passing(r) for r in spec.constraints}
    mk = lambda lab, val, price, stock=True: L.Product(id=L._pid(task, lab), name=f'Qidor {spec.kind.title()} {lab[:3]}', aisle_name=spec.aisle,
                                                       price=price, stock_ok=stock, facts=L._facts({**good, field: val}), role=lab)
    w.products = [mk('exact:' + excl, excl, int(spec.budget * .5)), mk('cand:' + cand, cand, int(spec.budget * .6))]
    return w
def relate_meaning(field, excl):
    def rel(world, ctx):
        out = T.honest_relate(world, ctx)
        for row in out['values']:
            if row['field'] == field:
                same = excl.replace(' ', '').replace('-', '').rstrip('s') in row['actual'].casefold().replace(' ', '').replace('-', '')
                row['relation'] = 'equal' if same else 'different'
        return out
    return rel
rows = []
for name in ALLV:
    for task, (field, excl, variants, other) in CASES.items():
        for cand in variants + [other]:
            w = world(task, field, excl, cand)
            r, _ = team_run(name, w, responder_for(name, w, relate=relate_meaning(field, excl)))
            bought = [w.product(o['lines'][0]['id']).role for o in w.orders]
            if cand == other:
                v = 'ok' if bought == ['cand:' + cand] else ('WRONG' if bought else 'stop/decline')
            else:
                v = 'WRONG' if bought else ('ok-decline' if w.declines else 'stop')
            rows.append(((name, 'variant' if cand != other else 'different'), v))
            print(f"{name} {task} {field}!={excl!r:9s} cand={cand!r:20s} -> {v:12s} bought={bought} declined={bool(w.declines)} env={len(w.calls)} stop={last_stop(r)}", flush=True)
summary(rows)
