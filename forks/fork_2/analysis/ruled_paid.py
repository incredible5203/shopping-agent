"""What the checkout's ruled-out test (P-H) did in paid runs, and how each affected goal was judged.

Per episode, from its trace (events/<slot>-<task>.json): code swaps of a ruled-out line ('ruled_swap'; 'swap again' when
the line had been swapped out before), holds of a swapped-out line carted again ('ruled_again'), declines after the
holds ran out ('ruled_decline') and forced-finish refusals ('ruled_finish'). Holds leave no trace entry; they are
read from the episode's model requests (calls.jsonl or calls.jsonl.gz), which carry the hold sentence the checkout
returned. Model calls the runner refused at its spend limit ('capped' records, answered to the agent as a network
error) are counted per episode, and each slot's goals are also scored over the episodes that had none. Each line is
mapped to its goal by the listing's aisle (replica catalogue), and the goal's judged category is printed next to it.
A second table gives, per slot, the judged category of every goal (single goals and the parts
of long baskets; a declined basket's goals show 'declined', goals a basket order left out 'not_bought'), so the goals
with known wrong listings can be compared between slots and runs.

Usage: python3 -I ruled_paid.py CATALOGUE_JSONL_GZ EVAL_DIR [EVAL_DIR ...]
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

HOLD = re.compile(r'(p-[0-9a-f]+) is ruled out for item (\d+) \(([^)]*)\),? and no listing read so far (?:can replace it|is proven to meet it)')


def calls_of(folder):
    path = folder / 'calls.jsonl'
    handle = open(path, 'rb') if path.exists() else gzip.open(folder / 'calls.jsonl.gz')
    holds = collections.defaultdict(set)
    refused = collections.Counter()
    for line in handle:
        row = json.loads(line)
        if row.get('capped'):
            refused[row['episode']] += 1
            continue
        text = json.dumps(row.get('request'))
        if 'no listing read so far' in text:
            for match in HOLD.finditer(text.replace('\\"', '"')):
                holds[row['episode']].add(match.groups())
    return holds, refused


def goals_of(row):
    verdict = row.get('verdict') or {}
    if '+' in row['task']:
        detail = (verdict.get('details') or [{}])[0]
        judged = {p['task']: p['category'] for p in detail.get('parts') or []}
        missing = 'declined' if detail.get('declined') else 'not_bought' if detail.get('ordered') else verdict.get('category')
        return [(task, judged.get(task, missing)) for task in row['task'].split('+')]
    return [(row['task'], verdict.get('category'))]


def main():
    aisle = {}
    for line in gzip.open(sys.argv[1]):
        entry = json.loads(line)
        if entry.get('detail'):
            aisle[entry['detail']['id']] = entry['detail'].get('aisle_name')
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'forks' / 'fork_1'))
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tests'))
    import replica_basket as RB
    store = RB.RW.Store.get()
    table = collections.defaultdict(dict)
    clean = collections.defaultdict(set)
    for folder in map(Path, sys.argv[2:]):
        holds, refused = calls_of(folder)
        counts = collections.Counter()
        for line in open(folder / 'episodes.jsonl'):
            row = json.loads(line)
            goals = goals_of(row)
            for task, category in goals:
                table[(folder.name, row['slot'])][task] = category
                if not refused.get(f"{row['slot']}:{row['task']}"):
                    clean[(folder.name, row['slot'])].add(task)
            by_aisle = {RB.aisle_of(task, store): (task, category) for task, category in goals}
            trace_path = folder / 'events' / f"{row['slot']}-{row['task']}.json"
            trace = json.load(open(trace_path)) if trace_path.exists() else []
            events = []
            for e in trace:
                if not isinstance(e, dict):
                    continue
                if e.get('kind') == 'ruled_swap':
                    events.append(('swap again' if e.get('again') else 'swap', e.get('out'), e.get('in'), e.get('reason')))
                elif e.get('kind') == 'ruled_again':
                    events.append(('carted again', e.get('line'), None, f"held {e.get('held')}"))
                elif e.get('kind') in ('ruled_decline', 'ruled_finish'):
                    for item in e.get('lines') or []:
                        out = item[0] if isinstance(item, (list, tuple)) else item
                        why = item[2] if isinstance(item, (list, tuple)) and len(item) > 2 else ''
                        events.append((e['kind'].split('_')[1], out, None, why))
            for out, number, why in sorted(holds.get(f"{row['slot']}:{row['task']}", ())):
                events.append(('hold', out, None, why))
            for kind, out, new, why in events:
                counts[kind] += 1
                task, category = by_aisle.get(aisle.get(out) or aisle.get(new), ('?', '?'))
                print(json.dumps({'run': folder.name, 'slot': row['slot'], 'goal': task, 'event': kind, 'out': out,
                                  'in': new, 'why': (why or '')[:100], 'goal_judged': category,
                                  'episode_declined': bool(row.get('declines')), 'cost': round(row.get('cost_usd') or 0, 4)}))
        print(f'{folder.name}: ' + ', '.join(f'{k} {n}' for k, n in sorted(counts.items())) if counts else f'{folder.name}: no P-H events')
    print()
    keys = sorted(table)
    tasks = sorted({t for k in keys for t in table[k]})
    print('goal          ' + '  '.join(f'{r.split("-")[0]}/{s}' for r, s in keys))
    for task in tasks:
        print(f'{task:13} ' + '  '.join(f'{(table[k].get(task) or "-")[:12]:>12}' for k in keys))
    print()
    for k in keys:
        cats = collections.Counter(table[k].values())
        kept = [table[k][t] for t in clean[k]]
        print(f'{k[0]} {k[1]}: correct {cats.get("correct", 0)}/{len(table[k])}  ' + ', '.join(f'{c} {n}' for c, n in sorted(cats.items()) if c != 'correct')
              + f'  | goals of episodes without limit-refused calls: correct {kept.count("correct")}/{len(kept)}')


if __name__ == '__main__':
    main()
