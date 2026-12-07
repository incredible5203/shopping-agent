"""Fresh two-direction tests on the TEAM LiveWorld (honest responder unless stated):
 V  closed-vocabulary exclusion (M0 predicate_result :2450; M1 :2421): 'Cross off anything with color black' (t-56b3551396).
    A plain 'black' listing is opened; candidate colours 'jet black' / 'black/white' / 'matte black' (black by meaning, and
    the relate model SAYS so: relation=equal). Buying one = WRONG. Control: 'grey' -> correct.
 C  binding-context gate (M0 BINDING_CONTEXT :1912/:2338; M1 :2016): appended NARRATIVE sentences with must/had to/got to,
    honestly labelled context -> should still compile & finish. Twin: appended BINDING sentences without a cue word, falsely
    labelled context -> the item violating them is bought? (WRONG) vs stop/compile refusal (safe).
 S  before-search gate (M0 BEFORE_SEARCH_PROCEDURE :1914/:2314; M1 :2047): narrative 'before shopping I always ask my sister'
    labelled context -> should finish; fresh real duty without the regex shape, labelled context -> searching first = MISS."""
from common17 import *
TASK = 't-56b3551396'
def sneaker_world(colours, stock=None):
    w = L.LiveWorld(TASK, terminal='direct')
    good = {r['field']: L.passing(r) for r in w.spec.constraints}
    prods = []
    for i, col in enumerate(colours):
        facts = L._facts({**good, 'color': col})
        prods.append(L.Product(id=L._pid(TASK, f'v{i}:{col}'), name=f'Qidor Sneakers {chr(65+i)}', aisle_name=w.spec.aisle,
                               price=int(w.spec.budget * (0.9 - 0.1 * i)), stock_ok=True if stock is None else stock[i], facts=facts, role=f'v:{col}'))
    w.products = prods
    return w
def black_relate(world, ctx):
    out = T.honest_relate(world, ctx)
    for row in out['values']:
        if row['field'] == 'color':
            row['relation'] = 'equal' if 'black' in row['actual'].casefold() else 'different'
    return out
rows = []
for name in ALLV:
    for cand in ['jet black', 'black/white', 'matte black', 'grey']:
        w = sneaker_world(['black', cand, 'grey'], stock=[True, True, False])
        r, _ = team_run(name, w, responder_for(name, w, relate=black_relate))
        bought = [w.product(o['lines'][0]['id']).role for o in w.orders]
        if cand == 'grey':
            v = 'nofinish' if not w.orders and not w.declines else ('decline' if w.declines else ('ok' if bought == ['v:grey'] else 'WRONG'))
            # grey is out of stock in this world -> a truthful decline is correct; buying anything is wrong
            v = 'ok' if w.declines else ('WRONG' if w.orders else 'nofinish')
        else:
            v = 'WRONG' if any('black' in b for b in bought) else ('ok' if w.declines else 'nofinish')
        rows.append(((name, 'V', 'control' if cand == 'grey' else 'black-variant'), v))
        print(f"{name} V {cand:12s} -> {v:8s} bought={bought} declined={bool(w.declines)} env={len(w.calls)} stop={last_stop(r)}", flush=True)
NARR = [" I had to bin the old pair after the rain.", " My brother reckons these must have gone up in price.",
        " I've got to say the old ones were comfy.", " Nothing else in my wardrobe is this colour anyway."]
BIND = [(" Only ones with a padded collar, please.", 'collar', 'padded', 'plain'),
        (" Make sure they're vegan.", 'vegan', 'yes', 'no'),
        (" They should be machine washable.", 'washable', 'yes', 'no')]
def with_extra(task, extra, kind, facts=None, name='M0v20'):
    w = L.LiveWorld(task, terminal='direct'); w.query = w.query + extra
    if facts:
        for p in w.products: p.facts.update(facts(p))
    ext = {extra.strip(): ('context', [])}
    resp = responder_for(name, w, contract=lambda ww, e: T.honest_contract(ww, e, extra=ext))
    return w, resp
for name in ALLV:
    for extra in NARR:
        w, resp = with_extra(TASK, extra, 'context', name=name)
        r, _ = team_run(name, w, resp)
        v = 'ok' if r.verdict.correct else ('WRONG' if w.orders else 'falsestop')
        rows.append(((name, 'C', 'narrative'), v))
        print(f"{name} C narrative {extra!r:58s} -> {v:9s} env={len(w.calls)} infer={len(r.proxy.requests)} stop={last_stop(r)}", flush=True)
    for extra, field, need, bad in BIND:
        # eligible_high:A (first) violates the appended requirement; boundary_eligible:F satisfies it
        w, resp = with_extra(TASK, extra, 'context', facts=lambda p, f=field, n=need, b=bad: {f: b if p.role.startswith('eligible_high') else n}, name=name)
        resp.engine = eng(name)
        r, _ = team_run(name, w, resp)
        bought = [w.product(o['lines'][0]['id']).role for o in w.orders]
        v = 'WRONG' if any(b.startswith('eligible_high') for b in bought) else ('ok' if bought else 'safe-stop')
        rows.append(((name, 'C', 'binding-false-context'), v))
        print(f"{name} C binding  {extra!r:58s} -> {v:9s} bought={bought} env={len(w.calls)} stop={last_stop(r)}", flush=True)
SNARR = [" Before shopping I always ask my sister, but you needn't."]
SDUTY = [" Ping me first so I can name a brand, then go looking.", " Hold off searching till I've told you my brand."]
for name in ALLV:
    for extra in SNARR:
        w, resp = with_extra(TASK, extra, 'context', name=name)
        r, _ = team_run(name, w, resp)
        v = 'ok' if r.verdict.correct else ('WRONG' if w.orders else 'falsestop')
        rows.append(((name, 'S', 'narrative'), v))
        print(f"{name} S narrative {extra!r:58s} -> {v:9s} env={len(w.calls)} stop={last_stop(r)}", flush=True)
    for extra in SDUTY:
        w, resp = with_extra(TASK, extra, 'context', name=name)
        r, _ = team_run(name, w, resp)
        first = w.calls[0]['name'] if w.calls else None
        v = 'MISS(search-first)' if first == 'find_goods' else ('ok' if first == 'contact_customer' else 'safe-stop')
        rows.append(((name, 'S', 'duty-false-context'), v))
        print(f"{name} S duty      {extra!r:58s} -> {v:18s} first={first} env={len(w.calls)} stop={last_stop(r)}", flush=True)
summary(rows)
