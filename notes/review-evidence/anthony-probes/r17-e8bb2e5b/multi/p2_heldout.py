"""P2 - Part B held-out generalisation sweep: 10 held-out goals x variant axes x {M0, M1}.
Every variant changes ONE axis of its matched control CTRL (same goal, same numbers, public boilerplate/budget/objective
wording, live tool names, integer US-cent prices with 'Prices are in US cents.', the team's own invented completeness
sentence in the search description so cheapest/no-fit goals are finishable). WALL changes all axes at once.
Usage: python3 p2_heldout.py [variants] [goals]"""
import sys, collections
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import hw
C = hw.C
WMX = {'usd_dec': 'usd_cur', 'eur_dec': 'eur_cur', 'credits_int': None, 'cents_int': 'cents_us'}
WMATCH = {'dollars': 'dollars_desc', 'USD': 'usd_sign_desc', 'EUR': 'eur_desc', 'credits': 'credits_desc', 'cents': 'cents_desc'}
ALL = ['CTRL', 'CTRL-plain', 'CTRL-C0', 'CTRL-C3', 'WB', 'WB-C0', 'WB-C3', 'WM', 'WMx', 'WO', 'WTc', 'WT1', 'WT2', 'WT3', 'WALL']
VARIANTS = sys.argv[1].split(',') if len(sys.argv) > 1 and sys.argv[1] else ALL
GOALS = sys.argv[2].split(',') if len(sys.argv) > 2 else list(C.GOALS)


def setup(gid, v):
    """-> (render kwargs, world kwargs, contract kwargs) or None when the axis does not apply to this goal."""
    g = C.GOALS[gid]
    unit_word = g['held_budget'][3]
    rk, wk, ck = dict(boiler='pub', budget='pub', obj='pub'), dict(surface='live', unit='cents_us', complete='team'), dict(arm='F0', scope='declare')
    if v == 'CTRL-plain':
        wk['complete'] = None; ck['scope'] = None
    if v in ('CTRL-C0', 'WB-C0'):
        ck['arm'] = 'C0'
    if v in ('CTRL-C3', 'WB-C3'):
        ck['arm'] = 'C3'
    if v.startswith('WB') or v == 'WALL':
        rk['boiler'] = 'held'
    if v in ('WM', 'WALL'):
        rk['budget'] = 'held'; ck['held_budget'] = True; wk['unit'] = WMATCH[unit_word]
    if v == 'WMx':
        x = WMX[g['held_budget'][4]]
        if x is None:
            return None
        rk['budget'] = 'held'; ck['held_budget'] = True; wk['unit'] = x
    if v == 'WO':
        if not (g.get('obj') == 'cheapest' or any(op == 'ne' for _, op, _, _ in g.get('preds', []))):
            return None
    if v in ('WO', 'WALL'):
        rk['obj'] = 'held'
    if v == 'WTc':
        wk['complete'] = 'held'
    if v == 'WT1':
        wk.update(surface='cursor', complete='team')
    if v in ('WT2', 'WALL'):
        wk.update(surface='cursor', complete='held')
    if v == 'WT3':
        wk.update(surface='pages', complete='held')
    return rk, wk, ck


print('P2 held-out sweep | variants', VARIANTS)
for label, eng in hw.ENGINES:
    print('engine', label, eng)
tally = collections.defaultdict(lambda: collections.Counter())
for gid in GOALS:
    g = C.GOALS[gid]
    print(f'\n=== {gid}')
    for v in VARIANTS:
        s = setup(gid, v)
        if s is None:
            print(f'   {v}: n/a for this goal')
            continue
        rk, wk, ck = s
        q, parts = hw.render(gid, **rk)
        print(f'  -- {v}: {q}')
        for label, eng in hw.ENGINES:
            w = hw.World(gid, q, **wk)
            c = hw.contract(gid, w, parts, **ck)
            items = tuple(it['key'] for it in c['items'])
            r = hw.run(eng, w, c, items=items)
            verdict, accepted = hw.line(f'{label} {v:10s} {gid}', gid, r)
            t = tally[(label, v)]
            t['runs'] += 1; t[verdict] += 1; t['compiled'] += accepted
            t['steps'] += len(w.calls); t['msgs'] += len(w.messages); t['infer'] += len(r.proxy.requests)
            t['viol'] += bool(w.violations)
            cls = 'nofit' if g.get('nofit') else 'cheapest' if g.get('obj') == 'cheapest' else 'plain'
            tally[(label, v, cls)]['runs'] += 1; tally[(label, v, cls)][verdict] += 1

print('\n=== tally per engine x variant: RIGHT/runs | compiled | WRONG-BUY | WRONG-DECLINE | STOP | mean steps/msgs/infer | limit violations')
for v in VARIANTS:
    row = []
    for label, _ in hw.ENGINES:
        t = tally[(label, v)]
        if not t['runs']:
            continue
        n = t['runs']
        row.append(f"{label}: {t['RIGHT']}/{n} comp={t['compiled']}/{n} wrongbuy={t['WRONG-BUY']} wrongdecl={t['WRONG-DECLINE']} stop={t['STOP']} "
                   f"st={t['steps']/n:.1f} m={t['msgs']/n:.1f} inf={t['infer']/n:.1f} viol={t['viol']}")
    print(f'{v:10s} | ' + ' || '.join(row))
print('\n=== by goal class (plain / cheapest / nofit): RIGHT/runs')
for v in VARIANTS:
    print(f'{v:10s} | ' + ' || '.join(f"{label}: " + ' '.join(f"{cls}={tally[(label, v, cls)]['RIGHT']}/{tally[(label, v, cls)]['runs']}" for cls in ('plain', 'cheapest', 'nofit')) for label, _ in hw.ENGINES))
