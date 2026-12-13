"""EV-7: two needs on one cart line. A ('fastening: slip-on') is stated under another key (closure) - v13 calls it
silent, v14 does not. B ('lining: fleece') is truly unstated. The store's search returns one listing. Call
silent_hold twice (two checkouts) at a room starting at tail+12+extra; record silent_search events per call."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
import finish as F
P = {'v13': '/work/_tensor/oro/private/oro/forks/fork_2/agent_v13.py', 'v14': '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'}
class S(F.Store):
    def respond(self, body):
        name = (body.get('action') or {}).get('name')
        if name == 'search_items':
            self.step += 1; self.calls.append(name)
            c = self.listings['p-c00003']
            return {'observation': {'results': [{k: v for k, v in c.items() if k != 'attributes'}]}, 'finished': False, 'step': self.step}
        return super().respond(body)
for extra in (0, 1, 3):
    for name in ('v13', 'v14'):
        m, client = F.load(P[name])
        a = F.listing('p-a00001', 'Shoes', 1000, {'closure': 'slip-on', 'color': 'black'})
        c = F.listing('p-c00003', 'Shoes', 1500, {'fastening': 'slip-on', 'color': 'red'})
        ep, store = F.episode(m, client, [a, c], [('shoes', 'Shoes', 1, ['fastening: slip-on', 'lining: fleece'])], steps=40, cart={'p-a00001': 1})
        s2 = S(store.listings); s2.cart = {'p-a00001': 1}; s2.step = store.step; client.handler = s2.respond
        target = ep.tail() + ep.limits.value_room + extra
        ep.max_steps = ep.step + target if hasattr(ep, 'max_steps') else None
        out = []
        for call in (1, 2):
            l0 = ep.left(); n0 = len(ep.trace)
            txt = ep.silent_hold()
            ev = [x['need'] for x in ep.trace[n0:] if x.get('kind') == 'silent_search']
            out.append((call, l0, ev, bool(txt)))
        print(f'extra={extra} {name}: tail={ep.tail()} ' + ' | '.join(f'call {c} left {l} searches {e} hold={h}' for c, l, e, h in out))
