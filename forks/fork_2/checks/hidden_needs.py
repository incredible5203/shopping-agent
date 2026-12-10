"""Offline cases: does a Sasu-line agent's first question for an item name the property where the replica hid a need?

For each qualifying task with a recorded hidden need, the agent reads listings of the task's aisle (exact detail
records from the replica catalogue): every listing, or only the 16, 12 or 8 cheapest (closer to what it has read
when it first asks). The requirements come from real model output: paid run 25's plans, in the "property: constraint" form.
Then the agent's own question planner runs (no model: the planner model's picks are absent) and the first one and two
labels of the item's lane are compared with the hidden fields.

Usage: python3 -I checks/hidden_needs.py AGENT_PATH PLAN_CALLS_JSONL TASKS_JSON_GZ CATALOGUE_JSONL_GZ
"""
import collections
import gzip
import json
import runpy
import sys
from pathlib import Path


def main():
    here = Path(__file__).parent
    lib = runpy.run_path(str(here / 'finish.py'), run_name='lib')
    vm = runpy.run_path(str(here / 'value_match.py'), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    plans = vm['plans_of'](sys.argv[2])
    tasks = json.load(gzip.open(sys.argv[3]))
    records = {}
    for line in gzip.open(sys.argv[4]):
        entry = json.loads(line)
        if entry.get('detail'):
            records[entry['detail']['id']] = entry['detail']
    aisles = collections.defaultdict(list)
    for record in records.values():
        aisles[record.get('aisle_name')].append(record)
    totals = collections.Counter()
    for task, data in sorted(tasks.items()):
        hidden = [h['field'] for h in data.get('hidden_needs') or []]
        if not hidden or task not in plans:
            continue
        labels = {json.loads(k)[0][0]: v['category'] for k, v in (data['labels'].get('orders') or {}).items() if len(json.loads(k)) == 1}
        aisle = collections.Counter(records[i]['aisle_name'] for i in labels if i in records).most_common(1)[0][0]
        musts = [x for x in (vm['must'](n) for n in plans[task]['items'][0]['needs']) if x]
        ranked = sorted(aisles[aisle], key=lambda r: r.get('price') or 0)
        for scope, chosen in (('all listings', ranked), ('sixteen cheapest', ranked[:16]), ('twelve cheapest', ranked[:12]), ('eight cheapest', ranked[:8])):
            store = lib['Store']({r['id']: {'price': r.get('price') or 0} for r in chosen})
            client.handler = store.respond
            tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                                       'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in lib['TOOLS']]
            ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
            ep.no_credit = True
            ep.roles = dict(lib['ROLES'])
            ep.brief = {'roles': dict(lib['ROLES']), 'pick': 'any', 'process': []}
            ep.items = [m.Item(plans[task]['items'][0]['name'], aisle, 1, musts)]
            ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in chosen]})
            for r in chosen:
                ep.absorb(dict(r))
            lane = ep.plan_lanes(3).get(1) or []
            want = {m._words(h) for h in hidden}
            first = [m._words(x) for x in lane[:2]]
            hit1 = bool(first[:1]) and first[0] in want
            hit2 = bool(set(first) & want)
            totals[(scope, 'first')] += hit1
            totals[(scope, 'first two')] += hit2
            totals[(scope, 'tasks')] += 1
            print(f"{'ok ' if hit1 else ('two' if hit2 else 'no ')} {task} {aisle[:24]:24} {scope:14} hidden {hidden} | asks first {lane[:3]}")
    for scope in ('all listings', 'sixteen cheapest', 'twelve cheapest', 'eight cheapest'):
        n = totals[(scope, 'tasks')]
        print(f"{scope}: hidden field first {totals[(scope, 'first')]} of {n}, within the first two {totals[(scope, 'first two')]} of {n}")


if __name__ == '__main__':
    main()
