"""Which row field a Sasu-line agent takes for the shelf (category_key) after the first search page of each paid episode.

For every single-goal episode of the given replica runs: the first search the loop model sent (from the episode's
trace), answered again by the replica world (recorded pages, search='observed'); the agent's own category_key over
those rows; the number of brands on the page; the episode's search count and judged category. Item ownership
(item_ids, named_ids) and every shelf-evidence rule read through that key, so a key other than the shelf's leaves the
item without listings while it stays in force.

Usage: python3 -I category_key_probe.py AGENT_PATH EVAL_DIR [EVAL_DIR ...]
"""
import collections
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402


def main():
    lib = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'checks' / 'finish.py'), run_name='lib')
    m, _ = lib['load'](sys.argv[1])
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                               'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in lib['TOOLS']]
    keys = collections.Counter()
    for folder in map(Path, sys.argv[2:]):
        for line in open(folder / 'episodes.jsonl'):
            row = json.loads(line)
            if '+' in row['task']:
                continue
            trace = json.load(open(folder / 'events' / f"{row['slot']}-{row['task']}.json"))
            query = next((json.loads(c.get('arguments') or '{}') for e in trace if isinstance(e, dict) and e.get('kind') == 'turn'
                          for c in e.get('calls') or [] if c.get('name') == 'find_goods'), None)
            if query is None:
                continue
            observation = RW.ReplicaWorld(row['task'], search='observed').call('find_goods', query)
            found = (observation.get('listings_set') if isinstance(observation, dict) else None) or []
            ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
            ep.no_credit = True
            ep.absorb({'results': [dict(r) for r in found]})
            key = ep.category_key() if found else None
            keys[(folder.name, row['slot'], key)] += 1
            brands = len({r.get('brand') for r in found})
            searches = sum(1 for c in row.get('world_calls') or [] if c == 'find_goods')
            print(f"{folder.name[:5]} {row['slot']} {row['task']} q={list(query.values())[0]!r:40} rows={len(found)} "
                  f"brands={brands} key={key} searches={searches} judged={(row.get('verdict') or {}).get('category')}")
    print()
    for (run, slot, key), n in sorted(keys.items(), key=lambda x: (x[0][0], x[0][1], str(x[0][2]))):
        print(f'{run} {slot} key={key}: {n}')


if __name__ == '__main__':
    main()
