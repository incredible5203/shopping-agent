"""How each agent's next question follows the reply to the previous one (refined classes).
Usage: python3 -I -B transitions.py ANN_PKL [world-prefix]"""
import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
wp = sys.argv[2] if len(sys.argv) > 2 else ''
AG = ['train', 'sasu_v8', 'Curlew2']

def kind(prev, nxt):
    if not nxt['props']:
        return 'non-property message'
    same = prev['ikey'] == nxt['ikey']
    if not same:
        return 'other item'
    P, N = prev['props'], nxt['props']
    if N == P[:1]:
        return 'same item: first label alone'
    if N[0] in P[1:]:
        return 'same item: leads with an unanswered label of prev'
    if N[0] in P:
        return 'same item: leads with prev first label (+more)'
    if set(N) & set(P):
        return 'same item: fresh lead, repeats some'
    return 'same item: fresh labels'

for a in AG:
    tab = collections.defaultdict(collections.Counter)
    out = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    for r in runs:
        if r['agent'] != a or not r['world'].startswith(wp):
            continue
        for i in range(len(r['msgs']) - 1):
            prev, nxt = r['msgs'][i], r['msgs'][i + 1]
            if not prev['props']:
                continue
            c = prev['cls2'] + (' (w1)' if len(prev['props']) == 1 else ' (w2+)')
            k = kind(prev, nxt)
            tab[c][k] += 1
            out[c][k]['req'] += nxt['cls2'] == 'requirement' and bool(nxt['named2'] & r['known2'])
            out[c][k]['n'] += 1
    print('==', a, wp or 'ALL')
    for c in sorted(tab):
        n = sum(tab[c].values())
        print(f'  after {c:24s} n={n:3d}: ' + '; '.join(f'{k} {v} (known heard next {out[c][k]["req"]})' for k, v in tab[c].most_common()))
