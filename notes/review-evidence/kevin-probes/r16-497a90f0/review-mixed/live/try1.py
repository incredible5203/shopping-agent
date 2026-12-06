import sys, json
from x1drive import run
from x0drive import calls
from tasks import encodings
task, enc, du = sys.argv[1], sys.argv[2], sys.argv[3] == '1'
extra = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
w, reqs, wf, log = run(task, encodings(task)[enc], declare_unit=du, **extra)
print(task, 'x1', enc, 'declared' if du else 'undeclared', extra, '->', w.outcome, 'steps', len(w.calls), 'infer', len(reqs), 'bytes', sum(r['bytes'] for r in reqs))
print(' calls:', calls(w))
for m, r in zip(w.messages, w.replies): print('  MSG:', m[:200]); print('  REPLY:', r)
if wf: print(' diag:', [d[:200] for d in wf.diagnostics[-6:]])
print(' reqs:', [(r['step'], r['bytes']) for r in reqs])
