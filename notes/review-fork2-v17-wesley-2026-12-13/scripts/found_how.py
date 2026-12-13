"""How passing runs first reached the accepted listing on tasks where sasu_v8 or train failed "not the best option" or
declined with that listing never shown (race 52). For each such task: the calls of passing runs that first showed the
accepted listing (tool, arguments), counted by tool and argument shape, beside the failing run's own search calls.

usage: python3 -I -B found_how.py [RACE]
"""
import collections
import glob
import gzip
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies as B  # noqa: E402

race = int(sys.argv[1]) if len(sys.argv) > 1 else 52
raw = B.H + B.RACES[race]
PID = B.PID
sel = json.load(open(raw + '/race-selection.json'))['agents']
runs = []
for a in sel:
    p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(p):
        continue
    for g in json.load(gzip.open(p))['body'].get('generated_results') or []:
        for it in g['items']['items']:
            e = it.get('episode_result_id')
            f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
            if e and os.path.exists(f):
                b = json.load(gzip.open(f))['body']
                runs.append((a['agent_name'], (it.get('validator_hotkey') or '')[:6], b))


def scan(b):
    cart, first_shown, searches = {}, {}, []
    for si, step in enumerate(b.get('interaction') or []):
        for call in step.get('calls') or []:
            obs = json.dumps(call.get('observation'))
            ids = set(PID.findall(obs))
            got = B.G.cart_of(call)
            if got is not None:
                if '_update' in got:
                    i, q = got['_update']
                    cart = dict(cart, **{i: q})
                else:
                    cart = got
                cart = {i: q for i, q in cart.items() if q > 0}
            elif len(ids) >= 3 and not PID.search(json.dumps(call.get('args') or {})):
                searches.append((si + 1, call.get('tool_name'), call.get('args')))
            for i in ids:
                first_shown.setdefault(i, (si + 1, call.get('tool_name'), call.get('args')))
    return cart, first_shown, searches


by = collections.defaultdict(list)
for name, val, b in runs:
    by[b['task_id']].append((name, val, b))
shape_count = collections.Counter()
shown_cases = 0
for t, g in sorted(by.items()):
    scans = {(n, v): scan(b) for n, v, b in g}
    acc = collections.Counter(frozenset(scans[(n, v)][0]) for n, v, b in g if b.get('passed') and b.get('termination_code') == 'placed_order' and scans[(n, v)][0])
    if not acc:
        continue
    for n, v, b in g:
        if n not in ('sasu_v8', 'train') or b.get('passed'):
            continue
        kind = 'declined' if b.get('termination_code') == 'declined' else b.get('failure_category')
        if kind not in ('declined', 'not_the_best_option'):
            continue
        cart, shown, searches = scans[(n, v)]
        best = max(acc, key=lambda s: (len(s & set(cart)), acc[s]))
        missing = [i for i in best - set(cart) if i not in shown]
        if not missing:
            continue
        shown_cases += 1
        target = missing[0]
        finders = [(m, w, scans[(m, w)][1][target]) for m, w, bb in g if bb.get('passed') and target in scans[(m, w)][1]]
        print(f"\n-- {t} [{b.get('family')[:8]}] {n} {v}: {kind}; accepted listing {target} never shown; steps {b.get('step_count')}; own searches {len(searches)}")
        for s in searches[:4] + ([('...', '', '')] if len(searches) > 8 else []) + searches[-4:] if len(searches) > 8 else searches:
            print(f'      own  step {s[0]}: {s[1]} {json.dumps(s[2])[:150]}')
        tools = collections.Counter((f[2][1], json.dumps(f[2][2])[:150]) for f in finders)
        for (tool, args), k in tools.most_common(4):
            print(f'      {k:2d} passing run(s) first saw it through: {tool} {args}')
        for f in finders:
            a = f[2][2] or {}
            keys = tuple(sorted(a))
            shape_count[(f[2][1], keys)] += 1
print(f'\ncases: {shown_cases}')
print('how passing runs first saw the missing accepted listing, by tool and argument keys:')
for (tool, keys), k in shape_count.most_common(12):
    print(f'   {k:4d}  {tool} {keys}')
