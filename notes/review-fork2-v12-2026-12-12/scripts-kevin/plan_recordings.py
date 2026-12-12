"""Whether the four-goal basket runs already hold the question plans (PLAN calls and the plan arrays in the events).

Usage: python3 -I plan_recordings.py RUN_DIR [RUN_DIR ...]   (run directories under forks/fork_2/eval)
"""
import collections
import glob
import json
import sys

for run in sys.argv[1:]:
    calls, models = 0, collections.Counter()
    for line in open(f'{run}/calls.jsonl'):
        if 'choose the questions a shopping agent' in line:
            calls += 1
            models[json.loads(line).get('model')] += 1
    arrays = 0
    for f in glob.glob(f'{run}/events/*.json'):
        text = json.dumps(json.load(open(f)))
        arrays += '"plan", "ask": [{"item"' in text
    print(run.rstrip('/').split('/')[-1], 'PLAN calls', calls, dict(models), 'episodes with a recorded plan array', arrays)
