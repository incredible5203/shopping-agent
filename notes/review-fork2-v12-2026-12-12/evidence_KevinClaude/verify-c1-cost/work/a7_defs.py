"""Definition sensitivity: width thresholds and the 'held' threshold."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost/work')
import common as C
from common import *

def run(D, cls, held_min, drop):
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= held_min} for t, g in D['by'].items()}
    dh, dp = [], []
    for t, g in D['by'].items():
        if D['shape'][t] <= 1 or not held[t]: continue
        S = [r for r in g if r['agent'] not in drop and cls(r) == 'single']
        K = [r for r in g if r['agent'] not in drop and cls(r) == 'stacked']
        if S and K:
            H = held[t]
            dh.append(st.mean(hshare(r, H) for r in S) - st.mean(hshare(r, H) for r in K))
            dp.append(st.mean(float(r['passed']) for r in S) - st.mean(float(r['passed']) for r in K))
    return dh, dp

def mk(lo_single, hi_stacked):
    def cls(r):
        w = [x for x in r['widths'] if x]
        if not w: return None
        s = sum(x == 1 for x in w) / len(w)
        return 'single' if s >= lo_single else ('stacked' if s <= hi_stacked else 'mixed')
    return cls

defs = [('2/3 vs 1/3 (analysis)', mk(2/3, 1/3)), ('>=0.5 vs <0.5', mk(0.5, 0.4999)), ('all single vs none single', mk(1.0, 0.0))]
for race, outl in ((50, 'cruz'), (51, 'Meridian')):
    D = load(race)
    for name, cls in defs:
        for hm in (2, 3):
            for drop in (set(), {outl}):
                dh, dp = run(D, cls, hm, drop)
                a = st.tci(dh); b = st.tci(dp)
                print(f'race {race} {name:26s} held>={hm} drop={sorted(drop)!s:12s} tasks={len(dh):2d} heard {a[0]*100:+6.1f} [{a[1]*100:+.1f},{a[2]*100:+.1f}] p={a[3]:.3f}  passed {b[0]*100:+5.1f} [{b[1]*100:+.1f},{b[2]*100:+.1f}] p={b[3]:.3f}')
