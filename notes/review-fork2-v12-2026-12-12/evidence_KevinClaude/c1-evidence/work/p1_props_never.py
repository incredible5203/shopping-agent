"""Part 1b/1c: distinct properties asked per run (train vs sasu_v8, paired by task) and the never-asked excess
(field_divergence.py's first-stage rule), with task-level paired statistics and exact tests."""
import collections, math, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import statlib as st

def stages(d, runs_of):
    """field_divergence.py's first stage for each failed run in runs_of (same rule, same 'held')."""
    by = collections.defaultdict(list)
    for r in d['runs']:
        by[r['task']].append(r)
    out = {}
    for r in runs_of:
        if r['passed']:
            out[id(r)] = ('passed', '')
            continue
        passers = [x for x in by[r['task']] if x['passed'] and x is not r]
        H = d['held'][r['task']]
        if not passers:
            out[id(r)] = ('no run passed', 'declined' if not r['placed'] else ('missed' if H - r['heard'] else 'heard all'))
            continue
        usual = {p for p in H if sum(p in x['heard'] for x in passers) * 2 > len(passers)}
        lacking = usual - r['heard']
        if lacking:
            forms = [x['asked'] for x in r['msgs']]
            def how(p):
                if any(f == {p} for f in forms): return 'alone'
                return 'in a stack' if any(p in f for f in forms) else 'never'
            worst = sorted({how(p) for p in lacking}, key=['never', 'in a stack', 'alone'].index)[0]
            out[id(r)] = ('dialogue', worst)
        else:
            out[id(r)] = ('later', '')
    return out

def props_asked(r):
    s = set()
    for x in r['msgs']:
        s |= set(x['asked'])
    return len(s)

