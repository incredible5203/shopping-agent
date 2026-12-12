"""How often v10's purchase check would call a task's own listing a stray line.

v10's `basket_faults` treats a cart line whose store category `owner_of` cannot tie to a requested item (owner 0) as
a stray, and `mend_quantities` sets it to 0. `owner_of` ties a category label to an item by shared word roots with
the item's name or shelf as the request reading gives them.

For the 13 requests whose readings were recorded (probe03 and probe04, the same material `lead_allocation` uses: 6
practice-world requests, 7 qualifying), this rebuilds the agent with the recorded reading, takes the category label
of every listing of the task's own aisle(s), and asks `owner_of` for each. A label with owner 0 means any listing
under it would be removed as a stray. v8 is not affected: it has no stray check.

Usage: python3 -I stray_exposure.py AGENT_PATH PRACTICE_PACK RESULTS_JSONL [RESULTS_JSONL ...]
"""
import json
import runpy
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RS = runpy.run_path(str(ROOT / 'forks/fork_2/checks/race_shopper.py'), run_name='lib')
LIB, KP = RS['LIB'], RS['KP']
m, _ = LIB['load'](sys.argv[1])
material = KP.Material(sys.argv[2])
recorded = {}
for path in sys.argv[3:]:
    for line in open(path):
        r = json.loads(line)
        recorded.setdefault(r['task'], []).append((Path(path).parent.name, r['recorded']))
total = Counter()
for task_id in KP.PRACTICE_POINT_TASKS + KP.QUALIFYING_POINT_TASKS:
    task = material.task(task_id, 8)
    for probe, rec in recorded.get(task_id, []):
        ep = m.Loom({'environment': {'policy_view': {'query': task['request'], 'tools': material.tools(), 'max_steps': 38}, 'binding': {}}})
        ep.ask = lambda kind, prompt, *a, rec=rec, **k: json.loads(json.dumps(rec.get(kind))) if kind in ('brief', 'brief.late', 'plan') and rec.get(kind) is not None else None
        ep.read_request()
        labels = sorted({str(r.get('aisle_name') or '') for r in task['rows'] if r.get('aisle_name')})
        owners = {lab: ep.owner_of(lab) for lab in labels}
        lost = [lab for lab, o in owners.items() if not o]
        total['readings'] += 1
        total['readings with a stray own aisle'] += bool(lost)
        items = [(it.name, it.shelf) for it in ep.items]
        print(f'{task_id} {probe[:7]} items {items} | aisle labels {labels} | owner 0: {lost}')
print(dict(total))
