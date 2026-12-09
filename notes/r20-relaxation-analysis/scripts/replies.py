import sys, json, re
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
x0 = load_dir(X0DIR); fk = load_dir(FORKDIR)
NOPREF = re.compile(r"whichever|won't be fussed|open on that|no (real )?opinion|blank page|nothing in particular|any of them|haven't a favourite|anything works|any option suits|leave that open|choose for|surprise me|happy with whatev|go ahead and choose|I'm not casting", re.I)
out = collections.defaultdict(list)
for name, eps in (('X0', x0), ('fork', fk)):
    for e in eps:
        for st, c in calls(e):
            if c['tool_name'] == 'contact_customer':
                r = str((c['observation'] or {}).get('value'))
                kind = 'nopref' if NOPREF.search(r) else 'need'
                out[(name, e['task_id'])].append((kind, c['args'].get('note_text'), r))
for k in sorted(out):
    needs = [x for x in out[k] if x[0] == 'need']
    if needs:
        for x in needs: print(k, '|Q:', x[1][:200], '\n      |A:', x[2][:250])
cnt = collections.Counter()
for k, v in out.items():
    for x in v: cnt[(k[0], x[0])] += 1
print(cnt)
