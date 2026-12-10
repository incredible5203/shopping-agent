"""Which judge-accepted listings a Sasu-line agent's own `ruled_out` rejects, under the requirement wordings its briefs
actually wrote, and which clause decides.

For every single-goal replica task: every distinct requirement list the agent's briefs wrote for that goal in the given
paid runs (single goals and the goals of long baskets), the replica's judge-accepted single-line orders of the task,
and the whole aisle's listing records. `ruled_out` decides each accepted listing. When it rejects one, the same call
is repeated with the property's own-attribute check (`near_need(own=True)`, the last clause) switched off: if the
listing then passes, that clause alone decided. For those, the output says whether any listing of the aisle states
the requested value (`shelf_says`), the condition the clause before it requires. Where the source has a separate
reading for lines the model carted (`ruled_out(..., read=True)`, the checkout gate), its counts are printed too. The
gap test the older holds use on the model's lines (`near_need(ident, n)`: `near_hold` at the checkout, the review and
decline filters) is counted as is and, where the source supports it, with the shelf-vocabulary condition.

With --judged CATEGORY (for example request_not_met) the listings of single-line orders the judge put in that
category are tested instead of the accepted ones, to see which wrong listings each clause catches.

Usage: python3 -I accepted_ruled.py AGENT_PATH TASKS_JSON_GZ CATALOGUE_JSONL_GZ [--judged CATEGORY] EVAL_DIR [...]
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


def wordings(folders, agent_slots):
    found = collections.defaultdict(set)
    store = RB.RW.Store.get()
    for folder in folders:
        for line in open(folder / 'episodes.jsonl'):
            row = json.loads(line)
            if (folder.name, row['slot']) not in agent_slots:
                continue
            trace_path = folder / 'events' / f"{row['slot']}-{row['task']}.json"
            if not trace_path.exists():
                continue
            brief = next((e['brief'] for e in json.load(open(trace_path)) if isinstance(e, dict) and e.get('kind') == 'brief'), {})
            items = [i for i in brief.get('items') or [] if isinstance(i, dict)]
            for task in row['task'].split('+'):
                aisle = RB.aisle_of(task, store)
                words = set(aisle.lower().split())
                entry = max(items, key=lambda i: len(set(str(i.get('name', '')).lower().split()) & words) + (str(i.get('shelf', '')).lower() == aisle.lower()) * 3, default=None)
                if entry is not None and (len(items) == 1 or set(str(entry.get('name', '')).lower().split()) & words):
                    found[task].add(tuple(str(x) for x in entry.get('musts') or []))
    return found


def main():
    lib = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'checks' / 'finish.py'), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    tasks = json.load(gzip.open(sys.argv[2]))
    records = {}
    for line in gzip.open(sys.argv[3]):
        entry = json.loads(line)
        if entry.get('detail'):
            records[entry['detail']['id']] = entry['detail']
    aisles = collections.defaultdict(list)
    for record in records.values():
        aisles[record.get('aisle_name')].append(record)
    rest = sys.argv[4:]
    judged = 'correct'
    if rest[:1] == ['--judged']:
        judged, rest = rest[1], rest[2:]
    folders = [Path(p) for p in rest]
    slots = set()
    for folder in folders:
        plan = json.load(open(folder / 'plan.json'))
        for slot, (path, _) in plan['artifacts'].items():
            if path == 'forks/fork_2/agent.py':
                slots.add((folder.name, slot))
    found = wordings(folders, slots)
    store = RB.RW.Store.get()
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                               'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in lib['TOOLS']]
    counts = collections.Counter()
    examples = []
    for task, lists in sorted(found.items()):
        accepted = [json.loads(k)[0][0] for k, v in (tasks[task]['labels'].get('orders') or {}).items() if len(json.loads(k)) == 1 and v['category'] == judged]
        aisle = RB.aisle_of(task, store)
        listings = aisles[aisle]
        for musts in sorted(lists):
            if not musts:
                continue
            store_ = lib['Store']({r['id']: {'price': r.get('price') or 0} for r in listings})
            client.handler = store_.respond
            ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
            ep.no_credit = True
            ep.roles = dict(lib['ROLES'])
            ep.brief = {'roles': dict(lib['ROLES']), 'pick': 'any', 'process': []}
            ep.items = [m.Item(aisle.lower(), aisle, 1, list(musts))]
            ep.price_key, ep.stock_key = 'price', 'stock_ok'
            ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in listings]})
            for r in listings:
                ep.absorb(dict(r))
            for ident in accepted:
                if ident not in ep.full:
                    continue
                try:
                    counts['at the checkout (lines the model read): ' + ('ruled out' if ep.ruled_out(ident, 1, True) else 'passed')] += 1
                except TypeError:
                    pass
                try:
                    counts['at the forced finish (strict, less specific allowed): ' + ('ruled out' if ep.ruled_out(ident, 1, False, True) else 'passed')] += 1
                except TypeError:
                    pass
                counts['near_need gap (near_hold, review filters): ' + ('held' if ep.near_need(ident, 1) else 'passed')] += 1
                try:
                    counts['near_need gap with shelf vocabulary: ' + ('held' if ep.near_need(ident, 1, False, True) else 'passed')] += 1
                except TypeError:
                    pass
                reason = ep.ruled_out(ident, 1)
                if not reason or reason.startswith('not read'):
                    counts['passed' if not reason else 'not read'] += 1
                    continue
                keep = ep.near_need
                ep.near_need = lambda *a, **k: None
                alone = not ep.ruled_out(ident, 1)
                ep.near_need = keep
                prop, _, value = reason.partition(':')
                said = ep.shelf_says(1, prop.strip(), m._bare_value(value).strip())
                counts[('ruled out by the own-attribute clause alone' if alone else 'ruled out by an earlier clause') + (', shelf states the value' if said else ', no listing states the value')] += 1
                examples.append({'task': task, 'listing': ident, 'need': reason, 'own': ep.own_values(ident, prop.strip())[:2], 'clause': 'own attribute' if alone else 'earlier', 'shelf_says': said})
    print(f'judged {judged}; tasks {len(found)}, wordings {sum(len(v) for v in found.values())}')
    for key, n in sorted(counts.items(), key=str):
        print(f'{key}: {n}')
    for e in examples:
        print(json.dumps(e)[:260])


if __name__ == '__main__':
    main()
