"""Shared offline harness for the F1 (silent_on) checks: loads v13 and v14 side by side and builds episodes.

Built on forks/fork_2/checks/finish.py (load, Store, TOOLS, ROLES) and the SearchStore of checks/silent_search.py.
No model is called (no_credit), no network.
"""
import sys
sys.dont_write_bytecode = True
import json
import runpy
from pathlib import Path

REPO = Path('/work/_tensor/oro/private/oro')
HERE = Path(__file__).resolve().parent
LIB = runpy.run_path(str(REPO / 'forks/fork_2/checks/finish.py'), run_name='lib')
AGENTS = {'v13': str(HERE / 'agents/agent_v13.py'), 'v14': str(HERE / 'agents/agent_v14.py')}
CHECKOUT = {'id': 'c-f1', 'type': 'function', 'function': {'name': 'checkout', 'arguments': '{}'}}


def load_both():
    out = {}
    for name, path in AGENTS.items():
        out[name] = LIB['load'](path)
    return out


ROW_KEYS = ('item_id', 'title', 'category', 'price', 'in_stock')


def rec(ident, name, aisle, price, facts, stock=True, **extra):
    """The record shape of checks/finish.py `listing` (item_id, title, category, price, in_stock, attributes)."""
    r = {'item_id': ident, 'title': name, 'category': aisle, 'price': price, 'in_stock': stock}
    if facts is not None:
        r['attributes'] = facts
    r.update(extra)
    return r


class SearchStore(LIB['Store']):
    """Search returns rows whose name or fact values share a word with the query; open returns the full record."""

    def __init__(self, records):
        super().__init__({i: {'price': r.get('price') or 0} for i, r in records.items()})
        self.records = records
        self.log = []

    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        self.log.append((name, json.dumps(args, sort_keys=True)[:120]))
        if name == 'search_items':
            self.step += 1
            self.calls.append(name)
            words = set(str(args.get('query') or '').lower().split())
            exact = [dict(self.records[w]) for w in words if w in self.records]
            if exact:
                return {'observation': {'results': exact}, 'finished': False, 'step': self.step}
            def text(r):
                f = r.get('attributes') if isinstance(r.get('attributes'), dict) else {}
                return (str(r.get('title')) + ' ' + ' '.join(str(v) for v in f.values())).lower().replace('-', ' ').split()
            rows = [{k: r.get(k) for k in ROW_KEYS} for r in self.records.values() if words & set(text(r))]
            return {'observation': {'results': rows[:10]}, 'finished': False, 'step': self.step}
        if name == 'cart_set' and args.get('item_id') not in self.records:  # the harness has no browse tool; refuse ids that are not listings
            self.step += 1
            self.calls.append(name)
            return {'observation': {'error': 'no such item'}, 'finished': False, 'step': self.step}
        if name == 'open_item':
            self.step += 1
            self.calls.append(name)
            r = self.records.get(args.get('item_id'))
            return {'observation': dict(r) if r else {'error': 'no such item'}, 'finished': False, 'step': self.step}
        return super().respond(body)


def build(m, client, records, items, cart, seen=None, budget=None, pick='any', steps=40, told=None):
    """items: [(name, shelf, qty, musts)]; told: {item_number: [needs heard from the shopper]}.
    seen: ids the agent has read in full (default: all records)."""
    store = SearchStore(records)
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}}
             for n, p, r in LIB['TOOLS']]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': steps}, 'binding': {}}})
    ep.no_credit = True
    ep.env.groups = False
    ep.roles = dict(LIB['ROLES'])
    ep.brief = {'roles': dict(LIB['ROLES']), 'buy_args': {}, 'refuse_args': {'reason': 'x'}, 'pick': pick,
                'budget_scope': 'total' if budget is not None else None, 'process': [],
                'search_words': {'tool': 'search_items', 'field': 'query', 'args': {}}}
    ep.budget = budget
    ep.items = [m.Item(n, s, q, list(mu)) for n, s, q, mu in items]
    for number, needs in (told or {}).items():
        ep.items[number - 1].told = list(needs)
    ep.price_key, ep.stock_key = 'price', 'in_stock'
    seen = list(records) if seen is None else list(seen)
    ep.absorb({'results': [{k: records[i].get(k) for k in ROW_KEYS} for i in seen]})
    for i in seen:
        ep.absorb(dict(records[i]))
        if i not in ep.full:  # a record with no facts block: hold it as read in full anyway
            ep.full[i] = dict(records[i])
    ep.set_cart(dict(cart), 0)
    return ep, store


def drive_checkout(ep, store, tries=4):
    """The model calls checkout until the episode ends or `tries` is spent; each 'Not run' reply is followed by another
    checkout, as a model that trusts the cart would do."""
    replies = []
    for _ in range(tries):
        if store.ended:
            break
        try:
            replies.append(str(ep.call_reply([CHECKOUT], 0, dict(CHECKOUT, id=f'c-f1-{len(replies)}'), {}))[:300])
        except Exception as exc:
            replies.append(f'EXC {type(exc).__name__}: {exc}'[:300])
            break
    trace = [e for e in ep.trace if isinstance(e, dict) and e.get('kind') in ('silent_search', 'pick_swap', 'swap_refused')]
    searched = [a for n, a in store.log if n == 'search_items']
    return {'ended': store.ended[0] if store.ended else 'not ended',
            'bought': sorted(i for i, n in (store.ended[1] if store.ended else {}).items() if n > 0),
            'searches': searched, 'events': trace, 'replies': replies}
