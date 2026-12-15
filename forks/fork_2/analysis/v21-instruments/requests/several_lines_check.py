"""Checks for the fork_3 session's replica request (several_lines, unit_counts): per world of races 50-54, the cart tools
that take a list of lines, the world's reading in the repaired replay (roles_v21: validated against cart views, or whole),
and the form of their answers. Read-only. usage: python3 -I -B several_lines_check.py"""
import sys, os, pickle, json, collections, re
R_ = '/work/_tensor/oro/private/oro'
sys.path.insert(0, R_ + '/forks/fork_2/analysis/v21-instruments/replay'); sys.path.insert(0, R_ + '/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E, roles_v21 as R
PID = re.compile(r'^p-[0-9a-f]{12}$')
for race in (50, 51, 52, 53, 54):
    W = f'/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-replay{race}'
    state = R.load(E, W + f'/roles{race}.json')
    eps = pickle.load(open(W + f'/eps{race}.pkl', 'rb'))
    tools = collections.defaultdict(lambda: collections.Counter())
    forms = collections.defaultdict(collections.Counter)
    for e in eps:
        b = e['body']
        if not b: continue
        for c in E.calls_of(b):
            if c['role'] != 'cart': continue
            lst = next((v for v in (c['args'] or {}).values() if isinstance(v, list)), None)
            key = (b.get('family'), c['tool'])
            tools[key]['calls'] += 1
            if lst is not None:
                tools[key]['list args'] += 1
                inner = R.inner_of(E, c['obs'])
                if isinstance(inner, dict):
                    rows = next((v for v in inner.values() if isinstance(v, list) and v and all(isinstance(r, dict) for r in v)), None)
                    if rows is None and all(isinstance(v, bool) for v in inner.values()) and inner:
                        forms[key]['bare flag'] += 1
                    elif rows is not None:
                        keys = list(rows[0].keys())
                        ints = [k for k in keys if isinstance(rows[0][k], (int, float)) and not isinstance(rows[0][k], bool)]
                        forms[key]['rows, first number ' + (ints[0] if ints else '?')] += 1
                    else:
                        forms[key]['other'] += 1
    status = {w: r['status'] + ('/' + str(r.get('share')) if r.get('share') else '') for w, r in state['worlds'].items()}
    for (fam, tool), cnt in sorted(tools.items(), key=lambda kv: str(kv[0])):
        if cnt['list args'] > 0.5 * cnt['calls']:
            print(race, fam, tool, dict(cnt), 'world reading:', status.get(fam), '| answers:', dict(forms[(fam, tool)].most_common(3)))
    print(race, 'worlds:', len(state['worlds']), '| with a list-of-lines cart tool:', len({f for (f, t), c in tools.items() if c['list args'] > 0.5 * c['calls']}))
