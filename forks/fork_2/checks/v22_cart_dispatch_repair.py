"""Shared and separate checkout tools at all six v22 purchase sites.

Run with python3 -I -B forks/fork_2/checks/v22_cart_dispatch_repair.py AGENT.
Only the local I9 transport is installed. Each route is exercised directly
with its real arguments. Entries blocked before Runtime.act are distinguished
from a completed checkout attempt and from the explicit fallback decline.
"""
import argparse
import ast
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
BASE = runpy.run_path(str(HERE / 'v22_checkout.py'))
STORE = BASE['FIXTURE']
BLUE = BASE['BLUE']
ROUTES = ('carry_out', 'finish', 'order_proven', 'carry_plan', 'swap_checkout', 'bare_finish')


def source_boundary(path):
    tree = ast.parse(path.read_text())
    methods = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
    targets = {fn.name for fn in methods for node in ast.walk(fn) if isinstance(node, ast.Call)
               and ast.unparse(node.func) == 'self.env.call'}
    assert targets == {'act'}, targets
    sites = {fn.name for fn in methods if fn.name in ROUTES for node in ast.walk(fn)
             if isinstance(node, ast.Call) and ast.unparse(node.func) == 'self.act'}
    assert sites == set(ROUTES), sites


def configure(agent, shared, remaining, events=()):
    store = STORE['Store'](BASE['LIB']['CARDS'], events=events, budget_holds=False, refusal_shape='race')
    ep = STORE['episode'](*agent, store, BASE['ITEM'], budget=2000, cart=[(BLUE, 1)], steps=remaining + 1)
    ep.request = BASE['BRIEF']
    ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': ep.request}]
    assert ep.left() == remaining and store.cart == {BLUE: 1} and store.cart_state()['total'] == 1500
    if shared:
        ep.tools = [tool for tool in ep.tools if tool['function']['name'] not in ('checkout', 'end_without_buying')]
        ep.schemas['finish_order'] = {
            'type': 'object', 'properties': {'choice': {'type': 'string', 'enum': ['order', 'no_order']}},
            'required': ['choice']}
        ep.tools.append({'type': 'function', 'function': {
            'name': 'finish_order', 'description': 'Place or decline a purchase.',
            'parameters': ep.schemas['finish_order']}})
        ep.roles['buy'] = ep.roles['refuse'] = 'finish_order'
        ep.brief.update(roles=ep.roles, buy_args={'choice': 'order'}, refuse_args={'choice': 'no_order'})

    sent, attempted, guards = [], [], []
    respond, act, hold = store.respond, ep.act, ep.purchase_hold

    def transport(body):
        name = body['action']['name']
        args = body['action']['args']
        if name == 'finish_order':
            assert shared and args in ({'choice': 'order'}, {'choice': 'no_order'}), args
            name = 'checkout' if args['choice'] == 'order' else 'end_without_buying'
            body = {**body, 'action': {'name': name, 'args': {}}}
        else:
            assert not (shared and name in ('checkout', 'end_without_buying'))
        sent.append((name, args, ep.left()))
        return respond(body)

    def intercept(name, args):
        attempted.append((sys._getframe(1).f_code.co_name, ep.ending_action(name, args), ep.left()))
        return act(name, args)

    def guard():
        guards.append(ep.left())
        return hold()

    store.respond, ep.act, ep.purchase_hold = transport, intercept, guard
    return ep, store, sent, attempted, guards


def call(ep, index=0, purchase=True):
    return {'id': f'call-{index}', 'type': 'function', 'function': {
        'name': ep.roles['buy' if purchase else 'refuse'],
        'arguments': json.dumps(ep.brief['buy_args' if purchase else 'refuse_args'])}}


def dispatch(ep, route):
    buy = ep.roles['buy']
    if route == 'carry_out':
        ep.carry_out([call(ep)], 0, buy, dict(ep.brief['buy_args']), ep.cart_mark(), '', True, None, False, set())
    elif route == 'finish':
        ep.finish()
    elif route == 'order_proven':
        ep.order_proven('finish')
    elif route == 'carry_plan':
        ep.carry_plan({BLUE: 1}, [], ep.roles['cart'], buy, [])
    elif route == 'swap_checkout':
        ep.swap_checkout(buy, BASE['CHEAP'], BLUE, [], [])
    elif route == 'bare_finish':
        ep.bare_finish()
    else:
        raise AssertionError(route)


