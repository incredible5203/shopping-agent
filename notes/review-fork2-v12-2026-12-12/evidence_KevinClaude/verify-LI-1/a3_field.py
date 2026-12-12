# Field baseline: sasu_v8's agreement with every other template-using agent, and each agent's own within agreement.
import pickle, collections, sys, itertools
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1')
from lanes import *
from a2_pairs import collect, summarize, task_rate, boot_diff
for name in ('r50', 'r51'):
    runs = pickle.load(open(f'{D}/{name}.pkl', 'rb'))
    sh = pickle.load(open(f'{D}/{name}_shape.pkl', 'rb'))
    agents = sorted({r['agent'] for r in runs} - {'sasu_v8', 'I am gonna wake up', 'Meridian', 'mamoru', 'cruz'})
    print('=' * 10, name)
    wsas = {w: collect(name, 'sasu_v8', 'sasu_v8', sh, w) for w in ('several', 'one')}
    rows = []
    for ag in agents:
        line = [ag]
        for w in ('several', 'one'):
            x = collect(name, 'sasu_v8', ag, sh, w)
            wi = collect(name, ag, ag, sh, w)
            n, s, nf, fi, fp, fl = summarize(x)
            n2, s2, nf2, fi2, fp2, fl2 = summarize(wi)
            o, lo, hi, nt, pos, neg = boot_diff(task_rate(wsas[w]), task_rate(x))
            line.append((w, s / max(1, n), n, s2 / max(1, n2), n2, fp / max(1, nf), fl / max(1, nf), o, lo, hi))
        rows.append(line)
    rows.sort(key=lambda l: -l[1][1])
    for w0 in ('several', 'one'):
        n, s, nf, fi, fp, fl = summarize(wsas[w0])
        print(f'  sasu within {w0}: per-item same first {s/max(1,n):.1%} ({n}); first msg same prop {fp/max(1,nf):.1%} same list {fl/max(1,nf):.1%}')
    print('  agent              | several: cross  (n)   own-within (n) | 1st-msg prop list | within-sasu minus cross [95% CI] || one: cross (n) own-within (n) | 1st-msg prop list | diff [CI]')
    for l in rows:
        a = l[0]; s_ = l[1]; o_ = l[2]
        print(f'  {a:18s} | {s_[1]:6.1%} ({s_[2]:3d}) {s_[3]:6.1%} ({s_[4]:3d}) | {s_[5]:5.1%} {s_[6]:5.1%} | {s_[7]:+.3f} [{s_[8]:+.3f},{s_[9]:+.3f}] || '
              f'{o_[1]:6.1%} ({o_[2]:3d}) {o_[3]:6.1%} ({o_[4]:3d}) | {o_[5]:5.1%} {o_[6]:5.1%} | {o_[7]:+.3f} [{o_[8]:+.3f},{o_[9]:+.3f}]')
