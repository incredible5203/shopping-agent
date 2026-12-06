"""X0 on the recorded-like 10-row TF6 catalogue (r13 tf6rich), honest trigger: stockout and normal,
planner opens all rows or BL22B rows only; full step sweep 1..30."""
import sys, io, contextlib
from h0 import *
P = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/probes/'
sys.path.insert(0, P)
import os
cwd = os.getcwd(); os.chdir(P)
src = open('t_tf6_rich_x0.py').read().split("for trig in (True, False):")[0].replace("print('##### X0 (agent.py)')", "")
exec(src); os.chdir(cwd)
class LW0(W0, LimWorld): pass
V = sys.argv[1] if len(sys.argv) > 1 else 'new'
for mode in ('stockout', 'normal'):
    for vname, vf in (('all rows', None), ('BL22B rows only', lambda p: 'BL22B' in p['title'])):
        def mk(mode=mode): return LW0(mode)
        w, t, _ = quiet_run(mk(), V, ask_all=False, select=select_rich, patch_hook=rich_rules, view_filter=vf)
        print('[%s] rich %-8s views=%-15s -> %s steps=%d events=%s' % (V, mode, vname, w.outcome, len(w.calls), [e[:2] for e in event_steps(w)]))
        print('      sweep:', fmt_sweep(sweep(mk, V, ask_all=False, select=select_rich, patch_hook=rich_rules, view_filter=vf)))
