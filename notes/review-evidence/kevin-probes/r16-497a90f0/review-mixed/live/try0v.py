import sys, json
from x0drive import run, calls
from tasks import encodings
task, which, enc, du = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == '1'
extra = json.loads(sys.argv[5]) if len(sys.argv) > 5 else {}
w, reqs, fb, tele = run(task, which, encodings(task)[enc], declare_unit=du, **extra)
print(task, which, enc, 'declared' if du else 'undeclared', extra, '->', w.outcome, 'steps', len(w.calls), 'infer', len(reqs), 'bytes', sum(r['bytes'] for r in reqs))
for m, r in zip(w.messages, w.replies): print('  MSG:', m); print('  REPLY:', r)
seen=set()
for s, f in fb:
    for x in f:
        if x not in seen: seen.add(x); print(' fb@%d' % s, x[:400])
print(' reqs:', [(r['kind'][0], r['step'], r['bytes']) for r in reqs])
for e in tele:
    if e.get('event') in ('plan_repair','episode','actor_recovery','queue_invalidated'): print(' tele', {k: v for k, v in e.items() if k not in ('family',)})
