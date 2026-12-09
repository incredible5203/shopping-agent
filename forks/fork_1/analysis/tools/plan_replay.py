"""Replay the plans a real model produced in a paid run through the current agent, offline.

Each episode of the R16 world is rerun with the scripted stand-in of smoke.py, except
that the items and needs come from the plan model's recorded answer (the product noun
is used as the search text, since the local search matches every word). A guard against
faults in turning the request into needs; not an acceptance target.

Usage: python3 -I plan_replay.py [TASK ...]   (RUN selects the paid run directory, AGENT the agent file)
"""
import os
from pathlib import Path
FORK = Path(__file__).resolve().parents[2]
RUN = os.environ.get('RUN', 'eval/run19-r5-default')
AGENT = os.environ.get('AGENT', 'agent.py')
import json, sys, runpy
TASKS = sys.argv[1:]; sys.argv = ['x']
g = runpy.run_path(str(FORK / 'smoke.py'), run_name='lib')
plans = {}
for l in open(str(FORK / RUN / 'calls.jsonl')):
    row = json.loads(l)
    if row['call'] == 1:
        content = row['response']['choices'][0]['message']['content']
        plans[row['episode'].split(':')[1]] = json.loads(content[content.index('{'):content.rindex('}') + 1])
real_plan_for = g['plan_for']
def plan_for(world):
    plan = real_plan_for(world)
    plan['items'] = [dict(i, name=world.spec.kind) for i in plans[world.spec.task_id]['items']]
    return plan
g['plan_for'].__globals__['plan_for'] = plan_for
rows = [g['run'](str(FORK / AGENT), t, {}) for t in (TASKS or sorted(plans))]
for r in rows:
    if not r['correct'] or TASKS: print(json.dumps(r)[:300])
print('correct', sum(r['correct'] for r in rows), 'of', len(rows), 'wrong orders', sum(r['wrong_order'] for r in rows))
