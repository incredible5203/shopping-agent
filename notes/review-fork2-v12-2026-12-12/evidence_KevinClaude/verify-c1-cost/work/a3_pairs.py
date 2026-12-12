"""train - sasu_v8 per task (one-item / several-item), heard share and pass; Welch DiD; Crucible-only (5CAQ) for race 51.
Also Star - sasu_v8. Task-bootstrap MH-RD for the within-task comparison."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost/work')
from common import *

def per_task(D, A, B, v='', heard=False):
    out = {'one': [], 'several': []}
    for t, g in D['by'].items():
        H = D['held'][t]
        if heard and not H:
            continue
        a = [r for r in g if r['agent'] == A and r['val'].startswith(v)]
        b = [r for r in g if r['agent'] == B and r['val'].startswith(v)]
        if not a or not b:
            continue
        f = (lambda rs: st.mean(hshare(r, H) for r in rs)) if heard else (lambda rs: st.mean(float(r['passed']) for r in rs))
        out['several' if D['shape'][t] > 1 else 'one'].append(f(a) - f(b))
    return out

def welch(s, n):
    ms, mo = st.mean(s), st.mean(n)
    vs = sum((x - ms) ** 2 for x in s) / (len(s) - 1) / len(s)
    vo = sum((x - mo) ** 2 for x in n) / (len(n) - 1) / len(n)
    se = math.sqrt(vs + vo)
    df = (vs + vo) ** 2 / (vs ** 2 / (len(s) - 1) + vo ** 2 / (len(n) - 1))
    q = st.t_quant(df)
    d = ms - mo
    return d, d - q * se, d + q * se, st.t_two_sided_p(d / se, df)

for race, combos in ((50, [('train', 'sasu_v8', ''), ('Star', 'sasu_v8', '')]),
                     (51, [('train', 'sasu_v8', ''), ('train', 'sasu_v8', '5CAQ'), ('Star', 'sasu_v8', ''), ('Meridian', 'sasu_v8', '')])):
    D = load(race)
    for A, B, v in combos:
        for heard in (True, False):
            o = per_task(D, A, B, v, heard)
            ms = st.tci(o['several']); mo = st.tci(o['one'])
            sg = st.sign_test(o['several'])
            dd = welch(o['several'], o['one'])
            what = 'heard ' if heard else 'passed'
            print(f'race {race} {A}-{B}{" Crucible" if v else ""} {what}: several {ms[0]*100:+.1f} [{ms[1]*100:+.1f},{ms[2]*100:+.1f}] p={ms[3]:.3f} sign {sg[0]}+/{sg[1]}- ({len(o["several"])} tasks); '
                  f'one-item {mo[0]*100:+.1f} [{mo[1]*100:+.1f},{mo[2]*100:+.1f}] p={mo[3]:.3f} ({len(o["one"])}); DiD {dd[0]*100:+.1f} [{dd[1]*100:+.1f},{dd[2]*100:+.1f}] p={dd[3]:.3f}')
    print()

# task-bootstrap MH-RD for within-task (resample tasks)
for race, drop in ((50, ()), (50, ('cruz',)), (51, ()), (51, ('Meridian',))):
    D = load(race)
    rows = within(D, drop=set(drop))
    tabs = [(sum(r['passed'] for r in S), len(S), sum(r['passed'] for r in K), len(K)) for t, S, K in rows]
    rd, var = st.mh_rd(tabs)
    rng = random.Random(11); bs = []
    for _ in range(20000):
        smp = [tabs[rng.randrange(len(tabs))] for _ in tabs]
        bs.append(st.mh_rd(smp)[0])
    bs.sort()
    print(f'race {race} drop={list(drop)}: MH-RD {rd*100:+.1f} task-boot95 [{bs[500]*100:+.1f},{bs[19499]*100:+.1f}]  (share of boot >= 0: {sum(1 for x in bs if x >= 0)/len(bs):.3f})')
