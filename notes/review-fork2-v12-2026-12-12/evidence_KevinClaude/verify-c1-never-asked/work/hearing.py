"""Distinct properties asked per run and held-back properties heard per run, train vs sasu_v8, paired by task,
by task shape; race 51 also Crucible-only. Own implementation."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work')
import mystats as M
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work'

def mean(x):
    x = list(x); return sum(x) / len(x)

for race in (50, 51, 49):
    d = pickle.load(open(f'{W}/r{race}.pkl', 'rb'))
    by_task = collections.defaultdict(list)
    for r in d['runs']:
        by_task[r['task']].append(r)
    agents = ('train', 'sasu_v8') if race != 49 else ('sasu_v8',)
    if race == 49:
        continue
    vsets = [('all', '')] + ([('Crucible', '5CAQ')] if race == 51 else [])
    for vname, vp in vsets:
        print(f'== race {race} [{vname}]')
        for shp in ('one', 'several'):
            tasks = sorted(t for t in by_task if d['shape'][t] == shp)
            dprops, dshare, dcount, dusual, dpass = [], [], [], [], []
            tot = collections.defaultdict(list)
            for t in tasks:
                A = [r for r in by_task[t] if r['agent'] == 'train' and r['validator'].startswith(vp)]
                B = [r for r in by_task[t] if r['agent'] == 'sasu_v8' and r['validator'].startswith(vp)]
                if not A or not B:
                    continue
                npa = [len(set().union(*r['asked_forms'])) if r['asked_forms'] else 0 for r in A]
                npb = [len(set().union(*r['asked_forms'])) if r['asked_forms'] else 0 for r in B]
                tot['propsA'] += npa; tot['propsB'] += npb
                dprops.append(mean(npa) - mean(npb))
                dpass.append(mean(r['passed'] for r in A) - mean(r['passed'] for r in B))
                H = d['held'][t]
                if H:
                    dshare.append(mean(len(r['heard'] & H) / len(H) for r in A) - mean(len(r['heard'] & H) / len(H) for r in B))
                    dcount.append(mean(len(r['heard'] & H) for r in A) - mean(len(r['heard'] & H) for r in B))
                    tot['heardA'] += [len(r['heard'] & H) for r in A]; tot['heardB'] += [len(r['heard'] & H) for r in B]
                passers = [x for x in by_task[t] if x['passed']]
                if passers:
                    U = {p for p in H if 2 * sum(p in x['heard'] for x in passers) > len(passers)}
                    if U:
                        dusual.append(mean(len(r['heard'] & U) / len(U) for r in A) - mean(len(r['heard'] & U) / len(U) for r in B))
            def fmt(xs, nd=2):
                m, lo, hi, p = M.paired_t(xs)
                pos, neg, sp = M.sign(xs)
                return f'{m:+.{nd}f} [{lo:+.{nd}f},{hi:+.{nd}f}] p={p:.2g} (n={len(xs)}; sign {pos}+/{neg}- p={sp:.2g})'
            print(f'  {shp:7s} distinct props/run: train {mean(tot["propsA"]):.2f} sasu {mean(tot["propsB"]):.2f}; paired {fmt(dprops)}')
            print(f'          held-back heard share: {fmt(dshare, 3)}')
            print(f'          held-back heard count/run: train {mean(tot["heardA"]):.3f} sasu {mean(tot["heardB"]):.3f}; paired {fmt(dcount, 3)}')
            print(f'          usual (passers majority) heard share: {fmt(dusual, 3)}')
            print(f'          passed: {fmt(dpass, 3)}')
