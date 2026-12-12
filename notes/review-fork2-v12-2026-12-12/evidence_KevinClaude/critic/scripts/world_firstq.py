"""Critic check: pre-treatment (first property question) classification split by world type, plus train vs sasu_v8
per world type. Reuses the c1-evidence pickles (repo loader + reply reader, hand labels) and the verify-M1-2 world map.
Prints task-level t and bootstrap CIs, and a two-way (task x agent) bootstrap."""
import sys, collections, pickle, random, math
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/scripts')
import statlib as st
import labels as L
import lib

def first_width(r):
    for x in r['msgs']:
        if x['asked']:
            return len(x['asked'])
    return 0

def world_map(race):
    runs = lib.load(race)
    gen, fam, cnt, tasks = lib.pools(runs)
    pacing_fams = {fam[k] for k, v in gen.items() if v == 'pacing'}
    tf = {}
    for r in runs:
        tf[r['task']] = r['family']
    return {t: (f in pacing_fams) for t, f in tf.items()}

def boot2(task_rows, B=2000, seed=1):
    """two-way bootstrap: resample tasks, and agents (same agent draw applied to all tasks); statistic = mean over tasks
    of (mean A heard - mean B heard), skipping tasks where either side empties."""
    rng = random.Random(seed)
    tasks = list(task_rows)
    agents = sorted({r['agent'] for t in tasks for side in task_rows[t][:2] for r in side})
    out = []
    for _ in range(B):
        ts = [rng.choice(tasks) for _ in tasks]
        ag = collections.Counter(rng.choice(agents) for _ in agents)
        ds = []
        for t in ts:
            A, B_, H = task_rows[t]
            wa = [(r, ag[r['agent']]) for r in A if ag[r['agent']]]
            wb = [(r, ag[r['agent']]) for r in B_ if ag[r['agent']]]
            if not wa or not wb:
                continue
            fa = sum(w * len(r['heard'] & H) / len(H) for r, w in wa) / sum(w for _, w in wa)
            fb = sum(w * len(r['heard'] & H) / len(H) for r, w in wb) / sum(w for _, w in wb)
            ds.append(fa - fb)
        if ds:
            out.append(sum(ds) / len(ds))
    out.sort()
    return out[int(0.025 * len(out))], out[int(0.975 * len(out)) - 1]

def run(race):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    wm = world_map(race)
    by = collections.defaultdict(list)
    for r in d['runs']:
        by[r['task']].append(r)
    print(f'== race {race}')
    for wname, wsel in (('pacing world', True), ('non-pacing world', False), ('all', None)):
        dh, dp, rows = [], [], {}
        nA = nB = 0
        for t, g in by.items():
            if d['shape'][t] <= 1 or not d['held'][t]:
                continue
            if wsel is not None and wm.get(t) != wsel:
                continue
            H = d['held'][t]
            g2 = [r for r in g if r['agent'] != 'cruz']
            A = [r for r in g2 if first_width(r) >= 2]
            B = [r for r in g2 if first_width(r) == 1]
            if not A or not B:
                continue
            f = lambda rs: st.mean(len(r['heard'] & H) / len(H) for r in rs)
            fp = lambda rs: st.mean(float(r['passed']) for r in rs)
            dh.append(f(A) - f(B)); dp.append(fp(A) - fp(B)); rows[t] = (A, B, H)
            nA += len(A); nB += len(B)
        if len(dh) < 2:
            print(f'  {wname:17s} tasks {len(dh)}'); continue
        m, lo, hi, p = st.t_ci(dh); bl, bh = st.boot_ci(dh)
        mp, lp, hp, pp = st.t_ci(dp)
        b2l, b2h = boot2(rows)
        pos = sum(x > 0 for x in dh); neg = sum(x < 0 for x in dh)
        print(f'  {wname:17s} tasks {len(dh):2d} runs A(stacked-first) {nA:4d} B(single-first) {nB:4d} | heard A-B {m:+.3f} t95 [{lo:+.3f},{hi:+.3f}] p={p:.3f} '
              f'taskboot [{bl:+.3f},{bh:+.3f}] task+agent boot [{b2l:+.3f},{b2h:+.3f}] (tasks +{pos}/-{neg}) | passed A-B {mp:+.3f} [{lp:+.3f},{hp:+.3f}]')
    # train vs sasu_v8 per world type (paired by task, several-item tasks with held)
    if race in (50, 51):
        for wname, wsel in (('pacing world', True), ('non-pacing world', False)):
            diffs, sh, tr, ns, nt = [], [], [], 0, 0
            for t, g in by.items():
                if d['shape'][t] <= 1 or not d['held'][t] or wm.get(t) != wsel:
                    continue
                H = d['held'][t]
                S = [r for r in g if r['agent'] == 'sasu_v8']; T = [r for r in g if r['agent'] == 'train']
                if not S or not T:
                    continue
                fs = st.mean(len(r['heard'] & H) / len(H) for r in S); ft = st.mean(len(r['heard'] & H) / len(H) for r in T)
                diffs.append(ft - fs); sh.append(fs); tr.append(ft); ns += len(S); nt += len(T)
            if len(diffs) >= 2:
                m, lo, hi, p = st.t_ci(diffs); bl, bh = st.boot_ci(diffs)
                print(f'  train - sasu_v8, {wname:17s}: tasks {len(diffs)} runs {nt}/{ns}; heard train {st.mean(tr):.0%} sasu {st.mean(sh):.0%}; '
                      f'diff {m:+.3f} t95 [{lo:+.3f},{hi:+.3f}] p={p:.3f} taskboot [{bl:+.3f},{bh:+.3f}] (tasks +{sum(x>0 for x in diffs)}/-{sum(x<0 for x in diffs)})')

for race in (49, 50, 51):
    run(race)
