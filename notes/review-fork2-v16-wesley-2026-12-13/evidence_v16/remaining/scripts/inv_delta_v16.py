"""Delta of fork-only items v14 -> v15 (both against the source), with stage map from the v14 review."""
import json, sys, collections
O = sys.argv[1]
SM = json.load(open('/work/_tensor/oro/private/oro/notes/review-fork2-v14-2026-12-13/evidence_v14/root/out/stage_map.json'))
def items(v):
    inv = json.load(open(f'{O}/inventory_{v}.json'))
    d = {r['func']: r['status'] for r in inv['funcs'] if r['status'] != 'same'}
    d.update({'CONST ' + r['name']: r['status'] for r in inv['consts']})
    return d
a, b, v0, v8 = items('v15'), items('v16'), items('v0'), items('v8')
print('v15 items', len(a), 'v16 items', len(b))
for k in sorted(set(a) | set(b)):
    if a.get(k) != b.get(k):
        print(f'  {k:40} v15={a.get(k)} v16={b.get(k)} stage={SM.get(k, ["?"])[0]}')
print('\nv16 items not in stage map:', [k for k in b if k not in SM])
T = collections.OrderedDict()
for k, st in b.items():
    stage, grp = SM.get(k, ['unmapped', ''])
    c = T.setdefault(stage, collections.Counter())
    c[st] += 1
    c['in_v0'] += int(k in v0); c['in_v8'] += int(k in v8)
print(f"\n{'stage':24} {'chg':>4} {'add':>4} {'rem':>4} {'tot':>4} {'in v0':>6} {'in v8':>6}")
tot = collections.Counter()
for s, c in T.items():
    n = c['changed'] + c['added'] + c['removed']
    print(f"{s:24} {c['changed']:4} {c['added']:4} {c['removed']:4} {n:4} {c['in_v0']:6} {c['in_v8']:6}")
    tot.update(c); tot['n'] += n
print(f"{'TOTAL':24} {tot['changed']:4} {tot['added']:4} {tot['removed']:4} {tot['n']:4} {tot['in_v0']:6} {tot['in_v8']:6}")
G = collections.Counter(); GS = {}
for k in b:
    stage, grp = SM.get(k, ['unmapped', ''])
    G[(stage, grp)] += 1
print('\nby group:')
for (s, g), n in sorted(G.items()):
    print(f'  {s:24} | {g:75} | {n}')
