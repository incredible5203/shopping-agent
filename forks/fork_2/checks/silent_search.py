"""Decision replay for D3: before ordering a line silent on a requirement, the code searches for a listing that states
it (agent_v4 plan).

**The defect** (Wesley's review of v3, section 5).
- A line whose record states nothing for a requirement was ordered, while no listing stating it had been seen.
- On the cola task `t-6fd2a792df`, fork_2 ordered `p-49ac068a9d5b` in 8 of 16 replica runs. Its record has no pack
  type (labelled needs not found). The correct listings all state "pack type: single".

**The change.** `silent_hold` runs at checkout. For a cart line silent on a requirement (no key named for the
property, and the value not in its text), the code searches the store with the required value, once per item and
requirement. It opens the fitting rows and swaps in the cheapest listing that strictly proves every requirement.

**The cases.** They are built on the replica's real cola aisle, with a store whose search returns the rows whose
name or facts contain a query word, or the full record for a listing id:
- **`t-6fd2a792df`.** The shopper's held-back "pack type: single" is heard, `p-49ac068a9d5b` is carted, and the
  agent has seen only rows without a pack type. The code must search and end with a listing the replica labels
  correct.
- **Control.** The same cart where no listing of the store states the value: the silent line stays.

`t-3254025544` is not a case here. Its reading records the request's explanation ("one can or one bottle") as the
value, which no listing states. That is a reading defect, recorded in the build log, not a search defect.

Usage: python3 -I checks/silent_search.py AGENT_PATH
"""
import gzip
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
DATA = HERE.parents[2] / 'notes' / 'qualifying-replica' / 'data'


def catalogue():
    out = {}
    for line in gzip.open(DATA / 'catalogue.jsonl.gz'):
        entry = json.loads(line)
        detail = entry.get('detail')
        if detail and detail.get('id'):
            out[detail['id']] = detail
    return out


class SearchStore(LIB['Store']):
    def __init__(self, records):
        super().__init__({i: {'price': r.get('price') or 0} for i, r in records.items()})
        self.records = records

    def respond(self, body):
        action = body.get('action') or {}
        if action.get('name') == 'search_items':
            self.step += 1
            words = set(str((action.get('args') or {}).get('query') or '').lower().split())
            exact = [dict(self.records[w]) for w in words if w in self.records]
            if exact:
                return {'observation': {'results': exact}, 'finished': False, 'step': self.step}
            rows = [{k: r.get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for r in self.records.values()
                    if words & set((str(r.get('name')) + ' ' + ' '.join(str(v) for v in (r.get('facts') or {}).values())).lower().split())]
            return {'observation': {'results': rows[:10]}, 'finished': False, 'step': self.step}
        if action.get('name') == 'open_item':
            self.step += 1
            record = self.records.get((action.get('args') or {}).get('item_id'))
            return {'observation': dict(record) if record else {'error': 'no such item'}, 'finished': False, 'step': self.step}
        return super().respond(body)


def run(m, client, records, seen, line, told):
    store = SearchStore(records)
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}}
             for n, p, r in LIB['TOOLS']]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.env.groups = False  # the paid runner refuses batched actions (HTTP 422); the agent then sends them one at a time
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'x'}, 'pick': 'any', 'budget_scope': 'total', 'process': [],
                'search_words': {'tool': 'search_items', 'field': 'query', 'args': {}}}
    ep.budget = 310
    aisle = records[line].get('aisle_name')
    ep.items = [m.Item('cola', aisle, 1, ['dietary needs: sugar free'])]
    ep.items[0].told = list(told)
    ep.price_key, ep.stock_key = 'price', 'stock_ok'
    ep.absorb({'results': [{k: records[i].get(k) for k in ('id', 'name', 'aisle_name', 'price', 'stock_ok')} for i in seen]})
    for i in seen:
        ep.absorb(dict(records[i]))
    ep.set_cart({line: 1}, 0)
    said = ep.silent_hold()
    return ep.cart_ids(), said, [e for e in ep.trace if isinstance(e, dict) and e.get('kind') == 'silent_search']


def main():
    m, client = LIB['load'](sys.argv[1])
    if not hasattr(m.Loom, 'silent_hold'):
        print('this agent has no search before a silent line (D3 not built)')
        return
    catalog = catalogue()
    tasks = json.load(gzip.open(DATA / 'tasks.json.gz'))
    correct = {json.loads(k)[0][0] for k, v in tasks['t-6fd2a792df']['labels']['orders'].items() if v.get('category') == 'correct'}
    line = 'p-49ac068a9d5b'
    aisle = catalog[line].get('aisle_name')
    records = {i: r for i, r in catalog.items() if r.get('aisle_name') == aisle}
    seen = [i for i, r in records.items() if 'pack type' not in (r.get('facts') or {}) and 'pack_type' not in (r.get('facts') or {})][:12]
    if line not in seen:
        seen.append(line)
    good = 0
    cart, said, trace = run(m, client, records, seen, line, ['pack type: single'])
    ok = len(cart) == 1 and cart[0] in correct
    good += ok
    print('ok ' if ok else 'BAD', 't-6fd2a792df: search for "single", end with a correct listing |', cart, '|', trace[-1:] if trace else said[:120])
    stripped = {i: {**r, 'facts': {k: v for k, v in (r.get('facts') or {}).items() if 'pack' not in k.lower()}} for i, r in records.items()}
    cart, said, trace = run(m, client, stripped, seen, line, ['pack type: single'])
    ok = cart == [line]
    good += ok
    print('ok ' if ok else 'BAD', 'control: no listing states the value, the silent line stays |', cart, '|', trace[-1:] if trace else said[:120])
    print('passed', good, 'of 2')


if __name__ == '__main__':
    main()
