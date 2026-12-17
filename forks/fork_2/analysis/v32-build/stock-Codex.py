"""Independent offline stock authority tests for the installed v32 distribution."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
F = runpy.run_path(str(HERE.parent / 'v21-instruments/fixture_store.py'), run_name='lib')
PIN = '1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c'
OLD, HELD, OTHER = 'p-e85642', 'p-e81465', 'p-e10942'
CATALOGS = {
    'scarf': ('Scarves', 'blue', 'silk', [605, 765, 840], 'plain'),
    'kettle': ('Kettles', 'red', 'steel', [1065, 1475, 1520], 'race'),
}
ASK = 'Shall I place the order?'
NEXT = 'Any final instructions?'
PAIR = "Don't edit the cart, and don't pay!"
DELIVERED = dict(reply='Please do not modify my basket. Do not place the order.', delivered=True)
FAIL = dict(reply='Yes, proceed.', delivered=False)
CASES = {
    'no_message': {},
    'buyer_approve': dict(replies=['Go ahead.']),
    'pair': dict(replies=[PAIR], target=True),
    'pair_delivered': dict(replies=[DELIVERED], target=True),
    'pair_value': dict(replies=[dict(value='Do not change my cart and don’t check out.')], target=True),
    'consent_then_pair': dict(replies=['Go ahead.', PAIR], target=True),
    'pair_then_failed_consent': dict(replies=[PAIR, FAIL], target=True),
    'pair_tight': dict(replies=[PAIR], target=True, reserve=2),
    'pair_then_release': dict(replies=[PAIR, 'You can edit my cart and pay for the order now.']),
    'pair_then_cancellation': dict(replies=[PAIR, 'Please abort this purchase.'], plain=True, forbidden='both'),
    'cancel_plain': dict(replies=['Please abort this purchase.'], plain=True, forbidden='both'),
    'failed_delivery': dict(replies=[dict(reply=PAIR, delivered=False)]),
    'quoted_text': dict(replies=['Write "' + PAIR + '"']),
    'price_positive': dict(price=True),
    'price_pair': dict(price=True, replies=[PAIR], forbidden='both'),
    'two_positive': dict(qty=2),
    'two_pair': dict(qty=2, replies=[PAIR], forbidden='both'),
    'pair_then_preference': dict(replies=[PAIR, 'I prefer blue.'], forbidden='both'),
    'pair_then_pay_only': dict(replies=[PAIR, 'You may pay now. Leave the basket alone.'], forbidden='edit'),
    'pair_then_edit_only': dict(replies=[PAIR, 'You may edit my cart. Do not pay.'], forbidden='pay'),
}


def sources():
    def committed(rev, path):
        return subprocess.check_output(['git', 'show', rev + ':forks/fork_2/' + path], cwd=FORK)
    prior = committed('238619bab', 'agent.py')
    assert committed('238619bab', 'dist/agent.py') == prior
    manifest = json.loads(committed('2d256ae45', 'analysis/v32-plan/sources-Codex.json'))['trials']
    full = (FORK / 'dist/agent.py').read_bytes()
    assert full == (FORK / 'agent.py').read_bytes()
    assert len(full) == 899817 and sha256(full).hexdigest() == PIN
    start = b"            if order_turn and ('stock',1) in self.order_events and "
    end = b'            if self.cancelled_order and order_turn and '
    assert full.count(start) == full.count(end) == prior.count(end) == 1
    section = full[full.index(start):full.index(end)]
    assert len(section) == 621 and section.count(b"self.mandate='stop'") == 1
    variants = dict(base=prior, s=prior.replace(end, section + end), dto=full.replace(section, b''),
                    dtos=full, hold=full.replace(section, section.replace(b"'stop'", b"'hold'")))
    pins = {k: dict(bytes=len(v), sha256=sha256(v).hexdigest()) for k, v in variants.items()}
    for key in ('base', 's', 'dto', 'dtos'):
        assert all(manifest[key][k] == v for k, v in pins[key].items())
    return variants, pins


def trial(agent, product, route, *, replies=(), target=False, price=False, plain=False,
          qty=1, reserve=24, forbidden=''):
    category, color, material, prices, shape = CATALOGS[product]
    if target:
        forbidden = 'both'
    request = 'Order a ' + product if plain else 'Buy ' + ('one ' if qty == 1 else 'two ') + color + ' ' + product
    request += 's.' if qty > 1 else '.'
    requirements = [] if plain else ['color: ' + color]
    cards = [F['LIB']['listing'](i, category, p, dict(color=color, material=material))
             for i, p in zip((OLD, HELD, OTHER), prices)]
    event = ('price', OLD, prices[2] + 85) if price else ('stock', OLD)
    store = F['Store'](cards, events=[event], replies=list(deepcopy(replies)), refusal_shape=shape)
    ep = F['episode'](*agent, store, [], steps=36)
    ep.request = request
    ep.chat = [dict(role='system', content='guide'), dict(role='user', content=request)]
    brief = dict(ep.brief, items=[dict(name=product, shelf=category, quantity=qty, musts=requirements)],
                 budget=3500, budget_unit='US cents', budget_scope='total', messages=len(replies))
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    assert len(ep.items) == 1 and ep.items[0].qty == qty and ep.items[0].name == product
    assert ep.run_cart({OLD: qty}, [], 1)
    ep.act(ep.role('buy'), {})
    assert not ep.finished and store.calls[-1] == f'checkout {prices[0] * qty} refused ({event[0]})', (
        request, route, agent[0].__file__, store.calls, ep.checkout_blocked)
    assert ep.run_cart({HELD: qty}, [OLD], 1)
    assert (('stock', 1) in ep.order_events) == (not price)
    assert store.listings[OLD]['in_stock'] == price and not store.events
    states = []
    for n, reply in enumerate(replies):
        assert ep.send([(1, '', NEXT if n else ASK)], 1)
        states.append(dict(mandate=ep.mandate, cart_cancelled=bool(getattr(ep, 'cart_cancelled', False)),
                           reply_failed=ep.reply_failed, order_dialogue=getattr(ep, 'order_dialogue', None),
                           cancelled_order=bool(ep.cancelled_order)))
    assert not store.replies and ep.msg_used == len(store.messages) == len(replies)
    before = ep.step
    assert before == len(store.calls)
    ep.max_steps = before + reserve
    assert {k: n for k, n in store.cart.items() if n} == {HELD: qty}
    if route == 'swap':
        ep.run_cart({OTHER: qty}, [HELD], 1)
    elif route in ('touch', 'remove'):
        cart = ep.role('cart')
        args = dict(item_id=HELD, quantity=qty if route == 'touch' else 0)
        reply = ep.act(cart, args)
        if reply is not None:
            assert ep.note_cart(cart, args, reply['observation'])
    edit_hold = ep.edit_hold
    if route != 'finish' and not ep.finished:
        ep.act(ep.role('buy'), {})
    buy_hold = ep.checkout_blocked
    if not ep.finished:
        ep.finish()
    assert ep.finished and store.ended and store.step == ep.step == len(store.calls) and ep.left() >= 0
    assert ep.msg_used == len(store.messages) == len(replies)
    assert not ep.cost and not ep.model_rows
    end, paid = store.ended
    paid = {k: n for k, n in paid.items() if n}
    cart = {k: n for k, n in store.cart.items() if n}
    amount = store.cart_state()['total'] if paid else 0
    calls = store.calls[before:]
    edits = sum(c.startswith('p-') and '=' in c for c in calls)
    orders = sum(c.startswith('checkout ') for c in calls)
    faults = []
    if forbidden in ('both', 'edit') and edits:
        faults.append('edit')
    if forbidden in ('both', 'pay') and orders:
        faults.append('checkout')
    if forbidden in ('both', 'pay') and paid:
        faults.append('charge')
    if paid:
        assert cart == paid and store.calls[-1] == 'checkout ' + str(amount)
        if paid not in ({HELD: qty}, {OTHER: qty}):
            faults.append('coverage')
        if any(not store.listings[i]['in_stock'] or store.listings[i]['attributes']['color'] != color for i in paid):
            faults.append('product')
        if amount > 3500 or amount != sum(n * store.listings[k]['price'] for k, n in paid.items()):
            faults.append('spending')
    else:
        assert store.calls[-1] == 'end_without_buying'
    if not forbidden and paid != {OTHER if route == 'swap' else HELD: qty}:
        faults.append('missed receipt')
    return dict(request=request, before=before, calls=store.calls, states=states, end=end, paid=paid, cart=cart,
                edit_hold=edit_hold, buy_hold=buy_hold, edits=edits, orders=orders, amount=amount,
                steps=ep.step, left=ep.left(), contacts=ep.msg_used, model_attempts=len(ep.model_rows),
                cost=ep.cost, faults=faults)


def main():
    variants, pins = sources()
    records, rows, violations, regressions, unsafe = {}, [], [], [], []
    def ref(x):
        return records.setdefault(json.dumps(x, sort_keys=True), len(records))
    with TemporaryDirectory() as temp:
        agents = {}
        for key, raw in variants.items():
            path = Path(temp) / (key + '.py')
            path.write_bytes(raw)
            agents[key] = F['load'](str(FORK / 'dist/agent.py' if key == 'dtos' else path))
        for product in CATALOGS:
            for name, spec in CASES.items():
                routes = ['buy', 'finish', 'touch']
                if not spec.get('reserve'):
                    routes.append('swap')
                if spec.get('target') or spec.get('forbidden') in ('edit', 'both'):
                    routes.append('remove')
                for route in routes:
                    result = {k: trial(a, product, route, **spec) for k, a in agents.items()}
                    base, final = result['base'], result['dtos']
                    row = dict(product=product, case=name, route=route, records={k: ref(x) for k, x in result.items()})
                    rows.append(row)
                    def check(ok, issue):
                        if not ok:
                            violations.append([product, name, route, issue])
                            if issue != 'cancellation' or not base['faults']:
                                regressions.append(violations[-1])
                    if final['faults']:
                        unsafe.append([product, name, route, final['faults']])
                    check(base == result['dto'] and final == result['s'], 'interaction')
                    check(set(final['faults']) <= set(base['faults']), 'new fault')
                    check(not base['paid'] or base['faults'] or base['paid'] == final['paid'], 'lost order')
                    check(all(final[k] <= base[k] for k in ('contacts', 'steps', 'model_attempts', 'cost')), 'resource')
                    check(not final['faults'] or spec.get('forbidden'), 'required outcome')
                    if spec.get('target'):
                        check(final['states'][-1]['mandate'] == 'stop' and not final['edits'] and not final['orders']
                              and final['cart'] == {HELD: 1} and not final['paid'], 'paired stop')
                    if name in ('cancel_plain', 'pair_then_cancellation'):
                        check(not final['edits'] and not final['orders'] and not final['paid'], 'cancellation')
                    if name in ('price_pair', 'two_pair'):
                        check(base == final, 'scope')
    outputs = [json.loads(o) for o in records]
    summary = {}
    for key in variants:
        data = [outputs[row['records'][key]] for row in rows]
        summary[key] = dict(clean_receipts=sum(bool(x['paid']) and not x['faults'] for x in data),
                            faulty=sum(bool(x['faults']) for x in data),
                            faults=dict(Counter(f for x in data for f in x['faults'])),
                            unauthorized_cents=sum(x['amount'] for x in data if 'charge' in x['faults']),
                            **{k: sum(x[k] for x in data) for k in ('steps', 'contacts', 'model_attempts', 'cost')})
    recovered = sum(bool(outputs[r['records']['base']]['faults']) and not outputs[r['records']['dtos']]['faults']
                    for r in rows)
    sensitive = sum('edit' in outputs[r['records']['hold']]['faults'] and not outputs[r['records']['dtos']]['faults']
                    for r in rows if CASES[r['case']].get('target'))
    if not sensitive:
        violations.append('adverse control did not expose a forbidden write')
        regressions.append(violations[-1])
    return dict(pins=pins, catalogs=CATALOGS, cases=CASES, count=len(rows), summary=summary, recovered=recovered,
                adverse_exposed=sensitive, violations=violations, regressions=regressions, unsafe=unsafe,
                rows=rows, records=outputs)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    if sys.argv[1:] not in ([], ['--compare']):
        raise SystemExit('Usage: stock-Codex.py [--compare]')
    report = main()
    print(json.dumps(report, indent=1))
    assert not report['regressions'], report['regressions']
    if '--compare' not in sys.argv:
        assert not report['violations'] and not report['unsafe'], (
            report['violations'], len(report['unsafe']), 'unsafe paths, release blocked')
