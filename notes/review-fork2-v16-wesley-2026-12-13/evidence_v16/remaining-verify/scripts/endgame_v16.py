"""Endgame fixtures for v16 (no model, no network), on forks/fork_2/checks/finish.py's harness, read-only.

Each fixture puts the episode L steps before the step limit, has the scripted model send a finishing call, and lets
the store refuse the FIRST executed finishing call (either mode) with a relaxation note, as race 52's w-b8a5 and w-0a1d
did. It reports, per version and per L: the steps the code spent before the first executed finishing call, the steps
left after that call, and how the episode ended.

F-D  silent_hold's swap near the end (D3, fork-only). One item, pick 'any' (so no pick_swap), need 'color: pink'.
     The cart holds A (760), whose record states nothing for colour; B (900) states 'pink'. The model checks out; if
     the code swapped A for B, the scripted model puts A back (two writes and a cart view, as in 15 of 27 local
     pick_swap moves) and checks out again.
F-E  order_proven on the model's decline (fork-only). One item, need 'color: blue'. The cart is empty; B (900, blue)
     was read. The model sends end_without_buying.
F-F  sound_end on the model's decline (fork-only). One item, need 'color: blue'. The cart holds S (700), silent on
     colour (no record contradicts it). The model sends end_without_buying.
F-G  refusal_stands at the last step (fork-only). One item; an order-stage approval step; the shopper's approval
     reply held this exact basket earlier. The model checks out with L steps left.

The model is never called (ep.no_credit = True), so code-side model consults return nothing, as in finish.py.
Usage: python3 -I -B endgame_v16.py AGENT_PATH [AGENT_PATH ...]
"""
import sys
sys.dont_write_bytecode = True
import json
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/checks')
import finish as H  # noqa: E402

NOTE = {'status': 'not placed', 'note': "I'll let go of style after all, so don't mind it."}


class StoreN(H.Store):
    """Per-line cart; the first executed finishing call of either mode is refused with a relaxation note."""
    first_end = None

    def respond(self, body):
        action = body.get('action') or {}
        name = action.get('name')
        if name in ('checkout', 'end_without_buying') and self.refusals:
            self.step += 1
            self.calls.append(name)
            self.refusals -= 1
            self.first_end = (self.step, name)
            return {'observation': dict(NOTE), 'finished': False, 'step': self.step}
        if name in ('checkout', 'end_without_buying') and self.first_end is None:
            self.first_end = (self.step + 1, name)
        if name == 'checkout' and not any(n > 0 for n in self.cart.values()):
            self.step += 1
            self.calls.append(name)
            return {'observation': {'error': 'E49: the cart is empty'}, 'finished': False, 'step': self.step}
        return super().respond(body)


def model_call(ep, n, name, args):
    call = {'id': f'c{n}', 'function': {'name': name, 'arguments': json.dumps(args)}}
    before = ep.step
    try:
        reply = ep.call_reply([call], 0, call, {})
    except Exception as exc:  # noqa: BLE001
        reply = f'EXCEPTION {type(exc).__name__}: {exc}'
    return before, ep.step, reply


NO_D3 = set()


def setup(path, listings, items, pick, cart, left, steps=50):
    m, client = H.load(path.split('#')[0])
    ep, store = H.episode(m, client, listings, items, budget=2000, pick=pick, steps=steps, cart=cart)
    if path.endswith('#noD3') and hasattr(ep, 'silent_hold'):
        ep.silent_hold = lambda: ''   # the source's checkout path: buy_holds without the silent_hold call
    if path.endswith('#srcend'):
        if hasattr(ep, 'order_proven'):
            ep.order_proven = lambda why: False   # the source's decline path: no order_proven ...
        if hasattr(ep, 'sound_end'):
            ep.sound_end = lambda: ''             # ... and no sound_end; complete_cart (source + review filter) remains
    store.__class__ = StoreN
    store.refusals = 1
    store.first_end = None
    client.handler = store.respond
    store.step = steps - left
    ep.env.step = steps - left
    return m, ep, store


def kinds(ep):
    keep = ('silent_search', 'value_search', 'swap_refused', 'proven_order', 'proven_order_no_room', 'proven_order_held',
            'decline_proven_basket', 'decline_bought', 'forced_buy', 'rebuilt_buy', 'cart_rebuilt', 'refusal_stands',
            'late_decline_held', 'line_hold', 'fit_hold', 'surplus_dropped', 'forced_refuse', 'pick_swap')
    return [t.get('kind') for t in ep.trace if t.get('kind') in keep]


def report(tag, path, left, ep, store, log, verbose):
    fe = store.first_end
    after = (50 - fe[0]) if fe else None
    code_steps = (fe[0] - 1 - (50 - left)) if fe else None
    print(f"  {tag} {path.split('/')[-1]:14} L={left:>2} | first executed end: {fe[1] if fe else None} at step {fe[0] if fe else None} "
          f"(steps before it from L: {code_steps}) | left after it: {after} | ended: {store.ended[0] if store.ended else 'none'} | trace {kinds(ep)}")
    if verbose:
        for line in log:
            print('       ', line)


