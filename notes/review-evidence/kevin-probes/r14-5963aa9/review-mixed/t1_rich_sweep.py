"""X1 on the recorded-like 10-row TF6 catalogue (r13 tf6rich), honest trigger; full step sweep 1..30."""
import sys, os
from h1 import *
P = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/probes/'
sys.path.insert(0, P)
cwd = os.getcwd(); os.chdir(P)
src = open('t_tf6_rich_x1.py').read().split("print('##### X1 (agent_v1.py)')")[0]
exec(src); os.chdir(cwd)
V = sys.argv[1] if len(sys.argv) > 1 else 'new'
for mode in ('stockout', 'normal'):
    for only_bl in (False, True):
        def mk(n=None, mode=mode): return W1(mode, max_steps=n)
        def run_one(n=None):
            w = mk(n); m = M1(w, lambda q: x1_goals(q, True), only_bl=only_bl)
            w, wf = go(w, V, model=m); return w
        w = run_one()
        res = []
        for n in range(1, 31):
            ww = run_one(n); res.append((n, ('BUY ' + str(ww.orders[-1])) if ww.orders else 'UNFINISHED', len(ww.calls)))
        print('[%s] rich %-8s views=%-10s -> orders=%s steps=%d   sweep: %s' % (V, mode, 'BL22B-only' if only_bl else 'all', w.orders, len(w.calls), fmt_sweep(res)))
