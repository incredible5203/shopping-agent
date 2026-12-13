"""Kevin's check of the v17 reviews: does the replica's task data carry validator rule operators?

Usage (repository root): python3 -I -B rule_ops.py notes/qualifying-replica/data/tasks.json.gz
"""
import collections
import gzip
import json
import sys

tasks = json.load(gzip.open(sys.argv[1], 'rt'))
ops = collections.Counter()
ruled = 0
for tid, task in sorted(tasks.items()):
    rules = (task.get('labels') or {}).get('rules') or {}
    ruled += bool(rules)
    for c in rules.get('constraints') or []:
        ops[c.get('op')] += 1
print(f'tasks {len(tasks)}, with labels.rules {ruled}, constraint operators {dict(ops)}')
print('t-3254025544:', tasks['t-3254025544']['labels']['rules']['constraints'])
