"""Would a Sasu-line agent's own "ruled out" test have stopped the wrong lines of its paid replica runs, and at what cost?

For every judged goal of the given paid runs (replica single goals and long baskets), the ordered line of that goal,
the item's requirements as the episode's own brief wrote them, and the listing records of the goal's aisle (exact
replica details; the whole aisle is read). The agent's `ruled_out` decides the line. Lines the judge accepted and
lines it rejected are counted separately: the first are the gate's false stops, the second its catches.

Usage: python3 -I order_gate_check.py AGENT_PATH CATALOGUE_JSONL_GZ EVAL_DIR [EVAL_DIR ...]
"""
import collections
import gzip
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
sys.path.insert(0, str(ROOT / 'tests'))
import replica_basket as RB  # noqa: E402


def main():
    lib = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'checks' / 'finish.py'), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    store = RB.RW.Store.get()
    records = {}
    for line in gzip.open(sys.argv[2]):
        entry = json.loads(line)
        if entry.get('detail'):
            records[entry['detail']['id']] = entry['detail']
    aisles = collections.defaultdict(list)
    for record in records.values():
        aisles[record.get('aisle_name')].append(record)
    counts = collections.Counter()
    examples = []
    for folder in map(Path, sys.argv[3:]):
        for line in open(folder / 'episodes.jsonl'):
            ep_row = json.loads(line)
            trace_path = folder / 'events' / f"{ep_row['slot']}-{ep_row['task']}.json"
            if not trace_path.exists():
                continue
            trace = json.load(open(trace_path))
            brief = next((e['brief'] for e in trace if isinstance(e, dict) and e.get('kind') == 'brief'), {})
            lines = ((ep_row.get('orders') or [{}])[-1].get('lines') or [])
            if '+' in ep_row['task']:
                parts = [(p['task'], p['category']) for p in (ep_row['verdict']['details'][0].get('parts') or [])]
            else:
                parts = [(ep_row['task'], ep_row['verdict']['category'])]
            for task, category in parts:
                aisle = RB.aisle_of(task, store)
                pick = next((x['id'] for x in lines if (records.get(x['id']) or {}).get('aisle_name') == aisle), None)
                if not pick or pick not in records or category not in ('correct', 'request_not_met', 'needs_not_found', 'not_the_best_option'):
                    continue
                entry = max((i for i in brief.get('items') or [] if isinstance(i, dict)),
                            key=lambda i: len(m._roots(str(i.get('name', '')) + ' ' + str(i.get('shelf', ''))) & m._roots(aisle)) + (str(i.get('shelf', '')).lower() == aisle.lower()) * 3,
                            default=None)
                if entry is None:
                    continue
                listings = aisles[aisle]
                store_ = lib['Store']({r['id']: {'price': r.get('price') or 0} for r in listings})
                client.handler = store_.respond
                tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                                           'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in lib['TOOLS']]
                ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
                ep.no_credit = True
                ep.roles = dict(lib['ROLES'])
                ep.brief = {'roles': dict(lib['ROLES']), 'pick': brief.get('pick') or 'any', 'process': []}
                ep.items = [m.Item(str(entry.get('name') or aisle), aisle, 1, [str(x) for x in entry.get('musts') or []])]
                ep.price_key, ep.stock_key = 'price', 'stock_ok'
                ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in listings]})
                for r in listings:
                    ep.absorb(dict(r))
                reason = ep.ruled_out(pick, 1)
                judged = 'accepted' if category == 'correct' else 'rejected (' + category + ')'
                counts[(judged, 'stopped' if reason else 'passed')] += 1
                try:
                    counts[(judged + ', checkout', 'stopped' if ep.ruled_out(pick, 1, True) else 'passed')] += 1
                except TypeError:
                    pass
                try:
                    counts[(judged + ', forced finish', 'stopped' if ep.ruled_out(pick, 1, False, True) else 'passed')] += 1
                except TypeError:
                    pass
                if reason or category == 'request_not_met':
                    examples.append({'run': folder.name, 'slot': ep_row['slot'], 'task': task, 'line': pick, 'judge': category,
                                     'musts': entry.get('musts'), 'ruled_out': reason})
    for key, n in sorted(counts.items()):
        print(f'{key[0]:36} {key[1]:8} {n}')
    for e in examples:
        print(json.dumps(e)[:300])


if __name__ == '__main__':
    main()
