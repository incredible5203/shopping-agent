"""Per task with a checkout/decline note: the class, field pass rate, and train/sasu runs (validator, note classes, outcome)."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from situations import track  # noqa

race = sys.argv[1]
eps = [e for e in load() if e['race'] == race]
by_task = collections.defaultdict(list)
for e in eps:
    notes, limits, final, blind = track(e)
    e['_classes'] = sorted({c for _, c, _ in notes})
    by_task[e['task']].append(e)
for t, runs in sorted(by_task.items()):
    cls = collections.Counter(c for e in runs for c in e['_classes'])
    if not cls:
        continue
    field = [e for e in runs if who(e) == 'field']
    fp = sum(e['passed'] for e in field)
    fn = sum(1 for e in field if e['_classes'])
    fnp = sum(e['passed'] for e in field if e['_classes'])
    print(f"{t} classes {dict(cls)} | field passed {fp}/{len(field)}; field runs with a note {fn}, passed {fnp}")
    for e in runs:
        g = who(e)
        if g in ('train_v1', 'train_v2', 'sasu_v8'):
            print(f"    {g:9s} {e['validator'][:8]} note {','.join(e['_classes']) or '-':18s} {'PASS' if e['passed'] else 'fail'} {e['cat']} {e['term']} steps {e['nsteps']}")
