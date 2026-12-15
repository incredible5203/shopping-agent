"""Every goal v18's smoke passed and v19's did not, traced (v19 build brief, section 5.2).

For each lost goal it prints: whether v19's trace holds a `starved` entry or an unread heavy `check.judges` row (the
only two places where v19 can act differently from v18), and where the two episodes' traces first part, with the
events around it. Offline; reads the run folders under forks/fork_2/eval.

Usage (from forks/fork_2):  python3 -I -B analysis/v19-build/smoke_parting.py
"""
import glob
import json
import sys

sys.dont_write_bytecode = True
LOST = [('eval/run78-f2v18-subject-replica', 'eval/run80-f2v19-subject-replica', 't-3254025544'),
        ('eval/run78-f2v18-subject-replica', 'eval/run80-f2v19-subject-replica', 't-e622afe641'),
        ('eval/run79-f2v18-basket4-subject', 'eval/run81-f2v19-basket4-subject', 't-dea5de2a48')]


def load(run, task):
    path = [p for p in glob.glob(f'{run}/events/*.json') if task in p][0]
    ev = json.load(open(path))
    return [e for e in (ev if isinstance(ev, list) else ev.get('events', [])) if isinstance(e, dict)]


def same(p, q):
    drop = ('at',)
    return {k: v for k, v in p.items() if k not in drop} == {k: v for k, v in q.items() if k not in drop}


for old, new, task in LOST:
    x, y = load(old, task), load(new, task)
    rows = next((e.get('model', []) for e in reversed(y) if e.get('kind') == 'calls'), [])
    starved = sum(1 for e in y if e.get('kind') == 'starved')
    unread = sum(1 for r in rows if r.get('call') == 'check.judges' and 'sonnet' in str(r.get('model')) and r.get('unread'))
    x, y = [e for e in x if e.get('kind') != 'calls'], [e for e in y if e.get('kind') != 'calls']
    i = next((i for i, (p, q) in enumerate(zip(x, y)) if not same(p, q)), min(len(x), len(y)))
    print(f'===== {task}: v18 {old.split("/")[-1]}, v19 {new.split("/")[-1]}')
    print(f'  v19: starved entries {starved}; unread heavy check.judges rows {unread}')
    print(f'  first parting at event {i} (v18: {x[i].get("kind") if i < len(x) else "-"}, v19: {y[i].get("kind") if i < len(y) else "-"})')
    for j in range(max(0, i - 1), min(i + 3, max(len(x), len(y)))):
        print('    v18', j, str({k: v for k, v in x[j].items() if k != 'at'})[:300] if j < len(x) else '-')
        print('    v19', j, str({k: v for k, v in y[j].items() if k != 'at'})[:300] if j < len(y) else '-')
