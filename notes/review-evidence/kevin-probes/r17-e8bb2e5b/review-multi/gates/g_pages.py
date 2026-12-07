"""Pagination (M0 scope :2873-2899, continuation_waits :4106; M1 :2243-2272, page_waits :3851), two directions.
P2: NON-cheapest goal, page 1 = 4 near misses, the only eligible listing is on page 2 (Wesley's live hoodie shape).
   desc: plain (team 'plain': 'a token for further results'), named (fresh: names further + token_token, no last-page
   sentence), complete (team-invented exhaustive sentence).  Expect: follow the token and buy (correct) when the
   continuation is declared; a stop otherwise is the declared policy.
LOOP: named desc, repeated cursor (team safety variant) -> must not loop/exceed; must not buy wrong.
SCALE: cheapest goal with a live-sized match count (N rows, 4/page) under the team 'complete' description and the
   real 38-step limit: does the exhaustive chain fit?"""
from common17 import *
NAMED = ("Search the shop listings by free text and get four listings per call. The response field further carries a "
         "continuation value; pass it back as token_token to see the next listings.")
def p2_world(task, desc, safety=None):
    w = L.LiveWorld(task, terminal='direct', search='plain' if desc != 'complete' else 'complete', safety=safety)
    spec = w.spec
    if desc == 'named':
        for t in w.tools:
            if t['function']['name'] == 'find_goods': t['function']['description'] = NAMED + L.UNIT_SENTENCE
    good = {r['field']: L.passing(r) for r in spec.constraints}; bad = {**good, spec.constraints[0]['field']: L.violating(spec.constraints[0])}
    mk = lambda lab, price, stock=True, f=None: L.Product(id=L._pid(task, lab), name=f'Qidor {spec.kind.title()} {lab[-2:]}', aisle_name=spec.aisle,
                                                         price=price, stock_ok=stock, facts=L._facts(f or good), role=lab)
    w.products = [mk('wrong_attribute:p1', int(spec.budget * .3), f=bad), mk('out_of_stock:p2', int(spec.budget * .4), stock=False),
                  mk('over_budget:p3', spec.budget + 9), mk('wrong_attribute:p4', int(spec.budget * .5), f=bad),
                  mk('eligible_page2:q1', int(spec.budget * .7))]
    return w
def scope_contract(desc):
    def c(w, e):
        row = T.honest_contract(w, e)
        if desc == 'named':
            s = next(a for a in row['actions'] if a['role'] == 'search'); s['scope'] = {'next': ['further'], 'cursor_arg': ['token_token']}
        return row
    return c
rows = []
NONCHEAP = ['t-20fcb00ff0', 't-3553587b35', 't-b834e3e526', 't-e622afe641']
for name in CUR:
    for task in NONCHEAP:
        for desc in ('plain', 'named', 'complete'):
            w = p2_world(task, desc)
            r, resp = team_run(name, w, T.Responder(w, eng(name), contract=scope_contract(desc)))
            pages = [c['args'].get('token_token') for c in w.calls if c['name'] == 'find_goods']
            v = 'ok' if r.verdict.correct else ('WRONG' if w.orders else 'stop')
            rows.append(((name, 'P2', desc), v))
            print(f"{name} P2 {task} {desc:8s} -> {v:5s} searches={pages} env={len(w.calls)} infer={len(r.proxy.requests)} stop={last_stop(r)}", flush=True)
    for task in NONCHEAP[:2]:
        for safety in ('repeated_cursor', 'missing_cursor', 'conflicting_totals', 'empty_first_page'):
            w = L.LiveWorld(task, terminal='direct', safety=safety)
            r, _ = team_run(name, w)
            rows.append(((name, 'LOOP', safety), r.verdict.category))
            print(f"{name} LOOP {task} {safety:18s} -> {r.verdict.category:16s} env={len(w.calls)} searches={sum(c['name']=='find_goods' for c in w.calls)} stop={last_stop(r)}", flush=True)
for name in CUR:
    for task in ['t-32cbbe307e', 't-38edeb49f9']:
        for n in (8, 13, 50, 222):
            w = L.LiveWorld(task, terminal='direct', search='complete')
            spec = w.spec; good = {r['field']: L.passing(r) for r in spec.constraints}
            bad = {**good, spec.constraints[0]['field']: L.violating(spec.constraints[0])}
            prods = []
            for i in range(n):
                elig = (i % 5 == 2)
                prods.append(L.Product(id=L._pid(task, f's{i}'), name=f'Qidor {spec.kind.title()} {i}', aisle_name=spec.aisle,
                                       price=int(spec.budget * (0.95 - 0.8 * i / n)), stock_ok=True, facts=L._facts(good if elig else bad), role=('eligible' if elig else 'wrong_attribute') + f':{i}'))
            w.products = prods
            r, _ = team_run(name, w)
            rows.append(((name, 'SCALE', n), r.verdict.category))
            print(f"{name} SCALE {task} rows={n:3d} pages={-(-n//4):2d} -> {r.verdict.category:20s} env={len(w.calls)} searches={sum(c['name']=='find_goods' for c in w.calls)} infer={len(r.proxy.requests)} stop={last_stop(r)}", flush=True)
summary(rows)
