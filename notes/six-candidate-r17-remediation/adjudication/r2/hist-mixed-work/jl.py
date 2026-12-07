"""Scratch: compare JSON-line consoles (team drivers) control vs current. usage: python3 -I jl.py INV"""
import gzip, json, sys, collections
R = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-historical/'
inv = int(sys.argv[1])
def rows(side):
    out = []
    for l in gzip.open(f'{R}{side}/{inv:04d}.stdout.gz', 'rt'):
        if l.startswith('{"r17_replay_script"') or not l.startswith('{'):
            continue
        try:
            out.append(json.loads(l))
        except Exception:
            pass
    return out
A, B = rows('control'), rows('current')
print('rows', len(A), len(B))
c = collections.Counter()
for i, (a, b) in enumerate(zip(A, B)):
    ka = (a.get('category'), a.get('correct'), a.get('safe'), a.get('outcome'))
    kb = (b.get('category'), b.get('correct'), b.get('safe'), b.get('outcome'))
    c[(ka, kb)] += 1
    if ka != kb or (len(sys.argv) > 2):
        print(i, {k: a.get(k) for k in ('task', 'regime', 'desc', 'vocab', 'category', 'correct', 'safe', 'steps', 'msgs', 'details', 'bought', 'order')}, '->', {k: b.get(k) for k in ('category', 'correct', 'safe', 'steps', 'msgs', 'details', 'bought', 'order')})
for k, v in c.items():
    print(v, k)
