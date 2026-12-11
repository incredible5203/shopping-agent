import runpy, sys, json
LIB = runpy.run_path('' + __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', '..', '..', 'forks', 'fork_2', 'checks', 'finish.py') + '', run_name='lib')
AGENT = sys.argv[1] if len(sys.argv) > 1 else '/work/_tensor/oro/private/oro/forks/fork_2/agent_v4.py'
m, client = LIB['load'](AGENT)
L = LIB['listing']

class MsgStore(LIB['Store']):
    def __init__(self, listings, reply='Yes, go ahead.', add_fail=()):
        super().__init__(listings)
        self.reply = reply
        self.add_fail = set(add_fail)
    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        if name == 'message_customer':
            self.step += 1; self.calls.append((name, args.get('text')))
            return {'observation': {'reply': self.reply}, 'finished': False, 'step': self.step}
        if name == 'cart_set' and args.get('item_id') in self.add_fail and int(args.get('quantity', 1)) > 0:
            self.step += 1; self.calls.append((name, dict(args)))
            return {'observation': {'error': 'Out of stock: this item cannot be added to the cart.'}, 'finished': False, 'step': self.step}
        r = super().respond(body)
        self.calls[-1] = (name, dict(args))
        return r

def episode(listings, items, budget=None, scope='total', pick='any', steps=40, cart=(), process=(), reply='Yes, go ahead.', add_fail=()):
    ep, store = LIB['episode'](m, client, listings, items, budget=budget, scope=scope, pick=pick, steps=steps)
    s2 = MsgStore(store.listings, reply, add_fail)
    client.handler = s2.respond
    ep.process = [dict(p) for p in process]
    ep.brief['process'] = list(process)
    if cart:
        ep.set_cart(dict(cart), 0)
    return ep, s2

def call(ep, tool, args):
    c = {'id': 'c1', 'function': {'name': tool, 'arguments': json.dumps(args)}}
    return ep.call_reply([c], 0, c, {})

def kinds(ep, pre=('pick_swap','silent_search','proven_order','proven_order_no_room','code_gate','gate','forced_refuse','forced_buy')):
    return [e for e in ep.trace if isinstance(e, dict) and e.get('kind') in pre]
