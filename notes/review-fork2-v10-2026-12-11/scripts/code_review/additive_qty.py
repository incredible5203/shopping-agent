"""F7: an additive cart tool (put_quantity: article, count_needed, verb_type plus/minus, as in the qualifying store).
The model added the right listing twice (2 units, 1 asked). v8's line check sets the count itself (fix_counts);
v10's basket check runs first, cannot mend an additive tool, and holds. Usage: python3 -I additive_qty.py 8|10"""
import json, runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
LIB = runpy.run_path(ROOT + '/forks/fork_2/checks/finish.py', run_name='lib')
L = LIB['listing']
v = sys.argv[1]
m, client = LIB['load'](f'{ROOT}/forks/fork_2/agent_v{v}.py')
TOOLS = [('search_items', {'query': {'type': 'string'}}, ['query']), ('open_item', {'item_id': {'type': 'string'}}, ['item_id']),
         ('put_quantity', {'article': {'type': 'string'}, 'count_needed': {'type': 'integer', 'minimum': 1}, 'verb_type': {'type': 'string', 'enum': ['plus', 'minus']}}, ['article', 'count_needed', 'verb_type']),
         ('cart_show', {}, []), ('checkout', {}, []), ('end_without_buying', {'reason': {'type': 'string'}}, ['reason'])]
ROLES = {'search': 'search_items', 'open': 'open_item', 'offer': None, 'compare': None, 'cart': 'put_quantity', 'cart_view': 'cart_show', 'buy': 'checkout', 'refuse': 'end_without_buying', 'ask': None}
class Store:
    def __init__(self, listings): self.listings, self.cart, self.step, self.ended, self.log = listings, {}, 0, None, []
    def respond(self, body):
        a = body.get('action') or {}; name, args = a.get('name'), a.get('args') or {}
        self.step += 1; self.log.append((name, dict(args))); done = False
        if name == 'put_quantity':
            n = int(args.get('count_needed', 1)) * (1 if args.get('verb_type') == 'plus' else -1)
            self.cart[args['article']] = max(0, self.cart.get(args['article'], 0) + n)
            seen = {'id': args['article'], 'qty': self.cart[args['article']]}
        elif name == 'cart_show':
            seen = {'lines': [{'id': i, 'qty': q} for i, q in self.cart.items() if q]}
        elif name == 'checkout':
            seen, done, self.ended = {'fine': True}, True, ('bought', {i: q for i, q in self.cart.items() if q})
        elif name == 'end_without_buying':
            seen, done, self.ended = {'status': 'ended'}, True, ('declined', {})
        else:
            seen = {'results': []}
        return {'observation': seen, 'finished': done, 'step': self.step}
ls = [L('p-1', 'Hoodies', 3500, {'color': 'black', 'fit': 'regular'})]
store = Store({l['item_id']: l for l in ls}); client.handler = store.respond
tools = [{'type': 'function', 'function': {'name': n, 'description': n.replace('_', ' '), 'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in TOOLS]
ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': 30}, 'binding': {}}})
ep.no_credit = True; ep.roles = dict(ROLES)
ep.brief = {'roles': dict(ROLES), 'buy_args': {}, 'refuse_args': {'reason': 'Nothing fits.'}, 'pick': 'any', 'budget_scope': 'total', 'process': []}
ep.budget = 9000; ep.items = [m.Item('hoodie', 'Hoodies', 1, ['color: black'])]
ep.price_key, ep.stock_key = 'price', 'in_stock'
ep.absorb({'results': [{k: v for k, v in l.items() if k != 'attributes'} for l in ls]}); [ep.absorb(l) for l in ls]
def call(tool, args, cid):
    c = {'id': cid, 'function': {'name': tool, 'arguments': json.dumps(args)}}
    return ep.call_reply([c], 0, c, {})
print('add 1:', str(call('put_quantity', {'article': 'p-1', 'count_needed': 1, 'verb_type': 'plus'}, 'a1'))[:80])
print('add 1:', str(call('put_quantity', {'article': 'p-1', 'count_needed': 1, 'verb_type': 'plus'}, 'a2'))[:80])
for k in range(3):
    if ep.finished: break
    print(f'checkout {k}:', str(call('checkout', {}, f'b{k}'))[:150].replace('\n', ' '))
print(f'v{v}: ended={store.ended} store cart={store.cart} calls={[x for x in store.log if x[0] == "put_quantity"]}')
