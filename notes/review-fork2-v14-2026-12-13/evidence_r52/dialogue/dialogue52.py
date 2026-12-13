"""Race 52: train vs sasu_v8 (and Curlew2) dialogue measures, task-paired. Usage: python3 -I -B dialogue52.py PKL [AGENT ...]"""
import sys, collections, pickle, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core

def sign_p(a, b):
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)

def run_stats(r):
    known = r['known']
    out = {}
    qs = [m for m in r['msgs'] if m['props']]
    out['nq'] = len(qs)
    out['nmsg'] = len(r['msgs'])
    out['kfirst'] = sum(1 for m in qs if core.first_known_pos(m, known) == 0)
    out['klisted'] = sum(1 for m in qs if isinstance(core.first_known_pos(m, known), int))
    out['heard_known'] = len(r['heard'] & r['held'])
    out['held'] = len(r['held'])
    out['never_asked'] = len(r['held'] - r['asked'])
    out['asked_not_heard'] = len((r['held'] & r['asked']) - r['heard'])
    out['req'] = sum(1 for m in r['msgs'] if m['cls'] == 'requirement')
    out['props_per_q'] = sum(len(m['props']) for m in qs) / len(qs) if qs else 0
    return out

def main():
    runs = pickle.load(open(sys.argv[1], 'rb'))
    agents = sys.argv[2:] or ['train', 'sasu_v8', 'Curlew2']
    ctx = core.annotate(runs)
    worlds = sorted({r['world'] for r in runs})
    for r in runs:
        r['st'] = run_stats(r)
    print('reply classes (share of messages) by agent and world')
    for w in worlds + ['ALL']:
        for a in agents:
            g = [m for r in runs if r['agent'] == a and (w == 'ALL' or r['world'] == w) for m in r['msgs']]
            c = collections.Counter(m['cls'] for m in g)
            print(f'  {w[:6]:6s} {a:8s} n={len(g):4d} ' + ' '.join(f'{k} {v / len(g):4.0%}' for k, v in sorted(c.items())))
    print()
    print('Per-run means (all runs of the agent; held = field held-back, known = leave-one-out)')
    hdr = ['nmsg', 'nq', 'props_per_q', 'kfirst', 'klisted', 'heard_known', 'held', 'never_asked', 'asked_not_heard', 'req']
    for w in worlds + ['ALL']:
        for sh in ('one', 'several', 'all'):
            for a in agents:
                g = [r for r in runs if r['agent'] == a and (w == 'ALL' or r['world'] == w) and (sh == 'all' or r['shape'] == sh)]
                if not g:
                    continue
                print(f'  {w[:6]:6s} {sh:7s} {a:8s} runs={len(g):3d} pass={sum(r["passed"] for r in g):3d} ' +
                      ' '.join(f'{k}={sum(r["st"][k] for r in g) / len(g):.2f}' for k in hdr))
    # share of questions with a known point listed first, by message index
    print()
    print('Position of first known point (LOO) by message index: share of property questions [pos0, pos1, pos2+, none]')
    for w in worlds + ['ALL']:
        for a in agents:
            line = []
            for k in range(4):
                c = collections.Counter()
                for r in runs:
                    if r['agent'] != a or (w != 'ALL' and r['world'] != w):
                        continue
                    if len(r['msgs']) > k and r['msgs'][k]['props']:
                        p = core.first_known_pos(r['msgs'][k], r['known'])
                        c['none' if p is None else min(p, 2)] += 1
                n = sum(c.values())
                if n:
                    line.append(f'm{k + 1} n={n:3d} [{c[0] / n:4.0%} {c[1] / n:4.0%} {c[2] / n:4.0%} {c["none"] / n:4.0%}]')
            print(f'  {w[:6]:6s} {a:8s} ' + '  '.join(line))
    # requirement rate given known point at position 0/1/2
    print()
    print('Requirement reply rate given first known point position (field reference, all agents) and per agent')
    for w in worlds + ['ALL']:
        for a in agents + ['FIELD']:
            c = collections.defaultdict(lambda: [0, 0])
            for r in runs:
                if (a != 'FIELD' and r['agent'] != a) or (w != 'ALL' and r['world'] != w):
                    continue
                for m in r['msgs']:
                    p = core.first_known_pos(m, r['known'])
                    if p == 'np':
                        continue
                    key = 'none' if p is None else min(p, 2)
                    c[key][1] += 1
                    c[key][0] += (m['cls'] == 'requirement' and bool(m['named'] & r['known']))
            print(f'  {w[:6]:6s} {a:8s} ' + '  '.join(f'pos{k}: {c[k][0]}/{c[k][1]}={c[k][0] / max(c[k][1], 1):4.0%}' for k in (0, 1, 2, 'none')))
    # task-paired comparisons
    print()
    print('Task-paired differences train - X (per-task mean of runs). Sign test on tasks with a difference.')
    for ref in [a for a in agents if a != 'train']:
        for vname, vfilter in (('shared validator', 'shared'), ('both validators', 'both')):
            for w in worlds + ['ALL']:
                for sh in ('one', 'several', 'all'):
                    for k in ('kfirst', 'heard_known', 'never_asked', 'nq'):
                        diffs = []
                        for t, g in ctx['by'].items():
                            if w != 'ALL' and g[0]['world'] != w:
                                continue
                            if sh != 'all' and g[0]['shape'] != sh:
                                continue
                            A = [r for r in g if r['agent'] == 'train']
                            B = [r for r in g if r['agent'] == ref]
                            if vfilter == 'shared':
                                vs = {r['validator'] for r in A} & {r['validator'] for r in B}
                                A = [r for r in A if r['validator'] in vs]
                                B = [r for r in B if r['validator'] in vs]
                            if not A or not B:
                                continue
                            diffs.append(sum(r['st'][k] for r in A) / len(A) - sum(r['st'][k] for r in B) / len(B))
                        if not diffs:
                            continue
                        pos = sum(d > 0 for d in diffs); neg = sum(d < 0 for d in diffs)
                        print(f'  vs {ref:8s} {vname:16s} {w[:6]:6s} {sh:7s} {k:12s} mean diff {sum(diffs) / len(diffs):+.3f} '
                              f'sum {sum(diffs):+.1f} over {len(diffs)} tasks; train>ref {pos} <ref {neg} sign p={sign_p(pos, neg):.3f}')
    pickle.dump({'runs': [{k: r[k] for k in ('agent', 'task', 'world', 'validator', 'passed', 'shape', 'st')} for r in runs]},
                open(sys.argv[1].replace('.pkl', '_stats.pkl'), 'wb'))

if __name__ == '__main__':
    main()
