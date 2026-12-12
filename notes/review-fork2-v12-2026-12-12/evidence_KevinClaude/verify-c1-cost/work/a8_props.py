import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost/work')
from common import *
for race in (50, 51):
    D = load(race)
    for shape in ('one', 'several'):
        T, S = collections.defaultdict(list), collections.defaultdict(list)
        for r in D['runs']:
            if (D['shape'][r['task']] > 1) != (shape == 'several'): continue
            if r['agent'] == 'train': T[r['task']].append(len(r['asked']))
            if r['agent'] == 'sasu_v8': S[r['task']].append(len(r['asked']))
        ts = sorted(set(T) & set(S))
        d = [st.mean(T[t]) - st.mean(S[t]) for t in ts]
        m, lo, hi, p = st.tci(d)
        print(f'race {race} {shape:7s}: train {st.mean(x for t in ts for x in T[t]):.2f} sasu_v8 {st.mean(x for t in ts for x in S[t]):.2f} ({len(ts)} tasks) diff {m:+.2f} [{lo:+.2f},{hi:+.2f}] p={p:.2g} sign {st.sign_test(d)}')
