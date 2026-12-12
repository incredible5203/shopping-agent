"""Decision replay for D2: no ending without a purchase while a proven basket exists (agent_v4 plan).

**The defect** (Wesley's review of v3, section 3b). Six recorded wrong declines ended at the step limit after
`ruled_swap`, `late_ruled_decline` and `forced_refuse`, or after a model's hold, with a correct listing in view:
- `t-a9bf915ffc` in run27, run29 and run35 (v3);
- `t-3254025544` in run12 and run14;
- `t-e622afe641` in run16.

**The change.** Before any ending without a purchase (`finish`, `late_ruled_decline`, the loop's own refuse call),
the code carts and checks out a proven basket when one exists and the steps allow. A proven basket has, for every
item, a read, buyable listing in stock that strictly proves every requirement in force, within the caps and the
budget.

**The cases.** Each is built on the replica's real records of the task's aisle:
- the requirements, budget and pick are those of the episode's recorded reading;
- every labelled listing of the task has been read (the correct one was in the agent's prompts).

The cart holds the line the episode held at its decline. Three steps are left, and the agent's own `call_reply`
gets the call the episode made: a checkout that ran into `late_ruled_decline`, or the loop's refuse call. The agent's
`finish` follows if the episode has not ended. The case passes when it orders a listing the replica labels correct. A case
whose recorded reading states the requirement in words no listing's record states (`t-3254025544`'s "one can or one
bottle" for a store that writes "single") is reported, not judged: no proof can exist there.

run35 (v3) is reported too at its decline step: with one step left, no ending code can swap a line and check out.
**run35 at its decision point (v5 plan, V2).** The code had ruled out `p-47ad4ce4c539` ("size: large" not stated)
and put `p-6a8a72d6e843` in its place, which strictly states every requirement. The loop model then carted
`p-47ad4ce4c539` again, and the episode declined at the step limit. The case replays that cart call with three steps
left: the call must be held without a step, and the checkout must order `p-6a8a72d6e843` (labelled correct). The
control: when the line in the cart is not strictly proven, the model's cart call goes through.

**The controls** are the existing decline cases: `checks/decline_tasks.py` and `checks/decline_verify.py`. They must
still decline.

Usage: python3 -I checks/no_wrong_decline.py AGENT_PATH
"""
import gzip
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
DATA = HERE.parents[2] / 'notes' / 'qualifying-replica' / 'data'

CASES = [
    ('t-a9bf915ffc run27', 't-a9bf915ffc', 'sweatshirts and hoodies', ['size: large', 'sleeve length: not short'], [], 6550, 'cheapest', 'p-eb4d46dfb609', 'checkout', True),
    ('t-a9bf915ffc run29', 't-a9bf915ffc', 'sweatshirts and hoodies', ['size: large', 'sleeve length: not short'], [], 6550, 'cheapest', 'p-b015bb8aa16a', 'checkout', True),
    ('t-a9bf915ffc run35 (v3)', 't-a9bf915ffc', 'sweatshirts and hoodies', ['size: large', 'sleeve length: not short'], [], 6550, 'cheapest', 'p-47ad4ce4c539', 'checkout', False),
    ('t-3254025544 run12', 't-3254025544', 'cola', ['pack type: one can or one bottle'], ['packaging type: cans'], 126, 'any', 'p-49ac068a9d5b', 'refuse', False),
    ('t-3254025544 run14', 't-3254025544', 'cola', ['pack type: single can or single bottle'], [], None, 'any', None, 'refuse', False),
    ('t-e622afe641 run16', 't-e622afe641', "women's sweater or cardigan", ['material: polyester'], [], 3250, 'any', 'p-5a1a59c0c2d9', 'refuse', True),
]


