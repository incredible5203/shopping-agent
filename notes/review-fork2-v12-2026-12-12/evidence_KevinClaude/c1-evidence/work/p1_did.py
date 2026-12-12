"""train (P-D) minus sasu_v8 (adaptive) per task, several-item minus one-item tasks (difference in differences), and the
same for Star; held-back heard share and passes. One-item tasks are where P-D does not act."""
import collections, math, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import statlib as st

def per_task(d, A, B, vfilter='', heard=False):
    out = {'one': [], 'several': []}
    tasks = {r['task'] for r in d['runs']}
    for t in sorted(tasks):
        H = d['held'][t]
        if heard and not H:
            continue
        a = [r for r in d['runs'] if r['task'] == t and r['agent'] == A and r['validator'].startswith(vfilter)]
        b = [r for r in d['runs'] if r['task'] == t and r['agent'] == B and r['validator'].startswith(vfilter)]
        if not a or not b:
            continue
        f = (lambda rs: st.mean(len(r['heard'] & H) / len(H) for r in rs)) if heard else (lambda rs: st.mean(float(r['passed']) for r in rs))
        out['several' if d['shape'][t] > 1 else 'one'].append(f(a) - f(b))
    return out

def did(o):
    s, n = o['several'], o['one']
    ms, mo = st.mean(s), st.mean(n)
    se = math.sqrt(st.sd(s) ** 2 / len(s) + st.sd(n) ** 2 / len(n))
    dfw = (st.sd(s) ** 2 / len(s) + st.sd(n) ** 2 / len(n)) ** 2 / ((st.sd(s) ** 2 / len(s)) ** 2 / (len(s) - 1) + (st.sd(n) ** 2 / len(n)) ** 2 / (len(n) - 1))
    q = st.t_quant(0.975, dfw)
    t = (ms - mo) / se
    return ms, mo, ms - mo, ms - mo - q * se, ms - mo + q * se, st.t_sf2(abs(t), dfw), len(s), len(n)

for race, combos in ((50, [('train', 'sasu_v8', ''), ('Star', 'sasu_v8', '')]),
                     (51, [('train', 'sasu_v8', ''), ('train', 'sasu_v8', '5CAQ'), ('Star', 'sasu_v8', ''), ('Star', 'sasu_v8', '5CAQ')])):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    for A, B, v in combos:
        for heard in (False, True):
            ms, mo, dd, lo, hi, p, ns, no = did(per_task(d, A, B, v, heard))
            what = 'held-back heard' if heard else 'passed'
            print(f'race {race} {A}-{B}{" on Crucible" if v else ""} {what:15s}: several {ms:+.3f} ({ns} tasks), one-item {mo:+.3f} ({no} tasks); '
                  f'DiD {dd:+.3f} 95% [{lo:+.3f},{hi:+.3f}] p={p:.3f}')
