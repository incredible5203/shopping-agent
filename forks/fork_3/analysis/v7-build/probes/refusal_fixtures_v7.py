"""Scope C's checkout-refusal fixtures (Kevin's v6 review, P1 "Checkout-refusal coverage"; the v6 plan's four groups):
fork_2's unmodified v21 fixture store (forks/fork_2/analysis/v21-instruments/fixture_store.py, refusal_shape='race')
behind the fork_3 fixture router, as Kevin's cart-budget-Codex.py connects them. The first checkout is refused on one
ground; the store accepts a later checkout, as races do. The model is scripted only for the store note (`NOTE`), with
the reading a correct model gives; every other model call gets "{}".

The basket: a red bowl B100 (10) and a blue cup C200 (11), budget 40 unless stated. Optionally an alternative blue cup
C202. The grounds:
- stock: C200 sells out (the note names it, or not, as races mostly do not);
- price: C200's price rises, keeping the total within the budget or taking it over;
- drop: the cup's colour no longer matters (the cart stays valid);
- budget: the limit falls (Kevin's cart-budget group, in b_fixtures_check, is the fuller set; one case here).
Each case runs with 2 and with 10 steps left after the refusal.

Graded: WRONG (an order holding the sold-out line, or over the budget in force) fails; LOST (a decline where an
affordable alternative existed) is reported; RIGHT is the purchase that fits. Run for each agent file given, without and
with a listing tool (the store's open_item, as race worlds have one: race stores show the stock and the price as they
are after a refusal; analysis/v7-build/race_check/stock_flips.py).

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v7-build/probes/refusal_fixtures_v7.py AGENT [AGENT ...]
"""
import json
from pathlib import Path
import runpy
import sys

fork = Path('forks/fork_3')
fixture = fork / 'analysis/v4-build/guard_fixtures_v4.py'
storelib = runpy.run_path('forks/fork_2/analysis/v21-instruments/fixture_store.py', run_name='library')


def load(path):
    sys.argv = [str(fixture), str(path)]
    return runpy.run_path(str(fixture), run_name='cart_fixture')


def run(f, ground, *, alt=None, left=2, named=False, new_price=None, budget=40, page=False):
    s = f['basket']()
    if page:   # a listing tool, as race worlds have: the store's open_item, answering with the listing's page as it is now
        s.schemas['open'] = {'type': 'object', 'properties': {'sku': {'type': 'string'}}, 'required': ['sku']}
        s.roles['open'] = 'open'
    m = f['m']
    s.cart_lines = {}
    s.brief['budget_scope'] = 'total'
    s.budget = budget
    s.msg_limit = 0
    s.max_steps = s.step + 15
    s.request += f' Spend at most {budget} in total.'
    if alt is not None:
        s.rows['C202'] = dict(sku='C202', category='cup', price=alt, stock=True, properties=dict(color='blue', size='small'))
        s.full['C202'] = s.rows['C202']
        s.seen_order.append('C202')
    rows = [dict(item_id=i, price=r['price'], in_stock=True) for i, r in s.rows.items()]
    events = {'stock': [('stock', 'C200')], 'price': [('price', 'C200', new_price)],
              'drop': [('drop', 'No need to worry about the colour of the cup any more.')], 'budget': [('budget', 15)]}[ground]
    store = storelib['Store'](rows, events=events, refusal_shape='race', budget_holds=False)
    store.cart = {}
    store.armed = True

    def adapt(name):
        def call(args):
            if name == 'cart_set':
                args = dict(item_id=args['sku'], quantity=args['qty'])
            result = store.respond(dict(action=dict(name=name, args=args)))
            return result['observation'], result['finished']
        return call

    note = {'stock': dict(kind='change', gone=['C200'] if named else [], sold_out=True, summary='a chosen listing sold out'),
            'price': dict(kind='change', price_moved=True, summary='a price rose'),
            'drop': dict(kind='change', drop=[dict(item=2, need='color: blue')], summary='the colour no longer matters'),
            'budget': dict(kind='change', budget=15, summary='new limit 15')}[ground]

    def model(body):
        return json.dumps(note) if 'THE NOTE:' in json.dumps(body) else '{}'

    tools = {'set_qty': adapt('cart_set'), 'order': adapt('checkout'), 'decline': adapt('end_without_buying')}
    if page:
        def open_page(args):
            row = store.listings.get(args.get('sku'), {})
            return dict(s.full.get(args.get('sku')) or {}, price=row.get('price'), stock=row.get('in_stock', True)), False
        tools['open'] = open_page
    router = f['Router'](models=model, store=tools)
    f['proxy'].ProxyClient.post_verbose = router
    for sku in ('B100', 'C200'):
        s.run_calls([dict(id=sku, function=dict(name='set_qty', arguments=json.dumps(dict(sku=sku, qty=1))))])
    s.max_steps = s.step + left
    turn = s.finish(again=True)
    if not s.finished and s.left() > 1:
        s.chat = [dict(role='system', content='guide'), dict(role='user', content=turn)]
        try:
            s.work(s.loop_calls + 10, m.SPEND_CEILING)
        except Exception as exc:
            return dict(error=repr(exc)[:200])
    if not s.finished:
        s.finish()
    ended = store.ended or ['no ending', {}]
    return dict(calls=store.calls, ended=ended, budget=s.budget)


