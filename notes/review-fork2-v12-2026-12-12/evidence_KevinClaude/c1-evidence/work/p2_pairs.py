"""Part 2, agent confounding: (a) first-stacked (adaptive) runs of the source family against each single-first agent
separately, within task; (b) mixed agents' own runs, first-single against first-stacked, residualised on the task's
field mean (task difficulty)."""
import collections, math, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import statlib as st
from p2_adaptive import first_width, compare

for race, singles, mixed in ((49, ['GLORY', 'MAGIC'], ['MAGIC', 'GLORY']), (50, ['train', 'Star'], ['Turnstone42']),
                             (51, ['train', 'Star', 'Meridian'], ['Turnstone42', 'brindle_v9'])):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    fs = collections.defaultdict(lambda: [0, 0])
    for r in d['runs']:
        if d['shape'][r['task']] > 1 and first_width(r):
            fs[r['agent']][0] += 1; fs[r['agent']][1] += first_width(r) == 1
    adaptive = {a for a, (n, k) in fs.items() if k / n <= 0.05}
    print(f'== race {race}')
    for s in singles:
        compare(race, d, lambda r: r['agent'] in adaptive, lambda r, s=s: r['agent'] == s, f'adaptive family vs {s} only')
    if race == 51:
        compare(race, d, lambda r: r['agent'] in adaptive, lambda r: r['agent'] in ('train', 'Star'), 'adaptive family vs train+Star (Meridian out)')
    # (b) within mixed agents
    by = collections.defaultdict(list)
    for r in d['runs']:
        by[r['task']].append(r)
    for a in mixed:
        res = {'single': [], 'stacked': []}
        for t, g in by.items():
            if d['shape'][t] <= 1 or not d['held'][t]:
                continue
            H = d['held'][t]
            mh = st.mean(len(r['heard'] & H) / len(H) for r in g)
            mp = st.mean(float(r['passed']) for r in g)
            for r in g:
                if r['agent'] != a or not first_width(r):
                    continue
                res['single' if first_width(r) == 1 else 'stacked'].append((len(r['heard'] & H) / len(H) - mh, r['passed'] - mp))
        S, K = res['single'], res['stacked']
        if len(S) < 5 or len(K) < 5:
            print(f'   {a}: too few runs ({len(S)} single-first, {len(K)} stacked-first)'); continue
        def welch(x, y):
            mx, my = st.mean(x), st.mean(y); vx, vy = st.sd(x) ** 2 / len(x), st.sd(y) ** 2 / len(y)
            se = math.sqrt(vx + vy); df = (vx + vy) ** 2 / (vx ** 2 / (len(x) - 1) + vy ** 2 / (len(y) - 1))
            q = st.t_quant(0.975, df)
            return mx - my, mx - my - q * se, mx - my + q * se, st.t_sf2(abs((mx - my) / se), df)
        h = welch([k[0] for k in K], [s[0] for s in S]); p = welch([k[1] for k in K], [s[1] for s in S])
        print(f'   within {a}: stacked-first ({len(K)}) minus single-first ({len(S)}) runs, residual on task mean: '
              f'held-back heard {h[0]:+.3f} [{h[1]:+.3f},{h[2]:+.3f}] p={h[3]:.3f}; passed {p[0]:+.3f} [{p[1]:+.3f},{p[2]:+.3f}] p={p[3]:.3f}')