def route_case(agent, shared, route, remaining, mode):
    ep, store, sent, attempted, guards = configure(agent, shared, remaining)
    if mode == 'denied':
        ep.refused_baskets[ep.basket_sig()] = 'No, do not place this order.'
    if mode == 'over':
        ep.take_note(['My new total budget is 1200.'])
    if mode == 'fault':
        def fault():
            guards.append(ep.left())
            raise RuntimeError('scripted checkout guard fault')
        ep.purchase_hold = fault
    dispatch(ep, route)
    if not ep.finished and ep.left() > 0:
        ep.decline_now(ep.roles['refuse'])
    attempts = [item for item in attempted if item[1] == 'purchase']
    assert len(attempts) == len(guards), (guards, attempted)
    if mode in ('valid', 'fault'):
        assert attempts and attempts[0] == (route, 'purchase', remaining), (attempts, sent, ep.trace[-3:])
    if mode == 'fault':
        assert any(e['kind'] == 'checkout_blocked' and 'RuntimeError' in e['why'] for e in ep.trace)
    valid = mode == 'valid'
    assert store.ended == (('bought', {BLUE: 1}) if valid else ('declined', {})), (store.ended, sent, attempted)
    assert store.calls == (['checkout 1500'] if valid else ['end_without_buying']), (store.calls, attempted)
    assert len(sent) == 1 and sent[0][2] == remaining and ep.left() == remaining - 1
    assert not store.messages and ep.finished and ep.buys == int(valid)


def refused_case(agent, shared, route, remaining, event):
    ep, store, sent, attempted, guards = configure(agent, shared, remaining, [event])
    dispatch(ep, route)
    if not ep.finished and ep.left() > 0:
        ep.bare_finish()
    expected = [f'checkout 1500 refused ({event[0]})']
    if remaining == 2:
        expected.append('end_without_buying')
    assert store.calls == expected and not store.messages, store.calls
    assert attempted[0] == (route, 'purchase', remaining), attempted
    assert guards == [step for _, action, step in attempted if action == 'purchase'], (guards, attempted)
    assert sum(e['kind'] == 'checkout_refused' for e in ep.trace) == 1
    assert ep.left() == 0 and ep.buys == 1 and len(sent) == remaining
    # A store refusal on the final step ends the budget. It is not a decline.
    assert store.ended == (('declined', {}) if remaining == 2 else None), store.ended


def mutation_case(agent, shared, route, mode):
    ep, store, sent, attempted, guards = configure(agent, shared, 4)
    other = BASE['CHEAP']
    row = BASE['LIB']['listing'](other, 'Cardigans', 900, {'color': 'blue', 'material': 'wool'})
    store.listings[other] = row
    ep.absorb(row)
    lines = {other: 1}
    calls = ep.cart_calls(lines, [BLUE])
    assert len(calls) == 2, calls
    ep.judged_check = lambda *args: {'ok': True}
    ep.judges = lambda *args: ['local']
    ep.check_cart([other])
    assert ep.review_verdict([other])
    if mode in ('first', 'both', 'wrapped'):
        store.refuse_writes.append((BLUE, 'any'))
    if mode in ('second', 'both'):
        store.refuse_writes.append((other, 'any'))
    respond = store.respond

    def change_reply(body):
        reply = respond(body)
        if body['action']['name'] == 'cart_set':
            if mode == 'wrapped' and 'error' in reply['observation']:
                reply['observation'] = {'result': {'was_applied': False}}
            if mode == 'different' and body['action']['args']['item_id'] == other:
                # The write returned a receipt, but it contains the old affordable item.
                store.cart = {BLUE: 1}
                reply['observation'] = store.cart_state()
        return reply

    store.respond = change_reply
    if route == 'carry_plan':
        ep.carry_plan(lines, calls, ep.roles['cart'], ep.roles['buy'], [BLUE])
    else:
        ep.late_swap([BLUE], {BLUE: other})
    expected = [f'{BLUE}=0', f'{other}=1']
    if mode == 'different':
        # A conflicting receipt may trigger a single reconciliation read.
        assert not store.ended and store.calls in (expected, expected + ['cart_show']), store.calls
        assert len(guards) <= 1 and ep.left() >= 1
        return
    if mode == 'success':
        expected.append('checkout 900')
        assert STORE['outcome'](ep, store)['bought'] == lines, store.ended
        assert guards == [2] and attempted[-1] == (route, 'purchase', 2)
    else:
        if mode in ('first', 'both', 'wrapped'):
            expected = [expected[0] + ' refused']
        elif mode == 'second':
            expected[-1] += ' refused'
        assert not guards and not store.ended, (store.calls, guards, store.ended)
    assert store.calls == expected and len(sent) == len(expected), (store.calls, expected)


