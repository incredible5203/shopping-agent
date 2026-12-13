"""Candidate noise-calibrated replacements for G1-1/G1-2, with their field null distribution.

LS (lost-slot sign count): runs of X that asked fewer property questions than every sasu_v8 run of the task, against
   sasu_v8 runs that asked fewer than every X run of the task; tasks with any such run, X-fewer vs reverse (sign test).
LS* (G1-specific): the same restricted to X runs that sent >= 1 message (step-starved zero-message runs out) and whose
   lost slot is not an order-stage process message the source also sends on the task (a post-cart non-interview
   message by either sasu run on the task).
NI (non-interview messages before the first cart write): count per agent (the G1-3 tripwire).
Per world budget, so a race with other budgets can be read the same way.
Usage: python3 -I -B lostslot_null.py PKL TAG"""
import sys, pickle, collections, os
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ann

runs, by, budget = ann.annotate(pickle.load(open(sys.argv[1], 'rb')))
TAG = sys.argv[2]
agents = sorted({r['agent'] for r in runs})
pq_s = sum(r['nq_f'] for r in runs if r['agent'] == 'sasu_v8')


def ls(X, Y='sasu_v8', star=False):
    xf = yf = 0
    tx = ty = 0
    perworld = collections.Counter()
    for t, g in by.items():
        a = [r for r in g if r['agent'] == X]; b = [r for r in g if r['agent'] == Y]
        if not a or not b:
            continue
        src_post = any(r['post_np'] for r in b)
        fa = [r for r in a if r['nq_f'] < min(x['nq_f'] for x in b) and (not star or (r['n'] > 0 and not (src_post and r['post_np'])))]
        fb = [r for r in b if r['nq_f'] < min(x['nq_f'] for x in a) and (not star or (r['n'] > 0 and not (any(x['post_np'] for x in a) and r['post_np'])))]
        xf += len(fa); yf += len(fb)
        tx += bool(fa) and not fb; ty += bool(fb) and not fa
        for r in fa:
            perworld[(r['world'][:6], budget[r['world']], 'X')] += 1
        for r in fb:
            perworld[(r['world'][:6], budget[r['world']], 'Y')] += 1
    return xf, yf, tx, ty, perworld


print(f'===== {TAG}  (LS: runs X fewer / sasu fewer; tasks X-only / sasu-only; sign p)')
null = []
for a in agents:
    if a == 'sasu_v8':
        continue
    pq = sum(r['nq_f'] for r in runs if r['agent'] == a)
    like = abs(pq - pq_s) / pq_s <= 0.03 and not any(r['pre_np'] for r in runs if r['agent'] == a)
    if not like and a != 'train':
        continue
    xf, yf, tx, ty, pw = ls(a)
    sxf, syf, stx, sty, spw = ls(a, star=True)
    ni = sum(len(r['pre_np']) for r in runs if r['agent'] == a)
    tag = 'TRAIN' if a == 'train' else 'field'
    print(f'  {tag} {a:22s} LS runs {xf:2d}/{yf:2d} tasks {tx:2d}/{ty:2d} p={ann.sign_p(tx, tx + ty):.3f} | LS* runs {sxf:2d}/{syf:2d} tasks {stx:2d}/{sty:2d} p={ann.sign_p(stx, stx + sty):.3f} | NI {ni} | by world {dict(sorted(pw.items()))}')
    if a != 'train':
        null.append((xf - yf, tx - ty, sxf - syf, stx - sty))
if null:
    for i, name in enumerate(('LS runs diff', 'LS tasks diff', 'LS* runs diff', 'LS* tasks diff')):
        xs = sorted(x[i] for x in null)
        print(f'  field null {name}: min {xs[0]} median {xs[len(xs) // 2]} max {xs[-1]} (n={len(xs)})')
