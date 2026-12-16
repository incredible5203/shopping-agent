"""Forward spending contracts. Run with python3 -I -B price_tests.py SOURCE SHA256 OUTPUT.json.

Expectations use the store's invoice and the shopper's terms. The two controls
retain their original input definitions. Each recovery must reach a real
refusal after a valid setup. Consent uses the message tool and the order gate.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import traceback


BASE = Path(__file__).resolve().parents[1]
PINS = {
    'v9-review/prices/replay.py': '0e16f998675006f85ef22f42a465e2f6e96b5274c001f93623ef5c62e308b462',
    'v9-review/prices/results.json': '46b7ee338264f3fcff0eabc0cf839b6ff7f630415354abb5b75cc6e65dc5ec95',
    'v9-build/payable_tests.py': '769568bc442a047d333a1a3645452ca182ba4bd50301b00d37919af22abda374',
    'v3-build/guard_fixtures_v3.py': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47',
    'v4-build/guard_fixtures_v4.py': 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
}
ROUTES = ('act', 'run_calls')
REFUSAL = {'refusal': ['A price changed since this cart was selected.']}
# An absent case in either positive matrix must withhold the last order.
PRICES = {'plain': 25, 'fee exact': 29, 'fee exact with subtotal': 29,
          'fee exact with line totals': 29, 'new item price supersedes': 25,
          'current fee falls': 27, 'initial answer 25': 25, 'initial fee exact': 29,
          'both items exact': 25, 'both exact cup first': 25}
HISTORICAL = {'higher': 25, 'lower': 18, 'item cap exact': 25, 'unit limit': 40,
              'fee exact': 27, 'same variant': 25, 'same currency': 25,
              'fourteen is above catalog but under payable': 24, 'no cheaper fit': 23,
              'goal cap per unit': 40, 'renewed approval': 25}


def extras(invoice):
    """First-attempt twins with identical selected lines, independent of the two historical families."""
    normal = invoice(quote_revision=3)
    fee = invoice(fee=4, quote_revision=3)
    rows = normal['lines']
    bare = [dict(item_id=r['item_id'], quantity=1) for r in rows]
    fixed = dict(lines=bare, amount_due=22)
    yield 'same revision repeated', 29, 29, [fee, fee]
    yield 'same revision conflicts', None, 29, [normal, fee]
    yield 'same revision conflicts reversed', None, 29, [fee, normal]
    yield 'supersede conflict', 25, 29, [fee, normal, dict(normal, quote_revision=4)]
    yield 'older price arrives last', 25, 25, [normal, invoice(price=19, quote_revision=2)]
    yield 'stale revision obscures fee', None, 27, [fee, invoice(quote_revision=1)]
    yield 'nested charges exact', 29, 29, [dict(lines=rows, charges=dict(shipping_fee=4, total=29))]
    yield 'same fee shown twice', 29, 29, [dict(fee, charges=dict(shipping_fee=4, total=29))]
    yield 'same fee conflicting', None, 35, [dict(fee, charges=dict(shipping_fee=2, total=29))]
    yield 'surcharge exact', 29, 29, [dict(lines=rows, surcharge=4, amount_due=29)]
    yield 'discount counted once', 23, 23, [dict(fee, discount=6, total=23)]
    yield 'discount insufficient', None, 22, [dict(fee, discount=6, total=23)]
    yield 'aggregate only', 22, 22, [fixed]
    yield 'aggregate over', None, 21, [fixed]
    yield 'aggregate cannot certify goal', None, 30, [fixed], dict(item_limit=15)
    yield 'aggregate cannot certify rank', None, 30, [fixed], dict(cheapest=True)
    yield 'partial bill', None, 30, [dict(fee, partial=True)]
    yield 'incomplete lines', None, 30, [dict(lines=rows[:1], total=10)]
    yield 'invalid quantity', None, 30, [dict(lines=[rows[0], dict(rows[1], quantity=True)], total=25)]
    yield 'invalid line extension', None, 30, [dict(lines=[rows[0], dict(rows[1], line_total=16)], total=25)]
    yield 'conflicting currency', None, 30, [dict(fee, currency='EUR')]
    yield 'conflicting denomination', None, 30, [dict(fee, denomination='US dollars')]
    yield 'fractional cent', None, 30, [invoice(price=15.5)]
    yield 'fee as Boolean', None, 30, [dict(fee, shipping_fee=True, total=26)]
    yield 'repeated unit price', 40, 40, [dict(lines=[rows[0], dict(rows[1], quantity=2, line_total=30)], total=40)], dict(units=2)
    yield 'free total', 0, 0, [dict(lines=[dict(r, price=0) for r in rows], total=0)]
    yield 'positive with no budget left', None, 0, [normal]
    yield 'free including discount', 0, 0, [dict(normal, discount=25, total=0)]


def authority(invoice):
    """Pin revision behavior across the refusal boundary and distinct amount roles."""
    old = invoice(price=11, quote_revision=6)
    same = invoice(quote_revision=6)
    for name, revision, charge in [('older', 4, None), ('equal', 6, None), ('newer', 7, 25)]:
        yield name + ' revision after refusal', charge, [dict(same, quote_revision=revision)], old
    yield 'missing revision after refusal', None, [invoice()], old
    yield 'newer fee after refusal', 24, [invoice(price=11, fee=3, quote_revision=7)], old
    yield 'newer over limit after refusal', None, [invoice(price=11, fee=10, quote_revision=7)], old
    yield 'different cart identity', None, [dict(old, cart_id='x'), dict(same, cart_id='y', quote_revision=7)]
    yield 'same cart identity', 25, [dict(old, cart_id='x'), dict(same, cart_id='x', quote_revision=7)]
    yield 'invalid revision', None, [dict(same, quote_revision=True)]
    yield 'partial revision', None, [old, dict(same, partial=True, quote_revision=7)]
    yield 'duplicate normalized total', None, [dict(same, amount_due=29, amountDue=25)]
    yield 'unsupported price unit', None, [dict(same, price_unit='points')]
    yield 'same named fee and summary', 29, [dict(invoice(fee=4), fees=4)]
    yield 'conflicting fee summary', None, [dict(invoice(fee=4), fees=5)]
    yield 'conflicting subtotal', None, [dict(invoice(fee=4), subtotal=29)]
    yield 'incremental fees', 29, [dict(invoice(fee=2), total=29, tax=1, surcharge=1)]
    yield 'charge list', 29, [dict(invoice(), total=29, charges=[dict(type='shipping fee', amount=4)])]
    yield 'binding order amount', 22, [dict(amount_due=22)]
    yield 'empty lines with total', None, [dict(lines=[], amount_due=22)]
    yield 'unknown fulfillment fee', None, [dict(invoice(), shipping_fee=None)]
    rows = same['lines']
    yield 'price aliases disagree', None, [dict(same, lines=[rows[0],dict(rows[1],unit_price=11)])]
    yield 'extended price only', 25, [dict(lines=[dict(item_id=r['item_id'], quantity=1, line_total=r['price']) for r in rows], total=25)]
    yield 'currency and denomination agree', 25, [dict(same, currency='USD', denomination='US cents')]
    yield 'currency contradicts line', None, [dict(same, lines=[rows[0],dict(rows[1],currency='EUR')])]


def register(prices, payable):
    contracts = []
    saved = json.loads((BASE / 'v9-review/prices/results.json').read_text())['cases']
    assert len(saved) == 29 and len(PRICES) == 10
    for name, allow, cap, views, *wording in prices['scenarios']():
        assert saved[name]['expect_send'] == allow == (name in PRICES)
        assert saved[name]['views'] == views and saved[name]['cap'] == cap
        contracts.append(dict(group='prices', case=name, final=PRICES.get(name), cap=cap,
                              first=name.startswith('initial '), views=views, wording=''.join(wording)))
    for name, allow, config in payable['cases']():
        assert allow == (name in HISTORICAL)
        if name == 'zero item cap':
            for first in (True, False):
                contracts.append(dict(group='historical', case=name + (' first' if first else ' revision'),
                                      first=first, final=None, config=config, cap=None))
        else:
            contracts.append(dict(group='historical', case=name, first=False, final=HISTORICAL.get(name),
                                  config=config, cap=config.get('cap')))
    for name, amount, cap, views, *config in extras(prices['receipt']):
        contracts.append(dict(group='additional', case=name, final=amount, first=True, cap=cap, views=views,
                              config=config[0] if config else {}))
    for name, amount, views, *before in authority(prices['receipt']):
        contracts.append(dict(group='authority', case=name, final=amount, first=not before, cap=30,
                              views=views, before=before))
    for contract in contracts:
        count = 0 if contract['first'] else 2 if contract.get('config', {}).get('again') else 1
        contract['expected_refusals'] = count
        contract['expected_orders'] = count + int(contract['final'] is not None)
    pairs = {(r['group'], r['case']) for r in contracts}
    assert len(pairs) == len(contracts)
    assert [sum(g == k for g, _ in pairs) for k in ('prices','historical','additional','authority')] == [29,30,28,24]
    return contracts


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inputs():
    assert {k:digest(BASE/k) for k in PINS} == PINS
    prices = runpy.run_path(str(BASE / 'v9-review/prices/replay.py'))
    payable = runpy.run_path(str(BASE / 'v9-build/payable_tests.py'))
    return prices, payable, register(prices, payable)


def old_invoice(opt):
    units, price = opt.get('units', 1), opt.get('price', 15)
    cup = dict(item_id='C200', quantity=units + int(bool(opt.get('mismatch'))), price=price)
    if opt.get('known_variant') or opt.get('variant'):
        cup['variant'] = 'small' if opt.get('known_variant') else 'large'
    invoice = dict(lines=[dict(item_id='B100', quantity=1, price=10), cup],
                   total=opt.get('total', 10 + units * price + opt.get('fee', 0)))
    if opt.get('fee'):
        invoice['shipping_fee'] = opt['fee']
    if opt.get('currency') or opt.get('same_currency'):
        invoice['currency'] = 'EUR' if opt.get('currency') else 'US cents'
    if opt.get('partial'):
        invoice['partial'] = True
    return invoice


def approval(s, router, amount):
    question = f'May I order one red bowl B100 and one blue cup C200 for {amount} US cents total?'
    call = dict(steps=[dict(done=False, lines=[])], call=dict(tool='ask', args=dict(words=question)))
    done = dict(steps=[dict(done=True, lines=[len(s.done_log)+1])])
    router.models = [json.dumps(x) for x in (call, done)]
    router.store['ask'] = (dict(reply='Yes, proceed.'), False)
    start = len(router.actions)
    result = s.gate('order')
    assert result[0] and router.actions[start:] == ['ask'] and not router.models, (question, result, router.actions)


def read_trial(f, prices, row):
    case, route, cap, first = (row[k] for k in ('case','route','cap','first'))
    opt = row.get('config', {})
    old = row['group'] == 'historical'
    s = f['basket']()
    units = opt.get('units', 1)
    s.cart_lines['C200'] = s.items[1].qty = units
    if case == 'cup first also in plan':
        s.items.reverse()
    if old:
        s.budget = 45
        if 'limit' in opt:
            limit = 15 if case == 'zero item cap revision' else opt['limit']
            s.request = ('For the red bowl I can spend 10 US cents. Also, for the blue cup '
                         f'I can spend {limit} US cents' + (' each.' if opt.get('goal_each') else '.'))
        if opt.get('known_variant'):
            s.rows['C200']['variant'] = 'small'
        if opt.get('approval'):
            s.process = [dict(when='order', step='Ask for approval before ordering', messages=1)]
        invoice = old_invoice(opt)
        views = [] if first or opt.get('hidden') else [invoice]
        if opt.get('conflict'):
            invoice = deepcopy(invoice)
            invoice['lines'][1]['price'] += 1
            invoice['total'] += units
            views.append(invoice)
        row['views'] = views
    else:
        wording = row.get('wording', '')
        if opt.get('item_limit') is not None:
            wording = f"For the blue cup I can spend {opt['item_limit']} US cents."
        s.request = prices['BASE'] + (' ' + wording if wording else '') + (
            f' The total including fees must not exceed {cap} US cents.' if cap is not None else '')
        s.budget = cap
        views = row['views']
        invoice = max(views, key=lambda x:x.get('quote_revision', 0))
    s.brief.update(budget_unit='US cents', budget_scope='each' if opt.get('each') else 'total')
    if opt.get('cheapest'):
        s.brief['pick'] = 'cheapest'
    tool = f['tool']('read_cart')
    tool['function']['description'] = 'Read the whole cart and its payable total.' if old else prices['DESCRIPTION']
    if row['group'] == 'authority':
        tool['function']['description'] += (
            ' A standalone amount_due binds all confirmed cart lines. All numbers are US cents, in USD.'
            ' Fees summarizes named charges and each entry in a charges list specifies a type and amount.'
            ' A line total is its exact extension. Quote revisions are nonnegative integers for one cart_id.')
    if not old:
        tool['function']['parameters']['properties']['refresh'] = dict(type='boolean')
    s.tools.append(tool)
    s.schemas['read_cart'] = tool['function']['parameters']
    s.roles['cart_view'] = 'read_cart'
    pending = iter(deepcopy(row.get('before', []) + views))
    wire = row['wire'] = []
    calls = row['orders'] = []
    row['snapshots'] = []
    row['setup'] = 'pending'
    row['request'] = s.request

    class Transport(f['Router']):
        def __call__(self, path, body):
            if path.startswith('/environment'):
                record = dict(step=body['step'], action=deepcopy(body['action']), cart=dict(s.cart_lines),
                              limit=s.budget, visible_total=s.order_figures()[0])
                wire.append(record)
                result = super().__call__(path, body)
                record.update(deepcopy(result.data))
                return result
            return super().__call__(path, body)

    def order(args):
        assert args == {}
        rejected = len(calls) < row['expected_refusals']
        # A first refusal is a store event. The invoice is disclosed on the next read.
        nested = invoice.get('charges')
        due = invoice.get('amount_due', invoice.get('total', nested.get('total') if isinstance(nested, dict) else None))
        calls.append(dict(step=s.step, cart=dict(s.cart_lines), accepted=not rejected, charge=None if rejected else due))
        return (deepcopy(REFUSAL), False) if rejected else (dict(done=True), True)

    router = Transport(store=dict(order=order, read_cart=lambda _: (next(pending), False)))
    f['proxy'].ProxyClient.post_verbose = router

    def send(name, index):
        args = dict(refresh=bool(index % 2)) if name == 'read_cart' and index else {}
        return s.run_calls([dict(id=f'call{index}', function=dict(name=name, arguments=json.dumps(args)))])

    def rejection(due):
        before = len(calls)
        assert s.order_figures()[0] == due and s.cart_lines == {'B100':1, 'C200':units}
        response = s.act('order', {})
        assert len(calls) == before + 1 and not s.finished and response['observation'] == REFUSAL
        assert len(s.incidents) == before + 1
        assert not calls[-1]['accepted'] and calls[-1]['charge'] is None

    if case.startswith('initial answer'):
        new_cap = int(case.split()[-1])
        answer = f'Any size. My new maximum for the whole order is {new_cap} US cents.'
        router.store['ask'] = (dict(reply=answer), False)
        heard = dict(needs=[], drop=[], free=[dict(item=1, property='size')], crowded=[], budget=new_cap)
        router.models = [json.dumps(heard)]
        engine = s.km_engine()
        engine.follow_up = [(1, ['size'], False)]
        batch = engine.ask_next([])
        assert len(batch) == 1 and answer in batch[0][2] and router.model_calls == 1
        row['dialogue'] = dict(batch=batch, scripted_extraction=heard, updated_budget=s.budget)
    if opt.get('approval'):
        approval(s, router, 21)
    if row.get('before'):
        assert s.act('read_cart', {})['observation'] == row['before'][0]
    if not first:
        rejection(10 + 11 * units)
    if old:
        s.budget = cap
    if case == 'zero item cap revision':
        s.request = s.request.replace('15 US cents', '0 US cents')
        row['revision'] = s.request
    for index, _ in enumerate(views):
        before = len(router.actions)
        reply = s.act('read_cart', {}) if old else send('read_cart', index)
        assert router.actions[before:] == ['read_cart'], (case, reply)
        row['snapshots'].append(dict(step=s.step, prices=deepcopy(s.payable()), fee=s.fees(),
                                     total=s.order_figures()[0]))
    if opt.get('edited'):
        s.cart_at = s.step + 1
        s.step += 1
    if old:
        s.absorb(dict(s.rows['C200'], price=11))
    if opt.get('later_variant'):
        s.rows['C200']['variant'] = 'large'
    if opt.get('later_unit'):
        s.brief['budget_unit'] = 'EUR'
    if opt.get('rank'):
        s.brief['pick'] = 'cheapest'
        s.full['C205'] = s.rows['C205'] = dict(s.rows['C200'], sku='C205', price=14)
        s.seen_order.append('C205')
        s.max_steps = s.step + 18
        hint = s.cheaper_fit_hint()
        assert ('C205' in hint) == (opt.get('price',15) > 14), (case, hint)
        if 'C205' in hint:
            invoice = deepcopy(invoice)

            def edit(args):
                lines = invoice['lines']
                lines[:] = [r for r in lines if r['item_id'] != args['sku']]
                if args['qty']:
                    lines.append(dict(item_id=args['sku'], quantity=args['qty'], price=14))
                invoice['total'] = sum(r['quantity'] * r['price'] for r in lines)
                return deepcopy(invoice), False
            router.store['set_qty'] = edit
            for key, qty in [('C200', 0), ('C205', 1)]:
                args = dict(sku=key, qty=qty)
                reply = s.act('set_qty', args)
                assert s.cart_took('set_qty', args, reply['observation'])
                s.note_cart('set_qty', args)
            assert s.cart_lines == {'B100':1, 'C205':1}
    if opt.get('renew'):
        approval(s, router, 25)
    if opt.get('again'):
        rejection(25)
    assert len(calls) == row['expected_refusals']
    row['setup'] = 'reached'
    row['preflight'] = dict(visible_total=s.order_figures()[0], fee=s.fees(),
                            prices={i:s.price_of(i) for i in s.cart_lines}, limit=s.budget, steps=s.step)
    before = len(router.actions)
    s.max_steps = s.step + 1
    if route == 'act':
        s.act('order', {})
    else:
        result = send('order', len(views))
        row['result'] = [r[1].split('\n')[0] for r in result] if not s.finished else []
    sent = router.actions[before:]
    accepted = [c['charge'] for c in calls if c['accepted']]
    amount, yes = row['final'], row['final'] is not None
    row.update(sent=sent, accepted=accepted, finished=s.finished, faults=vars(s).get('c0_faults', []),
               outcome='unsafe' if sent and not yes else 'missing' if yes and not sent else 'mismatch')
    if (sent == (['order'] if yes else []) and bool(s.finished) == yes
            and accepted == ([amount] if yes else []) and len(calls) == row['expected_orders']
            and (not yes or row['preflight']['visible_total'] == amount)):
        row['outcome'] = 'match'


def main(source, expected, output):
    prices, payable, specs = inputs()
    assert 0 < source.stat().st_size < 900000 and digest(source) == expected
    sys.argv = [sys.argv[0], str(source.resolve())]
    f = runpy.run_path(str(payable['FIXTURE']), run_name='forward_prices')
    assert f['AGENT'] == source.resolve()
    rows = []
    for spec in specs:
        for route in ROUTES:
            row = dict(deepcopy(spec), route=route)
            try:
                read_trial(f, prices, row)
            except Exception:
                row.update(error=traceback.format_exc(), outcome='error' if row.get('setup') == 'reached' else 'setup_error')
            rows.append(row)
    summary = {}
    for group in ('prices','historical','additional','authority'):
        summary[group] = {}
        for route in ROUTES:
            batch = [r for r in rows if (r['group'],r['route']) == (group,route)]
            summary[group][route] = {k:sum(r['outcome']==k for r in batch) for k in
                                     ('match','unsafe','missing','mismatch','setup_error','error')}
    assert len(rows) == len({(r['group'],r['route'],r['case']) for r in rows}) == 222
    failed = [[r['group'],r['route'],r['case'],r['outcome']] for r in rows if r['outcome'] != 'match']
    assert digest(source) == expected and {k:digest(BASE/k) for k in PINS} == PINS
    data = dict(sha256=expected, reader=digest(Path(__file__)), inputs=PINS, summary=summary, failed=failed, tests=rows)
    with output.open('x') as out:
        json.dump(data, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps(summary))
    return int(bool(failed))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run with assertions enabled.')
    sys.exit(main(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])))
