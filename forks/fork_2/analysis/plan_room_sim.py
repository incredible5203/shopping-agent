"""Which recorded episodes would plan with the light model under the plan-room rule.

For each fork_2 episode of the given paid runs: the spend before its plan call (its own trace, in time order), the plan
prompt's size (the recorded request), and its step limit (the task's limit for single goals, 30 per item plus 8 for a
replica basket). The rule keeps the heavy plan when spend + the heavy plan's expected cost (prompt characters times the
heavy prior and the margin, as before any heavy call) + a loop room for every step of the limit stays under the
ceiling. Steps already used before the plan are ignored, so the loop room is an upper bound.

Usage: python3 -I plan_room_sim.py TASKS_JSON_GZ EVAL_DIR [EVAL_DIR ...]
"""
import collections
import gzip
import json
import sys
from pathlib import Path

CEILING = min(0.8 * 2.0 / 30 - 0.0067, 0.8 * 5.0 / 90 - 0.0067)
HEAVY_CHAR, MARGIN, STEP_ROOM = 1.8e-06, 1.25, 0.00015


def main():
    tasks = json.load(gzip.open(sys.argv[1]))
    table = collections.defaultdict(collections.Counter)
    for folder in map(Path, sys.argv[2:]):
        slots = {s for s, (p, _) in json.load(open(folder / 'plan.json'))['artifacts'].items() if p == 'forks/fork_2/agent.py'}
        prompts = {}
        for line in gzip.open(folder / 'calls.jsonl.gz'):
            row = json.loads(line)
            q = row.get('request')
            if row['episode'].split(':')[0] not in slots or not isinstance(q, dict):
                continue
            text = ''.join(m.get('content') if isinstance(m.get('content'), str) else '' for m in q.get('messages') or [])
            if text.startswith('You choose the questions'):
                prompts.setdefault(row['episode'], len(text))
        for line in open(folder / 'episodes.jsonl'):
            e = json.loads(line)
            key = f"{e['slot']}:{e['task']}"
            if e['slot'] not in slots or key not in prompts:
                continue
            goals = e['task'].split('+')
            steps = 30 * len(goals) + 8 if len(goals) > 1 else int(tasks[goals[0]].get('step_limit') or 38)
            trace = json.load(open(folder / 'events' / f"{e['slot']}-{e['task']}.json"))
            calls = sorted(next((x for x in reversed(trace) if isinstance(x, dict) and x.get('kind') == 'calls'), {}).get('model') or [], key=lambda c: c.get('at') or 0)
            plan_at = next((c.get('at') for c in calls if c.get('call') == 'plan'), None)
            if plan_at is None:
                continue
            before = sum(c.get('usd') or 0 for c in calls if (c.get('at') or 0) < plan_at)
            guess = prompts[key] * HEAVY_CHAR * MARGIN
            heavy = before + guess + steps * STEP_ROOM <= CEILING
            row = table[len(goals)]
            row['episodes'] += 1
            row['heavy plan kept' if heavy else 'light plan'] += 1
    for size, row in sorted(table.items()):
        print(f'{size}-goal: ' + ', '.join(f'{k} {v}' for k, v in row.items() if v))


if __name__ == '__main__':
    main()