for race in (50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    print(f'== race {race}')
    tr = [r for r in d['runs'] if r['agent'] == 'train']
    sa = [r for r in d['runs'] if r['agent'] == 'sasu_v8']
    # 1b distinct properties per run, by shape, paired by task
    for shape in ('one item', 'several items'):
        sel = lambda r: (d['shape'][r['task']] > 1) == (shape == 'several items')
        T = collections.defaultdict(list); S_ = collections.defaultdict(list)
        for r in tr:
            if sel(r): T[r['task']].append(props_asked(r))
        for r in sa:
            if sel(r): S_[r['task']].append(props_asked(r))
        tasks = sorted(set(T) & set(S_))
        diffs = [st.mean(T[t]) - st.mean(S_[t]) for t in tasks]
        m, lo, hi, p = st.t_ci(diffs)
        sg = st.sign_test(diffs)
        _, wp = st.wilcoxon_p(diffs)
        print(f'   distinct properties per run, {shape}: train {st.mean(x for t in tasks for x in T[t]):.2f}  sasu_v8 {st.mean(x for t in tasks for x in S_[t]):.2f}'
              f'  ({len(tasks)} tasks) paired diff {m:+.2f} t95 [{lo:+.2f},{hi:+.2f}] p={p:.2g}; sign {sg[0]}+/{sg[1]}- p={sg[2]:.2g}; wilcoxon p={wp:.2g}')
    # held-back heard share and pass, several-item vs one-item (difference in differences), paired by task
    for shape in ('one item', 'several items'):
        sel = lambda r: (d['shape'][r['task']] > 1) == (shape == 'several items')
        dh, dp = [], []
        for t in sorted({r['task'] for r in tr if sel(r)}):
            H = d['held'][t]
            a = [r for r in tr if r['task'] == t]; b = [r for r in sa if r['task'] == t]
            if H:
                dh.append(st.mean(len(r['heard'] & H) / len(H) for r in a) - st.mean(len(r['heard'] & H) / len(H) for r in b))
            dp.append(st.mean(r['passed'] for r in a) - st.mean(r['passed'] for r in b))
        m, lo, hi, p = st.t_ci(dh); sg = st.sign_test(dh)
        m2, lo2, hi2, p2 = st.t_ci(dp); sg2 = st.sign_test(dp)
        print(f'   train-sasu, {shape}: held-back heard {m:+.3f} t95 [{lo:+.3f},{hi:+.3f}] p={p:.3f} sign {sg[0]}+/{sg[1]}- p={sg[2]:.3f} ({len(dh)} tasks with held);'
              f' passed {m2:+.3f} t95 [{lo2:+.3f},{hi2:+.3f}] p={p2:.3f} sign {sg2[0]}+/{sg2[1]}- p={sg2[2]:.3f} ({len(dp)} tasks)')
    # 1c never-asked: per run first stage
    stg = stages(d, tr + sa)
    shared = [('', 'both validators')]
    if any(r['validator'].startswith('5CAQ') for r in sa) and any(r['validator'].startswith('5CAQ') for r in tr):
        shared.append(('5CAQ', 'Crucible (shared) only'))
    for vfilter, vname in shared:
        rows = collections.Counter()
        pertask = collections.defaultdict(lambda: [0, 0, 0, 0])   # train never, sasu never, train dialogue, sasu dialogue
        for who, rs in (('train', tr), ('sasu_v8', sa)):
            for r in rs:
                if not r['validator'].startswith(vfilter):
                    continue
                s = stg[id(r)]
                rows[(who, s)] += 1
                k = 0 if who == 'train' else 1
                if s == ('dialogue', 'never'):
                    pertask[r['task']][k] += 1
                if s[0] == 'dialogue':
                    pertask[r['task']][k + 2] += 1
        tn = sum(v for (w, s), v in rows.items() if w == 'train' and s == ('dialogue', 'never'))
        sn = sum(v for (w, s), v in rows.items() if w == 'sasu_v8' and s == ('dialogue', 'never'))
        td = sum(v for (w, s), v in rows.items() if w == 'train' and s[0] == 'dialogue')
        sd_ = sum(v for (w, s), v in rows.items() if w == 'sasu_v8' and s[0] == 'dialogue')
        dn = [c[0] - c[1] for c in pertask.values()]
        dd = [c[2] - c[3] for c in pertask.values()]
        sgn, sgd = st.sign_test(dn), st.sign_test(dd)
        # exact conditional test on run counts (two Poisson/binomial counts): P(X>=tn | tn+sn, p=0.5)
        def binom2(k, n):
            if n == 0: return 1.0
            lo_ = min(k, n - k)
            return min(1.0, 2 * sum(math.comb(n, i) for i in range(lo_ + 1)) / 2 ** n)
        print(f'   [{vname}] dialogue/never: train {tn}, sasu_v8 {sn} (excess {tn-sn:+d}); runs-level exact binomial p={binom2(tn, tn+sn):.3f};'
              f' tasks train>sasu {sgn[0]}, sasu>train {sgn[1]}, sign p={sgn[2]:.3f}; paired-run sign-flip p={st.signflip_p(dn):.3f}')
        print(f'   [{vname}] all dialogue-stage: train {td}, sasu_v8 {sd_} (excess {td-sd_:+d}); runs-level exact binomial p={binom2(td, td+sd_):.3f};'
              f' tasks train>sasu {sgd[0]}, sasu>train {sgd[1]}, sign p={sgd[2]:.3f}')
        detail = collections.Counter()
        for (w, s), v in rows.items():
            if s[0] == 'dialogue': detail[(w, s[1])] += v
        print('      dialogue split: ' + ', '.join(f'{w} {h} {v}' for (w, h), v in sorted(detail.items())))
        # by shape: never asked in several-item vs one-item
        shp = collections.Counter()
        for who, rs in (('train', tr), ('sasu_v8', sa)):
            for r in rs:
                if r['validator'].startswith(vfilter) and stg[id(r)] == ('dialogue', 'never'):
                    shp[(who, 'several' if d['shape'][r['task']] > 1 else 'one')] += 1
        print('      never-asked by task shape: ' + ', '.join(f'{w} {s} {v}' for (w, s), v in sorted(shp.items())))
