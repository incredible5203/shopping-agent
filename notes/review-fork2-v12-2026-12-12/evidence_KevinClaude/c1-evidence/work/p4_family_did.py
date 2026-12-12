"""Source-rule family (stacked-first agents) minus train, per task, in several-item and one-item tasks; the difference
of the two (DiD) removes train's shape-independent deficit. Task-level Welch CI."""
import collections, math, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import statlib as st
from p2_adaptive import first_width

for race in (50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    fs = collections.defaultdict(lambda: [0, 0])
    for r in d['runs']:
        if d['shape'][r['task']] > 1 and first_width(r):
            fs[r['agent']][0] += 1; fs[r['agent']][1] += first_width(r) == 1
    fam = {a for a, (n, k) in fs.items() if k / n <= 0.05}
    by = collections.defaultdict(list)
    for r in d['runs']:
        by[r['task']].append(r)
    for target in ('train', 'Star'):
        for heard in (False, True):
            out = {'several': [], 'one': []}
            for t, g in by.items():
                H = d['held'][t]
                if heard and not H:
                    continue
                A = [r for r in g if r['agent'] in fam]; B = [r for r in g if r['agent'] == target]
                if not A or not B:
                    continue
                f = (lambda rs: st.mean(len(r['heard'] & H) / len(H) for r in rs)) if heard else (lambda rs: st.mean(float(r['passed']) for r in rs))
                out['several' if d['shape'][t] > 1 else 'one'].append(f(A) - f(B))
            s, o = out['several'], out['one']
            vs, vo = st.sd(s) ** 2 / len(s), st.sd(o) ** 2 / len(o)
            se = math.sqrt(vs + vo); df = (vs + vo) ** 2 / (vs ** 2 / (len(s) - 1) + vo ** 2 / (len(o) - 1))
            dd = st.mean(s) - st.mean(o); q = st.t_quant(0.975, df)
            print(f'race {race} family-{target} {"held-back heard" if heard else "passed":15s}: several {st.mean(s):+.3f} ({len(s)}), one-item {st.mean(o):+.3f} ({len(o)}); '
                  f'DiD {dd:+.3f} [{dd-q*se:+.3f},{dd+q*se:+.3f}] p={st.t_sf2(abs(dd/se), df):.3f}')
