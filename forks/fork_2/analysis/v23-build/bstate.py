"""Separate KE6 quote arithmetic, mandatory holds and one new local B choice branch.

Run from private/oro with the candidate path and the KE6-v22-corrected-s1 directory.
Historical store reconstruction is never attributed to the candidate. The branch
prescribes five other items and a read schedule. It does not evaluate planning.
"""
import copy
import hashlib
import json
import os
import runpy
import sys
from pathlib import Path

os.environ['REPLICA_SHOPPER_SEED'] = '1'
source, run = [Path(s).resolve() for s in sys.argv[1:]]
fork = next(p for p in (Path(__file__).resolve().parents[2], Path('forks/fork_2')) if (p/'checks/v22_recorded_quotes.py').exists())
lib = runpy.run_path(str(fork/'checks/v22_recorded_quotes.py'))
F = lib['FIXTURE']
module, client = F['load'](str(source))
digest = hashlib.sha256(source.read_bytes()).hexdigest()
assert json.loads((run/'summary.json').read_text())['artifacts']['X0'] == ['forks/fork_2/agent.py', lib['PAID_SHA']]


def log(**fields):
    print(json.dumps(dict(candidate_sha=digest, **fields), sort_keys=True), flush=True)


def restore(stop):
    world = lib['ReplicaBasket'](tasks, variants=saved['variants'])
    for step, action in enumerate(saved['calls'][:stop], 1):
        world.respond({'step': step, 'action': copy.deepcopy(action)})
    assert world.calls == saved['calls'][:stop]
    assert world.canonical_calls == saved['canonical_calls'][:stop]
    assert world.canonical_observations == saved['canonical_observations'][:stop]
    assert not world.orders and not world.finished
    F['install'](client, world)
    ep = module.Loom(world.episode())
    ep.no_credit, ep.request = True, world.query
    ep.ask_brief = lambda: copy.deepcopy(brief)
    ep.read_request()
    ep.price_key = 'price' if world.contract_style == 'A' else 'list_price'
    ep.stock_key = 'in_stock'
    for call, obs in zip(world.calls, world.observations, strict=True):
        if call['name'] not in (ep.roles.get('buy'), ep.roles.get('refuse'), ep.roles.get('ask')):
            ep.absorb(ep.unspelled(call['name'], obs))
    ep.env.step, ep.msg_used = stop, len(world.messages)
    ep.cart_lines = {row['id']: row['qty'] for row in world.trolley if row['qty'] > 0}
    if ep.cart_lines:
        ep.cart_at = stop
    return ep, world


for task, points in lib['PRICE_POINTS'].items():
    path, = (run/'worlds').glob(f'X0-{task}+*.json')
    saved = json.loads(path.read_text())
    events = json.loads((run/'events'/path.name).read_text())
    brief = next(row['brief'] for row in events if row['kind'] == 'brief')
    tasks = [p['task'] for p in saved['parts']]
    for stop, amount in points:
        ep, world = restore(stop)
        cart = ep.cart_lines.copy()
        name = world.calls[-1]['name']
        assert name == ep.roles['cart']
        seen = ep.unspelled(name, world.observations[-1])
        rows, (total, unit), _ = ep.quote_lines(name, module._cart_response(seen), cart, True)
        assert len(rows) == 6 and set(rows) == set(cart) and set(cart.values()) == {1}
        assert total == amount
        ep.checkout_observed(name, seen)
        assert ep.payable_amount(cart)[0] == amount and not ep.checkout_quote_pending
        hold = None
        if world.contract_style == 'B':
            assert ep.choice_due() and not ep.chosen and world.hearing(3)['heard'] == 0
            hold = ep.purchase_hold()
            assert hold == 'the basket needs the shopper choice'
            assert ep.act(ep.roles['buy'], ep.brief['buy_args']) is None and ep.checkout_blocked == hold
        assert ep.step == len(world.calls) == stop and not world.orders and not ep.model_rows
        log(case='archival quote only', style=world.contract_style, step=stop, total=total,
            lines=len(rows), tested_hold=hold, messages=len(world.messages), new_calls=0, orders=0)
    if world.contract_style != 'B':
        continue
    ep, world = restore(24)
    assert not world.trolley and not world.messages and ep.choice_due()
    old = saved['canonical_calls'][29]['args']['article']
    assert old in ep.proven_candidates(4)
    assert ep.offer_choices() and ep.step == 25 and world.routed == [tasks[3]]
    assert world.hearing(3)['heard'] == 1 and ep.items[3].told == ['pack type: single']
    pool = ep.proven_candidates(4)
    chosen = pool[0]
    assert old not in pool and ep.choice_conflict([old]) and not ep.choice_conflict([chosen])
    assert ep.need_holds(chosen, ep.items[3].told[0], True)
    attempt = saved['calls'][29]
    assert ep.act(attempt['name'], attempt['args']) is None and len(world.calls) == 25 and not world.trolley
    log(case='fresh choice', question=world.messages[0], requirement=ep.items[3].told,
        old=old, replacement=chosen, price=ep.price_of(chosen), old_write_dispatched=False)

    def substitute(value):
        if isinstance(value, list):
            return [substitute(v) for v in value]
        if isinstance(value, dict):
            return {k: substitute(v) for k, v in value.items()}
        return chosen if value == old else value

    for idx, action in enumerate(saved['calls'][27:59], 28):
        name, args = action['name'], substitute(action['args'])
        reply = ep.act(name, args)
        assert reply is not None, (idx, ep.step, ep.checkout_blocked, ep.cart_lines)
        seen = reply['observation']
        ep.absorb(seen)
        if name == ep.roles['cart']:
            ep.note_cart(name, args, seen)
        if idx == 43:
            assert not world.orders and not world.finished and ep.buys == 1
    cart = {row['id']: row['qty'] for row in world.trolley if row['qty'] > 0}
    assert chosen in cart and old not in cart and len(cart) == 6 and cart == ep.cart_lines
    assert len(world.messages) == 1 and not ep.purchase_hold() and not ep.model_rows
    assert not any(ep.checkout_pending.get(i) for i in cart)
    quote = [q for q in ep.trace if q['kind'] == 'checkout_quote' and q.get('verified')][-1]
    total, unit = ep.payable_amount(cart)
    assert quote['step'] == ep.step == 57 and quote['total'] == total and quote['basket'] == cart
    assert ep.act(ep.roles['buy'], ep.brief['buy_args']) and len(world.orders) == 1
    order, = world.orders
    assert len(order['lines']) == 6 and {x['id']: x['how_many'] for x in order['lines']} == cart
    assert order['step'] == 58 and order['charged'] == total == 2428
    assert world.basket_verdict()['checkout_event_fault'] is None and not ep.model_rows
    log(case='fresh B branch with prescribed other lines and reads', messages=len(world.messages),
        lines=len(cart), quote_step=quote['step'], order_step=order['step'], total=total, unit=unit,
        orders=len(world.orders), attempts=ep.buys, checkout_event_fault=None, model_requests=0)
assert hashlib.sha256(source.read_bytes()).hexdigest() == digest
