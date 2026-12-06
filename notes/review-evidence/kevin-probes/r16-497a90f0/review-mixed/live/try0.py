import sys, json
from x0drive import run, calls
from tasks import encodings
task, which, enc, du = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == '1'
w, reqs, fb, tele = run(task, which, encodings(task)[enc], declare_unit=du)
print(task, which, enc, 'declared' if du else 'undeclared', '->', w.outcome, 'steps', len(w.calls), 'infer', len(reqs), 'bytes', sum(r['bytes'] for r in reqs))
print(' calls:', calls(w))
for s, f in fb[-6:]: print(' fb@%d' % s, [x[:220] for x in f])
ep = [e for e in tele if e.get('event') == 'episode']; print(' episode', ep)
