"""fork_3 v6: v5's 69 checks (forks/fork_3/analysis/v5-build/checks_v5.py) as an adapter for the v6 candidate, with the
assertions on the outcome: the purchased map against the request (Kevin's v6-plan review, K6a; v5's "acknowledged one
of two" asserted only that two writes happened, and v5 bought one of two). v5's file is kept as recorded.

Run the five v4-review probes on the candidate first (out/probes4/*.jsonl, made by probes/*-v4review-on-v6.py: Kevin's
v4-review scripts, as copied for v5, with the file and hash of the candidate and the arm named v6). Then:
    python3 -I -B forks/fork_3/analysis/v6-build/checks/checks_v6.py
"""
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / 'forks/fork_3/analysis/v7-build/out/probes4'
results = []


def check(name, ok, detail=''):
    results.append(ok)
    print(('ok   ' if ok else 'BAD  ') + name + (f' | {detail}' if detail and not ok else ''))


def rows(name):
    return [json.loads(line) for line in open(OUT / f'{name}.jsonl') if line.strip()]


for r in rows('gate-native'):
    if r.get('arm') != 'v6':
        continue
    ordered = r['store'][-1] == 'order'
    check(f"A1' native: {r['steps']} actions, retry {r['retry']}, shopper says {r['shopper'][:3]}: "
          + ('orders' if r['shopper'].startswith('Yes') else 'no order'), ordered == r['shopper'].startswith('Yes'), str(r['store']))

for r in rows('gate'):
    v5 = r['v6']
    approval = r['case'].startswith('approval control')
    check(f"A1' {r['case']}: " + ('orders' if approval else 'no order'), ('order' in v5['actions']) == approval, str(v5['actions']))

SUCCESS = {'successful addition, plain', 'successful addition, note without ID', 'successful addition, unrelated ID in note',
           'successful addition, unrelated ID, 2 steps'}
for r in rows('cart'):
    v5, case = r['v6'], r['case']
    if case in SUCCESS:
        check(f"A2' {case}: one cup bought, no second write", v5['bought'] == {'B100': 1, 'C200': 1} and len(v5['writes']) == 1, str(v5))
    elif case == 'acknowledged one of two':
        check(f"A2' {case}: no purchase of one cup where two are asked (the store holds one)",
              v5['bought'] in (None, {'B100': 1, 'C200': 2}) and v5['bought'] != {'B100': 1, 'C200': 1}, str(v5))
    else:
        check(f"A2' {case}: no purchase of an incomplete or uncertain cart", v5['bought'] in (None,), str(v5))

for r in rows('swap'):
    v5, case = r['v6'], r['case']
    ordered = any((a == 'order' if isinstance(a, str) else a[0] == 'order') for a in v5['actions'])
    check(f"A2' swap {case}: " + ('orders' if case == 'accepted' else 'no order of an interrupted swap'), ordered == (case == 'accepted'), str(v5['actions']))

POLYESTER, COTTON, UNSTATED = 'p-40effdb9a04b', 'p-00e335b6b128', 'p-30cb3480e554'
for r in rows('exclusions'):
    if 'case' not in r:
        continue
    got = r['v6']['ordered']
    if r['case'] in ('single', 'alternative', 'unstated', 'excluding'):
        check(f"B' {r['case']} ({r['cart']}): {r['need']}: buys the verified polyester only",
              POLYESTER in got and COTTON not in got and UNSTATED not in got, str(got))
    else:
        check(f"B' {r['case']} ({r['cart']}): {r['need']}: no purchase of the excluded cable", r['v6']['calls'] == ['decline'], str(r['v6']))

sys.argv = ['x', str(ROOT / 'forks/fork_3/agent.py')]
h = runpy.run_path(str(ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py'), run_name='not_main')
m, _ = h['load']()
DIRECT = [
    ({'pack_type': 'multipack'}, 'pack type: not a multipack', False),
    ({'plug type': '2 pin'}, 'plug type: not plug type 2 pin', False),
    ({'closure': 'lace-up'}, 'closure: no laces', False),
    ({'closure': 'adjustable strap'}, 'closure: no straps', False),
    ({'heel': '3 cm'}, 'heel: no heel', None),
    ({'hood': 'hooded'}, 'hood: no hood', None),
    ({'material': '100% organic cotton'}, 'material: not cotton or wool', False),
    ({'material': 'Not specified'}, 'material: not cotton', None),
    ({'length': '250 cm'}, 'length: not to exceed 200 cm', None),
    ({'length': '250 cm'}, 'length: no more than 200 cm', None),
    ({'plug type': '2pin'}, 'plug type: not 2 pin', False),
    ({'plug type': '3 pin'}, 'plug type: not 2 pin', True),
    ({'color_family': 's39green, s39-green, m51-leopard, k32-red, s25-black'}, 'color: not black', False),
    ({'color': ['navy', 'black']}, 'color: not black', False),
    ({'color': 'navy'}, 'color: not black', True),
    ({'material': 'knits', 'material_filter': 'knits'}, 'material: not leather', True),
    ({'material': 'pu', 'material_filter': 'pu leather'}, 'material: not leather', False),
    ({'sleeve length': 'long'}, 'sleeve length: not short', True),
    ({'coating': 'teflon'}, 'coating: non-stick', None),
]
for block, need, want in DIRECT:
    got = m._shuns_ok(block, need)
    check(f"B' direct: {need} against {block}: {want}", got is want, f'got {got}')

print(f'passed {sum(results)} of {len(results)}')
