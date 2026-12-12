"""Independent recount of first-stage 'dialogue' failures (never / in a stack / alone) for train and sasu_v8,
per race, per validator, per task shape; exact tests; per-task sign tests; pooled tests."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work')
import mystats as M
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work'

def first_stage(r, by_task, held):
    if r['passed']:
        return None
    passers = [x for x in by_task[r['task']] if x['passed'] and x is not r]
    if not passers:
        return ('nopass', '')
    H = held[r['task']]
    usual = {p for p in H if 2 * sum(p in x['heard'] for x in passers) > len(passers)}
    lacking = usual - r['heard']
    if lacking:
        def how(p):
            if any(f == {p} for f in r['asked_forms']):
                return 'alone'
            if any(p in f for f in r['asked_forms']):
                return 'stack'
            return 'never'
        hs = {how(p) for p in lacking}
        for k in ('never', 'stack', 'alone'):
            if k in hs:
                return ('dialogue', k)
    return ('later', '')

pooled = collections.defaultdict(lambda: [0, 0])
pooled_tasks = collections.defaultdict(lambda: [0, 0])
rows_out = {}
for race in (50, 51):
    d = pickle.load(open(f'{W}/r{race}.pkl', 'rb'))
    by_task = collections.defaultdict(list)
    for r in d['runs']:
        by_task[r['task']].append(r)
    vsets = [('all', '')]
    if race == 51:
        vsets.append(('Crucible', '5CAQ'))
    for vname, vp in vsets:
        st = {}
        for who in ('train', 'sasu_v8'):
            for r in d['runs']:
                if r['agent'] == who and r['validator'].startswith(vp):
                    st[id(r)] = (who, r, first_stage(r, by_task, d['held']))
        cnt = collections.Counter()
        per_task = collections.defaultdict(lambda: collections.Counter())
        shape_cnt = collections.Counter()
        for who, r, s in st.values():
            if s and s[0] == 'dialogue':
                cnt[(who, s[1])] += 1
                cnt[(who, 'all')] += 1
                per_task[r['task']][(who, s[1])] += 1
                per_task[r['task']][(who, 'all')] += 1
                if s[1] == 'never':
                    shape_cnt[(who, d['shape'][r['task']])] += 1
        print(f'== race {race} [{vname}]')
        print('   counts:', {f'{w}:{k}': v for (w, k), v in sorted(cnt.items())})
        for kind in ('never', 'all'):
            tn, sn = cnt[('train', kind)], cnt[('sasu_v8', kind)]
            diffs = [c[('train', kind)] - c[('sasu_v8', kind)] for c in per_task.values()]
            pos, neg, sp = M.sign(diffs)
            print(f'   {kind:5s}: train {tn} sasu {sn} excess {tn-sn:+d}; run-level exact two-sided p={M.binom_two_sided(tn, tn+sn):.3f}'
                  f' (one-sided {M.binom_one_sided_ge(tn, tn+sn):.3f}); tasks train>sasu {pos} sasu>train {neg} sign p={sp:.3f}'
                  f' (one-sided {M.binom_one_sided_ge(pos, pos+neg):.3f}); sign-flip on per-task diffs p={M.perm_flip(diffs):.3f}')
            # Fisher on runs: never-asked runs out of all runs of the agent on these validators
            nt = sum(1 for w, r, s in st.values() if w == 'train'); ns = sum(1 for w, r, s in st.values() if w == 'sasu_v8')
            print(f'          Fisher 2x2 vs all runs ({nt},{ns}): p={M.fisher_2x2(tn, nt-tn, sn, ns-sn):.3f}')
            if vname == 'all':
                pooled[kind][0] += tn; pooled[kind][1] += sn
                pooled_tasks[kind][0] += pos; pooled_tasks[kind][1] += neg
        print('   never-asked by shape:', dict(sorted(shape_cnt.items())))
        # never-asked by shape, tasks
        for shp in ('several', 'one'):
            diffs = [c[('train', 'never')] - c[('sasu_v8', 'never')] for t, c in per_task.items() if d['shape'][t] == shp]
            tn = sum(c[('train', 'never')] for t, c in per_task.items() if d['shape'][t] == shp)
            sn = sum(c[('sasu_v8', 'never')] for t, c in per_task.items() if d['shape'][t] == shp)
            pos, neg, sp = M.sign(diffs)
            print(f'      {shp:7s}: never train {tn} sasu {sn} run p={M.binom_two_sided(tn, tn+sn):.3f}; tasks {pos} vs {neg} p={sp:.3f}')
            if vname == 'all':
                pooled[f'never-{shp}'][0] += tn; pooled[f'never-{shp}'][1] += sn
                pooled_tasks[f'never-{shp}'][0] += pos; pooled_tasks[f'never-{shp}'][1] += neg
        rows_out[(race, vname)] = {(w, r['task'], r['validator'][:8], r['passed']): s for w, r, s in st.values()}
print('== pooled races 50+51 (all validators)')
for kind in pooled:
    a, b = pooled[kind]; pa, pb = pooled_tasks[kind]
    print(f'   {kind:13s}: runs {a} vs {b} p={M.binom_two_sided(a, a+b):.4f} (one-sided {M.binom_one_sided_ge(a, a+b):.4f});'
          f' tasks {pa} vs {pb} p={M.binom_two_sided(pa, pa+pb):.4f} (one-sided {M.binom_one_sided_ge(pa, pa+pb):.4f})')
pickle.dump(rows_out, open(f'{W}/stages.pkl', 'wb'))
