"""Value matching on real records: how a Sasu-line agent classifies listings the qualifying judge accepted or rejected.

Requirements come from real model output: the plans a paid run wrote for the 30 qualifying goals (fork_1's run 25,
the same public task ids), converted to the "property: constraint" form a Sasu brief holds (stock and availability
needs dropped, as that brief does). Listings come from the R20 replica's catalogue (exact detail records of each task's
aisle); verdicts from the replica's labelled orders. For every labelled single-line order the agent's own code says
whether the listing is proven (`states_needs`), ruled out, or open, and for every task it says what its fill path would
buy (`ranked_fits` within the budget; a budget the plan gives in dollars is turned into the catalogue's cents).
Offline: no model, no network.

Usage: python3 -I checks/value_match.py AGENT_PATH PLAN_CALLS_JSONL TASKS_JSON_GZ CATALOGUE_JSONL_GZ
"""
import collections
import gzip
import json
import runpy
import sys
from pathlib import Path

DROP = ('stock', 'availability', 'available', 'price', 'budget', 'in stock', 'on the shelf')


def must(need):
    prop, op, value, unit = need['property'], need['op'], need['value'], need.get('unit') or ''
    if prop.strip().lower() in DROP:
        return None
    if op == 'eq':
        return f'{prop}: {value}'
    if op == 'one_of':
        return f'{prop}: ' + ' or '.join(map(str, value if isinstance(value, list) else [value]))
    if op == 'ne':
        return f'{prop}: not ' + ' or '.join(map(str, value if isinstance(value, list) else [value]))
    words = {'min': 'at least', 'max': 'at most', 'above': 'more than', 'below': 'less than'}
    if op in words:
        return f'{prop}: {words[op]} {value} {unit}'.strip()
    if op == 'range' and isinstance(value, list) and len(value) == 2:
        return f'{prop}: between {value[0]} and {value[1]} {unit}'.strip()
    return f'{prop}: {value}'


def plans_of(path):
    plans = {}
    for line in open(path):
        row = json.loads(line)
        if row.get('call') == 1:
            text = row['response']['choices'][0]['message']['content']
            plans[row['episode'].split(':')[1]] = json.loads(text[text.index('{'):text.rindex('}') + 1])
    return plans


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    plans = plans_of(sys.argv[2])
    tasks = json.load(gzip.open(sys.argv[3]))
    records = {}
    for line in gzip.open(sys.argv[4]):
        entry = json.loads(line)
        if entry.get('detail'):
            records[entry['detail']['id']] = entry['detail']
    aisles = collections.defaultdict(list)
    for record in records.values():
        aisles[record.get('aisle_name')].append(record)
    has_rule = hasattr(m.Loom, 'ruled_out')
    counts = collections.Counter()
    picks = collections.Counter()
    rows = []
    for task, plan in sorted(plans.items()):
        labels = {json.loads(k)[0][0]: v['category'] for k, v in (tasks[task]['labels'].get('orders') or {}).items() if len(json.loads(k)) == 1}
        shelf = collections.Counter(records[i]['aisle_name'] for i, c in labels.items() if i in records and c == 'correct').most_common(1)
        if not shelf:
            shelf = collections.Counter(records[i]['aisle_name'] for i in labels if i in records).most_common(1)
        if not shelf or len(plan['items']) != 1:
            continue
        aisle = shelf[0][0]
        listings = [r for r in aisles[aisle] if r.get('id')]
        musts = [x for x in (must(n) for n in plan['items'][0]['needs']) if x]
        store = lib['Store']({r['id']: {'price': r.get('price') or 0} for r in listings})
        client.handler = store.respond
        tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '),
                                                   'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in lib['TOOLS']]
        ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
        ep.no_credit = True
        ep.roles = dict(lib['ROLES'])
        ep.brief = {'roles': dict(lib['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'x'}, 'pick': plan.get('pick') or 'any',
                    'budget_scope': 'total', 'process': []}
        budget = plan.get('budget')
        if isinstance(budget, (int, float)) and 'dollar' in str(plan.get('budget_unit') or '').lower():
            budget = round(budget * 100)
        ep.budget = budget
        ep.items = [m.Item(plan['items'][0]['name'], aisle, 1, musts)]
        ep.price_key, ep.stock_key = 'price', 'stock_ok'
        ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in listings]})
        for r in listings:
            ep.absorb(dict(r))
        for ident, verdict in labels.items():
            if ident not in ep.full:
                continue
            if ep.states_needs(ident, 1):
                state = 'proven'
            elif has_rule:
                state = 'ruled out' if ep.ruled_out(ident, 1) else 'open'
            else:
                state = 'ruled out' if (not ep.buyable(ident) or ep.near_need(ident, 1)) else 'open'
            counts[(verdict, state)] += 1
            rows.append({'task': task, 'listing': ident, 'verdict': verdict, 'state': state, 'musts': musts})
        if has_rule:
            each = False
            pick = next((i for i in ep.ranked_fits(1) if ep.affordable_pick(i, each, ep.items[0])), None)
        else:
            pick = ep.stated_fit(1)
            pick = ep.affordable_pick(pick, False, ep.items[0])
        verdict = labels.get(pick, 'unlabelled') if pick else 'nothing picked'
        decline_ok = (tasks[task]['labels'].get('decline') or {}).get('category') == 'correct'
        picks[('decline is correct' if decline_ok else 'a listing fits', verdict)] += 1
        rows.append({'task': task, 'pick': pick, 'pick_verdict': verdict, 'musts': musts})
    print('listings by judge verdict and agent state:')
    for (verdict, state), n in sorted(counts.items()):
        print(f'  {verdict:22} {state:10} {n}')
    print('fill pick by task:')
    for (kind, verdict), n in sorted(picks.items()):
        print(f'  {kind:18} {verdict:22} {n}')
    if len(sys.argv) > 5:
        json.dump(rows, open(sys.argv[5], 'w'), indent=1)


if __name__ == '__main__':
    main()
