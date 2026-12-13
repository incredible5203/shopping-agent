"""Offline endgame fixtures (no model, no network), built on forks/fork_2/checks/finish.py's harness.

F-A  The last-step refused checkout after a code swap at checkout (race-52 t-2a1f5b1683 / t-d2d6d53579 shape, and
     the v14 run69 basket-2 trace): one item, cheapest-pick rule, per-line cart tool, 50 steps, 44 used. The cart holds
     the model's pick A (760). B (569) is cheaper and its record states the requirement by key. The model sends the
     checkout. Then, as in 15 of the 27 local pick_swap moves, the scripted model puts its own pick back (two cart
     writes) and views the cart, and sends the checkout again. The store refuses the first executed checkout with a
     relaxation note (as in w-b8a5/w-0a1d at the end). Reported: steps used by the code, steps left when the first
     executed checkout runs, and after its refusal.
F-B  The emptied-cart commit (race-52 t-427b025a79 shape): one item, whole-cart tool (FullPicks list) and one end tool
     with a mode (commit | no_order), 46 steps, 42 used. The scripted model carts X (43), empties the cart (44), sends
     the decline (45), which the store refuses with a relaxation note, then commits (46). Reported: what the agent's
     code does on each call (runs it, holds it with no step, or adds its own steps), and whether a commit on an
     empty cart is let through.
F-C  F-B's decline sent at step 43 with X still in the cart (no emptying): what the code does on a decline with a
     cart line that no record contradicts, and how many steps are left after the refused decline.

The model is never called: the episode runs as if model credit were gone (ep.no_credit = True), so every model
consult the code makes (audits, gates, judges) returns nothing, as in finish.py.
Usage: python3 -I -B endgame_fixtures.py AGENT_PATH [AGENT_PATH ...]
"""
import sys
sys.dont_write_bytecode = True
import json
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
import finish as H  # noqa: E402  (the repo's harness; imported read-only, no bytecode written)


class StoreA(H.Store):
    """Per-line cart; the first executed checkout is refused with a relaxation note."""
    def respond(self, body):
        action = body.get('action') or {}
        name = action.get('name')
        if name == 'checkout' and self.refusals:
            self.step += 1
            self.calls.append(name)
            self.refusals -= 1
            return {'observation': {'status': 'not placed', 'note': "I'll let go of style after all, so don't mind it."}, 'finished': False, 'step': self.step}
        return super().respond(body)


TOOLS_B = [
    ('search_items', {'query': {'type': 'string'}}, ['query']),
    ('open_item', {'item_id': {'type': 'string'}}, ['item_id']),
    ('hold', {'FullPicks': {'type': 'array', 'items': {'type': 'object', 'properties': {'ChosenListingId': {'type': 'string'}, 'QtyWanted': {'type': 'integer', 'minimum': 1}}, 'required': ['ChosenListingId', 'QtyWanted']}}}, ['FullPicks']),
    ('wrap', {'LookupUsing': {'type': 'string', 'enum': ['commit', 'no_order']}, 'Details': {'type': 'string'}}, ['LookupUsing', 'Details']),
    ('message_customer', {'text': {'type': 'string'}}, ['text']),
]
ROLES_B = {'search': 'search_items', 'open': 'open_item', 'offer': None, 'compare': None, 'cart': 'hold',
           'cart_view': None, 'buy': 'wrap', 'refuse': 'wrap', 'ask': 'message_customer'}


class StoreB:
    """Whole-cart tool; the first end call (either mode) is refused with a relaxation note; a commit on an empty
    cart returns error E49 and ends nothing."""
    def __init__(self, listings):
        self.listings = listings; self.cart = {}; self.step = 0; self.refusals = 1; self.ended = None; self.calls = []

    def respond(self, body):
        action = body.get('action') or {}
        name, args = action.get('name'), action.get('args') or {}
        self.step += 1
        self.calls.append((self.step, name, json.dumps(args)[:90]))
        done = False
        if name == 'hold':
            self.cart = {p['ChosenListingId']: int(p['QtyWanted']) for p in args.get('FullPicks') or []}
            seen = {'was_fine': True}
        elif name == 'open_item':
            seen = self.listings.get(args.get('item_id'), {'error': 'no such item'})
        elif name == 'wrap':
            if self.refusals:
                self.refusals -= 1
                seen = {'observation': {'was_fine': True}, 'refusal': ['Leave color off the list of conditions now.']}
            elif args.get('LookupUsing') == 'commit' and not self.cart:
                seen = {'call_issue': 'E49'}
            elif args.get('LookupUsing') == 'commit':
                seen, done, self.ended = {'was_fine': True}, True, ('bought', dict(self.cart))
            else:
                seen, done, self.ended = {'was_fine': True}, True, ('declined', {})
        else:
            seen = {'results': []}
        return {'observation': seen, 'finished': done, 'step': self.step}


def episode_b(m, client, listings, items, steps):
    store = StoreB({l['item_id']: l for l in listings})
    client.handler = store.respond
    tools = [{'type': 'function', 'function': {'name': n, 'description': n, 'parameters': {'type': 'object', 'properties': p, 'required': r}}} for n, p, r in TOOLS_B]
    ep = m.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': tools, 'max_steps': steps}, 'binding': {}}})
    ep.no_credit = True
    ep.roles = dict(ROLES_B)
    ep.brief = {'roles': dict(ROLES_B), 'buy_args': {'LookupUsing': 'commit'}, 'refuse_args': {'LookupUsing': 'no_order'},
                'pick': 'any', 'budget_scope': 'total', 'process': [], 'quiet_decline': True}
    ep.budget = 2000
    ep.items = [m.Item(name, shelf, qty, list(musts)) for name, shelf, qty, musts in items]
    ep.price_key, ep.stock_key = 'price', 'in_stock'
    ep.absorb({'results': [{k: v for k, v in l.items() if k != 'attributes'} for l in listings]})
    for l in listings:
        ep.absorb(l)
    return ep, store


