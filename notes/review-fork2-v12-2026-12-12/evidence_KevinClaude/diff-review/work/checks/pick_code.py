"""Decision replay for D1: under a cheapest pick, the code swaps in a cheaper proven listing (agent_v4 plan).

**The defect** (Wesley's review of v3, section 3a). In 4 of the 5 not-the-best losses of fork_2's replica runs, the
code wrote the cheaper correct listing into the check prompt, and the check model passed the dearer cart:

| Run | Task | Ordered | Named as cheaper |
|---|---|---|---|
| run23, run37 | `t-b47de9595e` | `p-a6eb681ac7a5` (4290) | `p-10dea96f8a77` (2290) |
| run25 | `t-32cbbe307e` | `p-b015bb8aa16a` (4818) | `p-f1dd99609db5` (3500) |
| run37 | `t-32cbbe307e` | `p-8a1e961fc50a` (4161) | `p-f1dd99609db5` (3500) |

**The change.** `pick_swap` runs at checkout under a cheapest pick. When a read listing of the item is cheaper than the
cart line and strictly proves every requirement in force, the code swaps it in.

**The cases.** Each is built on the replica's real records of the line's aisle:
- the agent has the rows of the aisle;
- it has the full records of the ordered line and of the listing the check prompt named;
- the requirement and budget are the task's.

**The controls:**
- with every record of the aisle read, the listing the code ends with is one the replica's labels call correct;
- a line that is already the cheapest proven one is not swapped.

Usage: python3 -I checks/pick_code.py AGENT_PATH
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
    ('t-32cbbe307e run37', 'sweatshirt or hoodie', ['material: 100% cotton'], 8300, 'p-8a1e961fc50a', ['p-f1dd99609db5'], 'p-f1dd99609db5'),
    ('t-32cbbe307e run25', 'sweatshirt or hoodie', ['material: 100% cotton'], 8300, 'p-b015bb8aa16a', ['p-f1dd99609db5'], 'p-f1dd99609db5'),
    ('t-b47de9595e run23/run37', 'sweater or cardigan', ['colour: brown'], 4800, 'p-a6eb681ac7a5', ['p-10dea96f8a77'], 'p-10dea96f8a77'),
]


def catalogue():
    out = {}
    for line in gzip.open(DATA / 'catalogue.jsonl.gz'):
        entry = json.loads(line)
        detail = entry.get('detail')
        if detail and detail.get('id'):
            out[detail['id']] = detail
    return out


def labels():
    tasks = json.load(gzip.open(DATA / 'tasks.json.gz'))
    out = {}
    for task, spec in tasks.items():
        for key, entry in (spec.get('labels') or {}).get('orders', {}).items():
            lines = json.loads(key)
            if len(lines) == 1:
                out[(task, lines[0][0])] = entry.get('category')
    return out


def episode(m, client, catalog, item, musts, budget, line, read_full):
    aisle = catalog[line].get('aisle_name')
    shelf = [r for r in catalog.values() if r.get('aisle_name') == aisle]
    store = LIB['Store']({r['id']: {'price': r.get('price') or 0} for r in shelf})
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}}
             for n, p, r in LIB['TOOLS']]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'x'}, 'pick': 'cheapest', 'budget_scope': 'total', 'process': []}
    ep.budget = budget
    ep.items = [m.Item(item, aisle, 1, list(musts))]
    ep.items[0].pick = 'cheapest'
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in shelf]})
    for i in read_full:
        ep.absorb(dict(catalog[i]))
    ep.set_cart({line: 1}, 0)
    return ep, shelf


def main():
    m, client = LIB['load'](sys.argv[1])
    if not hasattr(m.Loom, 'pick_swap'):
        print('this agent has no code pick (D1 not built)')
        return
    catalog, label = catalogue(), labels()
    good = total = 0
    for name, item, musts, budget, line, named, want in CASES:
        ep, _ = episode(m, client, catalog, item, musts, budget, line, [line] + named)
        said = ep.pick_swap()
        got = ep.cart_ids()
        ok = got == [want]
        good += ok
        total += 1
        print('ok ' if ok else 'BAD', name, '| cart', got, '| want', [want], '|', said[:120])
        ep, shelf = episode(m, client, catalog, item, musts, budget, line, [r['id'] for r in shelf_of(catalog, line)])
        for _ in range(4):
            if not ep.pick_swap():
                break
        final = ep.cart_ids()
        task = name.split()[0]
        verdict = label.get((task, final[0])) if final else None
        ok = verdict == 'correct'
        good += ok
        total += 1
        print('ok ' if ok else 'BAD', name, '| every record of the aisle read: ends with', final, 'labelled', verdict)
        ep, _ = episode(m, client, catalog, item, musts, budget, want, [want] + [line])
        said = ep.pick_swap()
        ok = ep.cart_ids() == [want] and not said
        good += ok
        total += 1
        print('ok ' if ok else 'BAD', name, '| the cheapest proven line is kept', ep.cart_ids())
    print('passed', good, 'of', total)


def shelf_of(catalog, line):
    aisle = catalog[line].get('aisle_name')
    return [r for r in catalog.values() if r.get('aisle_name') == aisle]


if __name__ == '__main__':
    main()
