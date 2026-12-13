"""B* (fork-only-looking unused slot: run sent >= 1 message, left one unused, sent no post-cart non-interview message,
and both sasu_v8 runs of the task used every slot for interview questions) per agent, and G1-2 recomputed with
zero-message runs of both agents left out. Usage: python3 -I -B bstar_null.py PKL TAG"""
import sys, pickle, collections, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ann
runs, by, budget = ann.annotate(pickle.load(open(sys.argv[1], 'rb')))
TAG = sys.argv[2]
pq_s = sum(r['nq_f'] for r in runs if r['agent'] == 'sasu_v8')
full = {t: all(s['n'] == s['budget'] and all(ann.STRICT.match(m['text']) for m in s['m']) for s in g if s['agent'] == 'sasu_v8') for t, g in by.items()}
out = []
for a in sorted({r['agent'] for r in runs}):
    g = [r for r in runs if r['agent'] == a]
    pq = sum(r['nq_f'] for r in g)
    if a not in ('train', 'sasu_v8') and (abs(pq - pq_s) / pq_s > 0.03 or any(r['pre_np'] for r in g)):
        continue
    bstar = sum(1 for r in g if 0 < r['n'] < r['budget'] and not r['post_np'] and full[r['task']])
    zero = sum(1 for r in g if r['n'] == 0)
    nz_tasks = {r['task'] for r in g if r['n'] == 0} | {r['task'] for r in runs if r['agent'] == 'sasu_v8' and r['n'] == 0}
    pq_nz = sum(r['nq_f'] for r in g if r['task'] not in nz_tasks)
    ps_nz = sum(r['nq_f'] for r in runs if r['agent'] == 'sasu_v8' and r['task'] not in nz_tasks)
    out.append((a, bstar, zero, (pq_nz - ps_nz) / ps_nz))
    print(f"  {TAG} {a:22s} B* {bstar:2d}  zero-message runs {zero:2d}  G1-2 without tasks where either has a zero-message run {100 * (pq_nz - ps_nz) / ps_nz:+.1f}%")
xs = sorted(b for a, b, _, _ in out if a not in ('train', 'sasu_v8'))
print(f'  {TAG} field B*: min {xs[0]} median {xs[len(xs) // 2]} max {xs[-1]} (n={len(xs)})')