def run_script(ep, store, script, revert=None):
    log = []
    n = 0
    for name, args in script:
        if ep.finished or ep.left() <= 0:
            break
        n += 1
        b, a, r = model_call(ep, n, name, args)
        log.append(f'model {name} {json.dumps(args)[:40]}: {b}->{a} (left {ep.left()}) | {str(r)[:170]!r}')
        if revert and name == 'checkout' and not ep.finished:
            undo = revert(ep)
            for rn, ra in undo:
                if ep.finished or ep.left() <= 0:
                    break
                n += 1
                b, a, r = model_call(ep, n, rn, ra)
                log.append(f'model {rn} {json.dumps(ra)[:40]}: {b}->{a} (left {ep.left()}) | {str(r)[:120]!r}')
            revert = None
    return log


def fixture_d(path, left, verbose):
    A = H.listing('p-a00001', 'Planters', 760, {'material': 'stoneware', 'shape': 'round'})
    B = H.listing('p-b00001', 'Planters', 900, {'material': 'stoneware', 'color': 'pink'})
    m, ep, store = setup(path, [A, B], [('planter', 'Planters', 1, ['color: pink'])], 'any', [('p-a00001', 1)], left)

    def revert(ep):
        if 'p-b00001' in ep.cart_ids() and 'p-a00001' not in ep.cart_ids():
            return [('cart_set', {'item_id': 'p-b00001', 'quantity': 0}), ('cart_set', {'item_id': 'p-a00001', 'quantity': 1}), ('cart_show', {})]
        return []
    log = run_script(ep, store, [('checkout', {})] * 4, revert)
    report('F-D', path, left, ep, store, log, verbose)


def fixture_e(path, left, verbose):
    B = H.listing('p-b00001', 'Decorations', 900, {'color': 'blue', 'material': 'glass'})
    R = H.listing('p-r00001', 'Decorations', 300, {'color': 'red', 'material': 'glass'})
    m, ep, store = setup(path, [B, R], [('decoration', 'Decorations', 1, ['color: blue'])], 'any', [], left)
    log = run_script(ep, store, [('end_without_buying', {'reason': 'Nothing in the store fits the request.'})] * 2 + [('checkout', {})])
    report('F-E', path, left, ep, store, log, verbose)


def fixture_f(path, left, verbose):
    S = H.listing('p-s00001', 'Decorations', 700, {'material': 'glass', 'shape': 'round'})
    m, ep, store = setup(path, [S], [('decoration', 'Decorations', 1, ['color: blue'])], 'any', [('p-s00001', 1)], left)
    log = run_script(ep, store, [('end_without_buying', {'reason': 'Nothing in the store fits the request.'})] * 2 + [('checkout', {})])
    report('F-F', path, left, ep, store, log, verbose)


def fixture_g(path, left, verbose):
    A = H.listing('p-a00001', 'Planters', 760, {'material': 'stoneware', 'color': 'white'})
    m, ep, store = setup(path, [A], [('planter', 'Planters', 1, ['material: stoneware'])], 'any', [('p-a00001', 1)], left)
    ep.process = [{'when': 'order', 'messages': 1, 'text': 'ask the shopper to approve the basket before checkout'}]
    ep.msg_limit, ep.msg_used = 3, 3
    has = hasattr(ep, 'refused_baskets')
    if has:
        try:
            ep.refused_baskets[ep.basket_sig()] = 'Not that one, I would rather not.'
        except Exception as exc:  # noqa: BLE001
            print('   F-G setup error', exc)
    log = run_script(ep, store, [('checkout', {})] * 2 + [('end_without_buying', {'reason': 'Nothing in the store fits the request.'})])
    report('F-G' + ('' if has else '(no refusal memory)'), path, left, ep, store, log, verbose)


if __name__ == '__main__':
    verbose = '-v' in sys.argv
    paths = [p for p in sys.argv[1:] if p != '-v']
    only = [a[6:] for a in sys.argv if a.startswith('--only')]
    paths = [p for p in paths if not p.startswith('--only')]
    for fx, lefts in ((fixture_d, (12, 13, 14, 15, 16, 20)), (fixture_e, (2, 3, 4, 5, 6, 8)), (fixture_f, (2, 3, 4, 5, 6, 8)), (fixture_g, (1, 2, 3))):
        if only and fx.__name__ not in only[0].split(','):
            continue
        print('=' * 100)
        print(fx.__name__, fx.__doc__ or '')
        for p in paths:
            for left in lefts:
                try:
                    fx(p, left, verbose)
                except Exception as exc:  # noqa: BLE001
                    import traceback
                    print('  FIXTURE ERROR', p.split('/')[-1], left, type(exc).__name__, str(exc)[:300])
                    traceback.print_exc(limit=4)