def model_call(ep, n, name, args):
    call = {'id': f'c{n}', 'function': {'name': name, 'arguments': json.dumps(args)}}
    before = ep.step
    try:
        reply = ep.call_reply([call], 0, call, {})
    except Exception as exc:  # noqa: BLE001
        reply = f'EXCEPTION {type(exc).__name__}: {exc}'
    return before, ep.step, reply


def show(tag, before, after, reply, ep):
    print(f'    {tag:34} steps {before:>3} -> {after:>3} (left {ep.left():>2}) | {str(reply)[:230]!r}')


def fixture_a(path):
    m, client = H.load(path)
    A = H.listing('p-a00001', 'Planters', 760, {'material': 'stoneware', 'color': 'white', 'style': 'hanging'})
    B = H.listing('p-b00001', 'Planters', 569, {'material': 'stoneware', 'color': 'pink', 'style': 'tabletop'})
    ep, store = H.episode(m, client, [A, B], [('hanging planter', 'Planters', 1, ['material: stoneware'])], budget=2000, pick='cheapest', steps=50, cart=[('p-a00001', 1)])
    store.__class__ = StoreA
    store.refusals = 1
    client.handler = store.respond
    store.step = 44
    ep.env.step = 44
    ep.brief['pick'] = 'cheapest'
    print('  F-A', path.split('/')[-1], '| has pick_swap:', hasattr(ep, 'pick_swap'), '| item pick:', ep.item_pick(1) if hasattr(ep, 'item_pick') else ep.brief.get('pick'), '| tail', ep.tail())
    n = 0
    first_exec = None
    for script in [('checkout', {}), ('revert', None), ('checkout', {}), ('checkout', {})]:
        n += 1
        if script[0] == 'revert':
            if 'p-a00001' in ep.cart_ids() and len(ep.cart_ids()) == 1:
                print('    (no code swap happened: the scripted model has nothing to revert)')
                continue
            for name, args in (('cart_set', {'item_id': 'p-b00001', 'quantity': 0}), ('cart_set', {'item_id': 'p-a00001', 'quantity': 1}), ('cart_show', {})):
                b, a, r = model_call(ep, n, name, args); show('model ' + name + ' ' + json.dumps(args)[:40], b, a, r, ep); n += 1
            continue
        b, a, r = model_call(ep, n, *script)
        show('model checkout', b, a, r, ep)
        if a > b and first_exec is None and store.calls and store.calls[-1] == 'checkout':
            first_exec = (a, ep.left())
        if ep.finished or ep.left() <= 0:
            break
    print('    store calls after step 44:', store.calls[-8:], '| ended:', store.ended)
    print('    first executed checkout at step', first_exec[0] if first_exec else None, '| steps left after it:', first_exec[1] if first_exec else None)
    print('    trace kinds:', [t.get('kind') for t in ep.trace if t.get('kind') in ('pick_swap', 'silent_search', 'swap_refused', 'proven_order', 'forced_buy', 'refusal_stands')])


def fixture_b(path, empty_first=True):
    m, client = H.load(path)
    X = H.listing('p-x00001', 'Christmas Decoration', 110, {'color': 'red', 'pack size': '10 pieces'})
    Y = H.listing('p-y00001', 'Christmas Decoration', 300, {'color': 'blue', 'pack size': '12 pieces'})
    ep, store = episode_b(m, client, [X, Y], [('christmas decoration', 'Christmas Decoration', 1, ['color: blue', 'pack size: 500 pieces'])], 46)
    store.step = 42
    ep.env.step = 42
    tag = 'F-B' if empty_first else 'F-C'
    print(f'  {tag}', path.split('/')[-1], '| has sound_end:', hasattr(ep, 'sound_end'), '| has order_proven:', hasattr(ep, 'order_proven'))
    script = [('hold', {'FullPicks': [{'ChosenListingId': 'p-x00001', 'QtyWanted': 1}]})]
    if empty_first:
        script.append(('hold', {'FullPicks': []}))
    script += [('wrap', {'LookupUsing': 'no_order', 'Details': 'Nothing fits.'}), ('wrap', {'LookupUsing': 'commit', 'Details': 'p-x00001'}), ('wrap', {'LookupUsing': 'commit', 'Details': 'p-x00001'})]
    for n, (name, args) in enumerate(script, 1):
        if ep.finished or ep.left() <= 0:
            break
        b, a, r = model_call(ep, n, name, args)
        show(f'model {name} {json.dumps(args)[:44]}', b, a, r, ep)
    print('    store calls after step 42:', store.calls, '| ended:', store.ended, '| cart:', store.cart)
    print('    trace kinds:', [t.get('kind') for t in ep.trace if t.get('kind') in ('decline_proven_basket', 'decline_bought', 'proven_order', 'proven_order_no_room', 'late_decline_held', 'forced_buy', 'forced_refuse', 'review_unproven', 'refusal_stands', 'decline_filled')])


if __name__ == '__main__':
  for p in sys.argv[1:]:
    print('=' * 110)
    print(p)
    for f in (fixture_a, fixture_b, lambda q: fixture_b(q, False)):
        try:
            f(p)
        except Exception as exc:  # noqa: BLE001
            import traceback
            print('  FIXTURE ERROR', type(exc).__name__, str(exc)[:300])
            traceback.print_exc(limit=3)
