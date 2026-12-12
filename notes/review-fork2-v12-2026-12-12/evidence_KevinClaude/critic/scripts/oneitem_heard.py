"""Critic check: train vs sasu_v8 held-back heard and passes in ONE-ITEM tasks (where C1 cannot act, C2 can),
race 50 (train = fork_2 v0, no A') and race 51 (train = v8, with A'); both validators and Crucible only.
Reuses c1-evidence pickles. Task-paired t CI and task bootstrap."""
import sys, collections, pickle
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import statlib as st
CRU = '5CAQAgXx'
for race in (50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in d['runs']:
        by[r['task']].append(r)
    for scope in ('both validators', 'Crucible only'):
        dh, dp, nt = [], [], 0
        for t, g in by.items():
            if d['shape'][t] != 1:
                continue
            S = [r for r in g if r['agent'] == 'sasu_v8']; T = [r for r in g if r['agent'] == 'train']
            if scope == 'Crucible only':
                S = [r for r in S if r['validator'].startswith(CRU)]; T = [r for r in T if r['validator'].startswith(CRU)]
            if not S or not T:
                continue
            dp.append(st.mean(float(r['passed']) for r in T) - st.mean(float(r['passed']) for r in S)); nt += 1
            H = d['held'][t]
            if H:
                dh.append(st.mean(len(r['heard'] & H) / len(H) for r in T) - st.mean(len(r['heard'] & H) / len(H) for r in S))
        out = [f'race {race} one-item {scope}: tasks {nt}']
        if len(dh) > 1:
            m, lo, hi, p = st.t_ci(dh); bl, bh = st.boot_ci(dh)
            out.append(f'heard train-sasu {m:+.3f} t95 [{lo:+.3f},{hi:+.3f}] p={p:.3f} boot [{bl:+.3f},{bh:+.3f}] (n={len(dh)}, +{sum(x>0 for x in dh)}/-{sum(x<0 for x in dh)})')
        m, lo, hi, p = st.t_ci(dp)
        out.append(f'passed train-sasu {m:+.3f} t95 [{lo:+.3f},{hi:+.3f}] p={p:.3f} (+{sum(x>0 for x in dp)}/-{sum(x<0 for x in dp)})')
        print(' | '.join(out))
