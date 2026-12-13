"""Refined-class dialogue measures, train vs sasu_v8 vs Curlew2. Usage: python3 -I -B dialogue2.py PKL [world-prefix]"""
import sys, collections, pickle, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core

AG = ['train', 'sasu_v8', 'Curlew2']

def sign_p(a, b):
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)

def kpos(m, r, item_level):
    if not m['props']:
        return 'np'
    for i, p in enumerate(m['props']):
        if (item_level and (m['ikey'], p) in r['known2i']) or (not item_level and p in r['known2']):
            return i
    return None

def main():
    runs = pickle.load(open(sys.argv[1], 'rb'))
    ctx = core.annotate(runs)
    core.annotate_refined(runs, ctx)
    worlds = sorted({r['world'] for r in runs}) + ['ALL']
    W = lambda r, w: w == 'ALL' or r['world'] == w
    print('A. refined reply classes, share of messages')
    for w in worlds:
        for a in AG:
            g = [m for r in runs if r['agent'] == a and W(r, w) for m in r['msgs']]
            c = collections.Counter(m['cls2'] for m in g)
            print(f'  {w[:6]:6s} {a:8s} n={len(g):4d} ' + ' '.join(f'{k} {v / len(g):4.0%}' for k, v in sorted(c.items())))
    for il in (False, True):
        lvl = 'item-level' if il else 'property-level'
        print(f'\nB. [{lvl}] by message index: known (LOO) listed at pos0 / pos1+ / none, and requirement replies naming a known point')
        for w in worlds:
            for a in AG + ['FIELD']:
                line = []
                for k in range(3):
                    c = collections.Counter(); req = collections.Counter()
                    for r in runs:
                        if (a != 'FIELD' and r['agent'] != a) or not W(r, w) or len(r['msgs']) <= k:
                            continue
                        m = r['msgs'][k]
                        p = kpos(m, r, il)
                        if p == 'np':
                            continue
                        key = 'none' if p is None else ('0' if p == 0 else '1+')
                        c[key] += 1
                        got = m['cls2'] == 'requirement' and ((il and any((m['ikey'], q) in r['known2i'] for q in m['named2'])) or (not il and m['named2'] & r['known2']))
                        req[key] += bool(got)
                    n = sum(c.values())
                    if n:
                        line.append(f"m{k + 1} n={n:4d} pos0 {c['0'] / n:4.0%} (req {req['0']}/{c['0']}) pos1+ {c['1+'] / n:4.0%} (req {req['1+']}/{c['1+']}) none {c['none'] / n:4.0%}")
                print(f'  {w[:6]:6s} {a:8s} ' + ' | '.join(line))
    # per-run measures
    def stats(r):
        qs = [m for m in r['msgs'] if m['props']]
        return {'kfirst': sum(1 for m in qs if kpos(m, r, False) == 0),
                'heard': len(r['heard2'] & r['held2']),
                'heard_i': len(r['heard2i'] & r['held2i']),
                'never': len(r['held2'] - r['asked']),
                'asked_unheard': len((r['held2'] & r['asked']) - r['heard2']),
                'nq': len(qs), 'width': sum(len(m['props']) for m in qs),
                'pacing': sum(m['cls2'] == 'pacing' for m in r['msgs']),
                'nopref': sum(m['cls2'] == 'no preference' for m in r['msgs']),
                'confused': sum(m['cls2'] == 'confused' for m in r['msgs']),
                'req': sum(m['cls2'] == 'requirement' for m in r['msgs'])}
    for r in runs:
        r['s2'] = stats(r)
    keys = ['kfirst', 'heard', 'heard_i', 'never', 'asked_unheard', 'nq', 'width', 'pacing', 'nopref', 'confused', 'req']
    print('\nC. per-run means (refined held-back, property level unless _i)')
    for w in worlds:
        for sh in ('one', 'several', 'all'):
            for a in AG:
                g = [r for r in runs if r['agent'] == a and W(r, w) and (sh == 'all' or r['shape'] == sh)]
                if g:
                    print(f'  {w[:6]:6s} {sh:7s} {a:8s} runs={len(g):3d} pass={sum(r["passed"] for r in g):3d} held={sum(len(r["held2"]) for r in g) / len(g):.2f} ' +
                          ' '.join(f'{k}={sum(r["s2"][k] for r in g) / len(g):.2f}' for k in keys))
    print('\nD. task-paired train - ref: per-task mean difference, sum, and sign test')
    for ref in ('sasu_v8', 'Curlew2'):
        for vmode in ('shared', 'both'):
            for w in worlds:
                for sh in ('one', 'several', 'all'):
                    out = []
                    for k in ('kfirst', 'heard', 'heard_i', 'never', 'asked_unheard', 'pacing', 'nopref', 'req'):
                        diffs = []
                        for t, g in ctx['by'].items():
                            if not W(g[0], w) or (sh != 'all' and g[0]['shape'] != sh):
                                continue
                            A = [r for r in g if r['agent'] == 'train']; B = [r for r in g if r['agent'] == ref]
                            if vmode == 'shared':
                                vs = {r['validator'] for r in A} & {r['validator'] for r in B}
                                A = [r for r in A if r['validator'] in vs]; B = [r for r in B if r['validator'] in vs]
                            if A and B:
                                diffs.append(sum(r['s2'][k] for r in A) / len(A) - sum(r['s2'][k] for r in B) / len(B))
                        pos = sum(d > 0 for d in diffs); neg = sum(d < 0 for d in diffs)
                        out.append(f'{k} {sum(diffs):+.1f} ({pos}/{neg} p={sign_p(pos, neg):.2f})')
                    print(f'  vs {ref:8s} {vmode:6s} {w[:6]:6s} {sh:7s} tasks={len(diffs):2d} ' + '  '.join(out))
    pickle.dump(runs, open(sys.argv[1].replace('.pkl', '_ann.pkl'), 'wb'))

if __name__ == '__main__':
    main()
