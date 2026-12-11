"""Is v1's near hold right about the line it holds? (agent_v2 plan, D, the ending stage)

**The hold.** `near_hold`, inside `buy_holds`, stops a checkout without using a step. It fires when a cart line's record
does not state a requirement "in its own words": the value is under another key, in the title or seller notes, or
given as a near form. It then tells the loop to swap the line for a listing whose record states the requirement.
- It runs once per line and requirement.
- A line it marks is also exempt from the late decline hold (`near_lines(lines, 'decline hold')`).
- In race 50 (`t-2b39ddf3c1`), `train` v1 moved off accepted listings whose buckle is named in the title, a style
  value or the seller notes. It moved to the one listing with "Closure: buckle", and after that listing sold out it
  ended without a purchase. The race record cannot show the hold, because a hold uses no step.

**The audit.** The paid runs' traces record each hold (`events/*.json`, kind `near_hold`). Each held line is looked
up in the replica's empirical labels: real qualifying episodes that ordered exactly that one listing, one unit
(`notes/qualifying-replica/data/tasks.json.gz`). A hold is:
- **wrong** when its line is labelled correct, process missed or not the best option: the listing meets the
  shopper's requirements;
- **right** when its line is labelled request not met or needs not found;
- **unlabelled** otherwise.

For each hold the episode's outcome is also given: whether the final order kept the held line, and the verdict.

Usage: python3 -I near_hold_audit.py EVAL_DIR [EVAL_DIR ...]
"""
import collections
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MEETS = {'correct', 'process_requirement_missed', 'not_the_best_option'}
FAILS = {'request_not_met', 'needs_not_found'}


def single_labels(labels):
    out = {}
    for key, entry in (labels.get('orders') or {}).items():
        lines = json.loads(key)
        if len(lines) == 1 and lines[0][1] == 1 and entry.get('category') not in ('conflict', 'process_only', None):
            out[lines[0][0]] = entry['category']
    return out


def walk(node):
    if isinstance(node, dict):
        if node.get('kind') == 'near_hold':
            yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def main():
    tasks = json.load(gzip.open(ROOT / 'notes' / 'qualifying-replica' / 'data' / 'tasks.json.gz'))
    labels = {t: single_labels(v.get('labels') or {}) for t, v in tasks.items()}
    tally = collections.Counter()
    rows = []
    for run in sys.argv[1:]:
        run = Path(run)
        episodes = {}
        if (run / 'episodes.jsonl').exists():
            for line in open(run / 'episodes.jsonl'):
                e = json.loads(line)
                episodes[e['episode']] = e
        for path in sorted((run / 'events').glob('*.json')) if (run / 'events').exists() else []:
            slot, _, task_ids = path.stem.partition('-')
            e = episodes.get(f'{slot}:{task_ids}') or {}
            final = {l['id'] for o in (e.get('orders') or [])[-1:] for l in o.get('lines') or []}
            verdict = (e.get('verdict') or {}).get('category') or ('declined' if e.get('declines') else '?')
            for hold in walk(json.load(open(path))):
                line = hold.get('line')
                task = next((t for t in task_ids.split('+') if line in labels.get(t, {})), None)
                label = labels[task][line] if task else None
                kind = 'wrong' if label in MEETS else 'right' if label in FAILS else 'unlabelled'
                kept = line in final
                tally[(kind, 'kept' if kept else 'swapped or no order')] += 1
                rows.append((run.name, task_ids if '+' not in task_ids else 'basket', line, hold.get('need'), str(hold.get('says'))[:90],
                             label, kind, 'kept' if kept else 'not kept', verdict))
    print('holds', len(rows))
    for (kind, kept), n in sorted(tally.items()):
        print(f'  {kind:10s} {kept:22s} {n}')
    distinct = {(r[2], r[3]): r for r in rows}
    print('distinct (line, requirement)', len(distinct), dict(collections.Counter(r[6] for r in distinct.values())))
    print()
    for r in rows:
        print(' | '.join(str(x) for x in r))


if __name__ == '__main__':
    main()