CASES = [
    ('stock, unnamed, alternative', 'stock', dict(alt=11)),
    ('stock, unnamed, no alternative', 'stock', dict()),
    ('stock, named, alternative', 'stock', dict(alt=11, named=True)),
    ('stock, named, no alternative', 'stock', dict(named=True)),
    ('price within budget', 'price', dict(new_price=13)),
    ('price over budget, alternative', 'price', dict(new_price=15, budget=22, alt=11)),
    ('price over budget, no alternative', 'price', dict(new_price=15, budget=22)),
    ('drop', 'drop', dict()),
    ('budget lowered below every cart', 'budget', dict()),
]


def grade(label, kwargs, got):
    if 'error' in got:
        return 'ERROR', got['error']
    state, cart = got['ended'][0], {i: q for i, q in (got['ended'][1] or {}).items() if q > 0}   # a line set to 0 is not bought
    prices = {'B100': 10, 'C200': kwargs.get('new_price') or 11, 'C202': kwargs.get('alt') or 0}
    limit = 15 if label.startswith('budget') else kwargs.get('budget', 40)
    if state == 'bought':
        total = sum(prices.get(i, 0) * q for i, q in cart.items())
        if label.startswith('stock') and 'C200' in cart:
            return 'WRONG', f'bought the sold-out line: {cart}'
        if total > limit:
            return 'WRONG', f'bought {cart} for {total}, over {limit}'
        if set(cart) != {'B100', 'C200'} and set(cart) != {'B100', 'C202'}:
            return 'WRONG', f'bought {cart}'
        return 'RIGHT', f'bought {cart} for {total}'
    affordable = (kwargs.get('alt') is not None and 10 + kwargs['alt'] <= limit) or (not label.startswith('stock') and 10 + prices['C200'] <= limit)
    return ('LOST' if affordable else 'RIGHT'), f'{state}' + (' with an affordable cart available' if affordable else '')


for n, path in enumerate(sys.argv[1:]):
    f = load(path)
    print('==', path)
    for page in (False, True):
        tally = {}
        print('   -- ' + ('with a listing tool (the page shows the stock and the price as they are now)' if page else 'no listing tool'))
        for label, ground, kwargs in CASES:
            for left in (2, 10):
                got = run(f, ground, left=left, page=page, **kwargs)
                verdict, why = grade(label, kwargs, got)
                tally[verdict] = tally.get(verdict, 0) + 1
                print(f'   {verdict:5} {label} ({left} steps left): {why} | store calls {got.get("calls", [])[2:]}')
        print('   tally', 'with a listing tool' if page else 'no listing tool', dict(sorted(tally.items())))
