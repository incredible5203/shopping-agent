"""Task-paired outcomes train vs sasu_v8 by shape and world (race 52): shared validator 5FRa6j, and both-validator
task totals (per task: train passes minus sasu passes), with two-sided sign tests.
Usage: python3 -I -B paired_one.py runs52.pkl"""
import sys, os, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
D, runs, by, tasks = C.load(sys.argv[1])


def sign(a, b):
    n = a + b; k = min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


for shape_name, test in (('one', lambda s: s == 1), ('several', lambda s: s > 1)):
    for fam in ('w-8e8a', 'w-0a1d', 'w-b8a5', 'all'):
        ts = [t for t in tasks if test(tasks[t]['shape']) and (fam == 'all' or tasks[t]['family'].startswith(fam))]
        ot, os_ = [], []
        more, less = [], []
        for t in ts:
            tr = [r for r in by[t] if r['agent'] == 'train']; sv = [r for r in by[t] if r['agent'] == 'sasu_v8']
            a = [r['passed'] for r in tr if r['validator'].startswith('5FRa6j')]; b = [r['passed'] for r in sv if r['validator'].startswith('5FRa6j')]
            if a and b and a[0] != b[0]:
                (ot if a[0] else os_).append(t)
            d = sum(r['passed'] for r in tr) - sum(r['passed'] for r in sv)
            if d > 0: more.append(t)
            if d < 0: less.append(t)
        print(f"{shape_name:7s} {fam:6s} tasks {len(ts):2d} | 5FRa6j only-train {len(ot)} only-sasu {len(os_)} p={sign(len(ot), len(os_)):.3f} | both validators: tasks train ahead {len(more)}, behind {len(less)} p={sign(len(more), len(less)):.3f}")