def batch_case(agent, shared, mode):
    ep, store, sent, attempted, guards = configure(agent, shared, 5)
    if mode == 'refused-write':
        store.refuse_writes = [(BLUE, 'any')]
        write = {'id': 'mutation', 'type': 'function', 'function': {
            'name': ep.roles['cart'], 'arguments': json.dumps({'item_id': BLUE, 'quantity': 0})}}
        answer = ep.run_calls([write, call(ep)])
        assert store.calls == [f'{BLUE}=0 refused'] and len(sent) == 1 and not guards
        assert 'Not run' in answer[-1][1] and ep.left() == 4 and not ep.finished, answer
        return
    if mode == 'denied':
        ep.refused_baskets[ep.basket_sig()] = 'No, do not place this order.'
        ep.run_calls([call(ep)])
        assert not store.calls and not sent and guards == [5]
        ep.run_calls([call(ep, 1, False)])
        assert store.ended == ('declined', {}) and store.calls == ['end_without_buying'], store.calls
        return
    answer = ep.run_calls([call(ep), call(ep, 1)])
    assert len(answer) == 2 and all('on its own' in msg for _, msg in answer), answer
    assert not sent and not attempted and not guards and ep.left() == 5
    ep.run_calls([call(ep, 2)])
    assert store.ended == ('bought', {BLUE: 1}) and store.calls == ['checkout 1500'], store.calls
    assert attempted == [('carry_out', 'purchase', 5)] and guards == [5], attempted


def emergency_case(agent, shared):
    ep, store, sent, attempted, _ = configure(agent, shared, 1)

    def crash():
        raise RuntimeError('scripted failure')

    ep.run = ep.finish = ep.purchase_hold = crash
    module = agent[0]
    old = module.Loom
    module.Loom = lambda _: ep
    try:
        trace = module.agent_main({})
    finally:
        module.Loom = old
    assert sum(e['kind'] == 'crash' for e in trace) == 2
    assert attempted == [('bare_finish', 'purchase', 1), ('bare_finish', 'decline', 1)], attempted
    assert store.calls == ['end_without_buying'] and store.ended == ('declined', {}) and len(sent) == 1


def ambiguous_case(agent):
    ep, store, sent, _, guards = configure(agent, True, 1)
    assert ep.act(ep.roles['buy'], {}) is None and not sent and not guards
    assert ep.trace[-1]['kind'] == 'checkout_blocked' and ep.left() == 1
    ep.decline_now(ep.roles['refuse'])
    assert store.ended == ('declined', {}) and store.calls == ['end_without_buying'], store.calls


def read_call(ep):
    return {'id': 'read', 'type': 'function', 'function': {
        'name': ep.roles['cart_view'], 'arguments': '{}'}}


def delayed_case(agent, shared, route, event, amount):
    ep, store, sent, attempted, guards = configure(agent, shared, 6, [event])
    # Enter the real tool chooser, then read the basket on a separate turn.
    ep.run_calls([call(ep)])
    refused = f'checkout 1500 refused ({event[0]})'
    assert store.calls[-1] == refused and not ep.finished and ep.buys == 1, store.calls
    ep.run_calls([read_call(ep)])
    assert store.calls[-1] == 'cart_show' and ep.buys == 1, store.calls
    dispatch(ep, route)
    if not ep.finished:
        ep.decline_now(ep.roles['refuse'])
    paid = [c for c in store.calls if c.startswith('checkout')]
    assert paid == [refused] + ([f'checkout {amount}'] if amount else []), store.calls
    assert store.ended == (('bought', {BLUE: 1}) if amount else ('declined', {})), store.ended
    assert ep.left() >= 0 and not store.messages and len(sent) <= 6
    assert guards == [left for _, action, left in attempted if action == 'purchase']
    if amount:
        assert attempted[-1][:2] == (route, 'purchase'), attempted