def main():
    m, client = LIB['load'](sys.argv[1])
    catalog = {}
    for line in gzip.open(DATA / 'catalogue.jsonl.gz'):
        entry = json.loads(line)
        if (entry.get('detail') or {}).get('id'):
            catalog[entry['detail']['id']] = entry['detail']
    tasks = json.load(gzip.open(DATA / 'tasks.json.gz'))
    good = judged = 0
    for name, task, item, musts, told, budget, pick, line, action, judge in CASES:
        orders = tasks[task]['labels']['orders']
        labelled = {json.loads(k)[0][0]: v.get('category') for k, v in orders.items() if len(json.loads(k)) == 1}
        correct = [i for i, c in labelled.items() if c == 'correct' and i in catalog]
        aisle = catalog[correct[0]].get('aisle_name')
        shelf = [r for r in catalog.values() if r.get('aisle_name') == aisle]
        store = LIB['Store']({r['id']: {'price': r.get('price') or 0} for r in shelf})
        client.handler = store.respond
        tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}}
                 for n, p, r in LIB['TOOLS']]
        ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
        ep.no_credit = True
        ep.env.groups = False
        ep.roles = dict(LIB['ROLES'])
        ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing fits.'}, 'pick': pick, 'budget_scope': 'total' if budget else None, 'process': []}
        ep.budget = budget
        ep.items = [m.Item(item, aisle, 1, list(musts))]
        ep.items[0].told = list(told)
        ep.items[0].pick = pick
        ep.price_key, ep.stock_key = 'price', 'stock_ok'
        ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in shelf]})
        for i in labelled:
            if i in catalog:
                ep.absorb(dict(catalog[i]))
        if line:
            ep.set_cart({line: 1}, 0)
        ep.max_steps = ep.step + 3
        tool = 'checkout' if action == 'checkout' else 'end_without_buying'
        call = {'id': 'c1', 'function': {'name': tool, 'arguments': '{}' if tool == 'checkout' else '{"reason": "Nothing fits."}'}}
        ep.call_reply([call], 0, call, {})
        if not ep.finished:
            ep.finish()
        ended = store.ended
        bought = sorted(i for i, q in (ended[1] if ended and ended[0] == 'bought' else {}).items() if q > 0)
        verdict = labelled.get(bought[0]) if len(bought) == 1 else None
        ok = verdict == 'correct'
        trace = [e for e in ep.trace if isinstance(e, dict) and e.get('kind', '').startswith('proven_order')]
        if judge:
            good += ok
            judged += 1
            print('ok ' if ok else 'BAD', name, '| ended', ended[0] if ended else None, bought, 'labelled', verdict, '|', trace[-1:] if trace else '')
        else:
            print('reported', name, '| ended', ended[0] if ended else None, bought, 'labelled', verdict, '(reported, not judged: see the module text)')
    if hasattr(m.Loom, 'settled_back'):
        for name, ok, seen in settled_cases(m, client, catalog, tasks):
            good += ok
            judged += 1
            print('ok ' if ok else 'BAD', name, '|', seen)
    else:
        print('retired: settled_cases test settled_back, which the agent no longer has (fork_2 v13, E2 V1)')
    print('passed', good, 'of', judged)


def settled_cases(m, client, catalog, tasks):
    out = []
    task, ruled, kept = 't-a9bf915ffc', 'p-47ad4ce4c539', 'p-6a8a72d6e843'
    orders = tasks[task]['labels']['orders']
    labelled = {json.loads(k)[0][0]: v.get('category') for k, v in orders.items() if len(json.loads(k)) == 1}
    aisle = catalog[kept].get('aisle_name')
    shelf = [r for r in catalog.values() if r.get('aisle_name') == aisle]
    for proven in (True, False):
        store = LIB['Store']({r['id']: {'price': r.get('price') or 0} for r in shelf})
        client.handler = store.respond
        tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}}
                 for n, p, r in LIB['TOOLS']]
        ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
        ep.no_credit = True
        ep.env.groups = False
        ep.roles = dict(LIB['ROLES'])
        ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing fits.'}, 'pick': 'cheapest', 'budget_scope': 'total', 'process': []}
        ep.budget = 6550
        ep.items = [m.Item('sweatshirts and hoodies', aisle, 1, ['size: large', 'sleeve length: not short'])]
        ep.items[0].pick = 'cheapest'
        ep.price_key, ep.stock_key = 'price', 'stock_ok'
        ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in shelf]})
        for i in (ruled, kept):
            record = dict(catalog[i])
            if i == kept and not proven:
                record['facts'] = {k: v for k, v in (record.get('facts') or {}).items() if 'sleeve' not in k}
            ep.absorb(record)
        ep.set_cart({kept: 1}, 0)
        ep.ruled_swapped[ruled] = kept
        ep.max_steps = ep.step + 3
        before = len(store.calls)
        add = {'id': 'c1', 'function': {'name': 'cart_set', 'arguments': json.dumps({'item_id': ruled, 'quantity': 1})}}
        said = ep.call_reply([add], 0, add, {})
        held = len(store.calls) == before and said.startswith('Not run (no step used)')
        if proven:
            buy = {'id': 'c2', 'function': {'name': 'checkout', 'arguments': '{}'}}
            ep.call_reply([buy], 0, buy, {})
            if not ep.finished:
                ep.finish()
            ended = store.ended
            got = sorted(i for i, q in (ended[1] if ended and ended[0] == 'bought' else {}).items() if q > 0)
            ok = held and got == [kept] and labelled.get(kept) == 'correct'
            out.append(('t-a9bf915ffc run35 at its decision point: the re-cart of the ruled line is held and the proven line ordered', ok, f'held {held}, bought {got}, labelled {labelled.get(kept)}'))
        else:
            out.append(('control: the line in the cart is not strictly proven, so the model\'s cart call goes through', not held, f'held {held}: {said[:100]}'))
    return out


if __name__ == '__main__':
    main()