def chooser_case(agent, shared, entry, remaining, mode):
    ep, store, sent, attempted, guards = configure(agent, shared, remaining)
    if shared:
        ep.brief.update(buy_args={}, refuse_args={})
        original = ep.ask

        def scripted(key, prompt):
            assert key == 'brief.ends' and 'finish_order' in prompt
            return {'buy_args': {'choice': 'order'}, 'refuse_args': {'choice': 'no_order'}}

        ep.ask = scripted
        ep.split_ends(ep.brief)
        ep.ask = original
    if mode == 'denied':
        ep.refused_baskets[ep.basket_sig()] = 'No, do not place this order.'
    if mode == 'over':
        ep.take_note(['My new total budget is 1200.'])
    if entry == 'finish':
        ep.end_episode()
    else:
        # A model's no-order suggestion takes the proven-cart route.
        ep.run_calls([call(ep, purchase=entry == 'carry_out')])
        if not ep.finished:
            assert mode != 'valid' and not sent
            ep.end_episode()
    valid = mode == 'valid'
    assert store.ended == (('bought', {BLUE: 1}) if valid else ('declined', {})), store.ended
    assert len(sent) == 1 and ep.left() == remaining - 1 and not store.messages, store.calls
    assert guards == [left for _, action, left in attempted if action == 'purchase']
    if valid:
        assert attempted == [(entry, 'purchase', remaining)] and guards == [remaining], attempted


def batch_delay_case(agent, shared):
    ep, store, sent, _, guards = configure(agent, shared, 6)
    store.refuse_writes = [(BLUE, 1)]
    remove, restore = [{'id': f'change-{n}', 'type': 'function', 'function': {
        'name': ep.roles['cart'], 'arguments': json.dumps({'item_id': BLUE, 'quantity': n})}}
        for n in (0, 1)]
    answer = ep.run_calls([remove, read_call(ep), restore, call(ep)])
    assert len(answer) == 4 and all('Not run' in msg for _, msg in answer[2:]), answer
    assert store.calls == [f'{BLUE}=0 refused', 'cart_show'] and not guards, store.calls
    assert len(sent) == 2 and not ep.finished and ep.left() == 4
    # The refused removal left the current, now reread, basket intact.
    ep.run_calls([call(ep, 1)])
    assert store.ended == ('bought', {BLUE: 1}) and guards == [4], store.calls


def cases(path):
    yield source_boundary, (path,)
    yield ambiguous_case, ()
    for shared in (False, True):
        for route in ROUTES:
            for remaining in (1, 2):
                for mode in ('valid', 'denied', 'over', 'fault'):
                    yield route_case, (shared, route, remaining, mode)
                for event in (('budget', 1200), ('stock', BLUE), ('price', BLUE, 2200)):
                    yield refused_case, (shared, route, remaining, event)
            for event, amount in ((('budget', 1200), None), (('budget', 1800), 1500),
                                  (('price', BLUE, 2200), None), (('price', BLUE, 1700), 1700),
                                  (('stock', BLUE), None)):
                yield delayed_case, (shared, route, event, amount)
        for entry in ('finish', 'carry_out', 'order_proven'):
            for remaining in (1, 2):
                for mode in ('valid', 'denied', 'over'):
                    yield chooser_case, (shared, entry, remaining, mode)
        yield batch_delay_case, (shared,)
        for route in ('carry_plan', 'swap_checkout'):
            for mode in ('first', 'second', 'both', 'wrapped', 'different', 'success'):
                yield mutation_case, (shared, route, mode)
        for mode in ('refused-write', 'denied', 'double'):
            yield batch_case, (shared, mode)
        yield emergency_case, (shared,)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    path = parser.parse_args().agent.resolve()
    agent = STORE['load'](str(path))
    passed = total = 0
    for test, args in cases(path):
        total += 1
        try:
            if test is source_boundary:
                test(*args)
            else:
                test(agent, *args)
        except Exception as exc:
            print('FAIL', test.__name__, args, type(exc).__name__, str(exc))
        else:
            passed += 1
    print(f'{passed}/{total} dispatch checks passed')
    raise SystemExit(passed != total)


if __name__ == '__main__':
    main()
