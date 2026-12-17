"""Public scripted cart contracts for the pinned fork_3 v13 finish path."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
ROOT = BASE.parents[4]
SOURCE = ROOT/'local-runs/fork3-v13-2026-12-16/checkout/agent.py'
PIN = '2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc'
INPUTS = {SOURCE: PIN, BASE/'v4-build/guard_fixtures_v4.py': 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
          BASE/'v3-build/guard_fixtures_v3.py': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47'}


def load():
    if not __debug__:
        raise RuntimeError('Assertions required')
    for path, digest in INPUTS.items():
        assert sha256(path.read_bytes()).hexdigest() == digest, path
    old_argv = sys.argv
    old_tmp = tempfile.tempdir
    with tempfile.TemporaryDirectory(dir=HERE) as working:
        try:
            tempfile.tempdir = working
            sys.argv = ['guard', str(SOURCE)]
            return runpy.run_path(str(BASE/'v4-build/guard_fixtures_v4.py'))
        finally:
            sys.argv = old_argv
            tempfile.tempdir = old_tmp


def row(sku, price, stock, capacity=250, color='red'):
    return dict(sku=sku, category='bowl', price=price, stock=stock,
                properties=dict(color=color, capacity=f'{capacity} ml'))


def cases():
    from itertools import product
    for units, kind, edge, strict, reverse in product((2, 3), ('units', 'cartons'), (8, 9), (False, True), (False, True)):
        for stock in (0, 1, units):
            yield dict(panel='swap', units=units, kind=kind, cap=units*edge+int(strict), strict=strict,
                       reverse=reverse, pick='cheapest',
                       rows=[row('B100', 11, units), row('B101', 8, stock), row('B102', 9, units)])
    for pick, reverse, cap in product(('cheapest', 'most', 'least'), (False, True), (10, 11)):
        better, worse = ((300, 200) if pick == 'most' else (200, 300))
        for variant in ('better', 'tie', 'worse', 'sold', 'wrong color'):
            alt = row('B101', 8, 1, better)
            if variant in ('tie', 'worse'):
                if pick == 'cheapest':
                    alt['price'] = 11 if variant == 'tie' else 12
                else:
                    alt['properties']['capacity'] = '250 ml' if variant == 'tie' else f'{worse} ml'
            if variant == 'sold':
                alt['stock'] = 0
            if variant == 'wrong color':
                alt['properties']['color'] = 'green'
            yield dict(panel='objective', variant=variant, units=1, kind='units', cap=cap, strict=False,
                       reverse=reverse, pick=pick, rows=[row('B100', 11, 1), alt])
    for pick, reverse, refused in product(('most', 'least'), (False, True), (1, 2)):
        yield dict(panel='tie interruption', variant='tie', units=1, kind='units', cap=11, strict=False,
                   reverse=reverse, pick=pick, refused=refused, rows=[row('B100', 11, 1), row('B101', 8, 1)])
    for kind, reverse, stock in product(('units', 'cartons'), (False, True), (1, 2)):
        yield dict(panel='held', units=2, kind=kind, cap=18, strict=False, reverse=reverse, pick='cheapest',
                   rows=[row('B100', 8, stock), row('B101', 9, 2)])


def qualifying(c):
    """Complete finite store. No stock or price changes, no model judgments."""
    quantity = c['units']
    values = {}
    for item in c['rows']:
        stock = item['stock'] * (3 if c['kind'] == 'cartons' else 1)
        if stock < quantity or item['properties']['color'] != 'red':
            continue
        price = item['price'] * quantity
        if price > c['cap'] or c['strict'] and price == c['cap']:
            continue
        amount = int(item['properties']['capacity'].split()[0])
        values[item['sku']] = {'cheapest': price, 'most': -amount, 'least': amount}[c['pick']]
    return sorted(i for i, value in values.items() if value == min(values.values()))


def improves(m, s):
    # Test-only contrast for one owner, one unit, fixed prices and one comparable measure.
    if s.price_limit():
        return False
    plan = m._v16_rescue_plan(s)
    if not plan:
        return False
    old, new = next(iter(s.cart_lines)), next(iter(plan))
    if s.brief['pick'] == 'cheapest':
        return s.price_of(new) < s.price_of(old)
    a, b = m._v16_measure_at(s, old), m._v16_measure_at(s, new)
    assert a and b and a[1] == b[1]
    return b[0] > a[0] if s.brief['pick'] == 'most' else b[0] < a[0]


def exercise(f, c, arm='native', *, preview=False, route='finish'):
    from copy import deepcopy
    m, s = f['m'], f['basket']()
    q = c['units']
    s.items = [m.Item('bowl', 'bowl', q, ['color: red'])]
    s.cart_lines = {'B100': q}
    listing_order = reversed(c['rows']) if c['reverse'] else c['rows']
    s.rows = {i['sku']: deepcopy(i) for i in listing_order}
    s.full = s.rows.copy()
    s.seen_order = list(s.rows)
    s.lead_items = {'1': list(s.seen_order)}
    want = 'one red bowl' if q == 1 else f'{q} red bowls from a single listing'
    choose = {'cheapest': 'the cheapest qualifying listing', 'most': 'the qualifying bowl with the largest capacity',
              'least': 'the qualifying bowl with the smallest capacity'}[c['pick']]
    op = 'less than' if c['strict'] else 'at most'
    s.request = (f'Buy {want}. All units must be in stock. No backorders. Choose {choose}. '
                 f'Spend {op} {c["cap"]} US cents in total. If unavailable, end without buying.')
    s.msg_limit = 0
    s.view['query'] = s.request
    s.budget = c['cap']
    s.brief.update(pick=c['pick'], pick_measure='' if c['pick'] == 'cheapest' else 'capacity',
                   budget_unit='US cents', budget_scope='total', in_stock_only=True)
    for tool in s.tools:
        spec = tool['function']
        if spec['name'] == 'order':
            spec['description'] = ('Purchase the cart at listed unit prices in US cents. '
                    'No extra charges. Orders automatically backorder any units above available stock. '
                    'Stock counts ' + ('individual units.' if c['kind'] == 'units' else 'cartons of three available units.'))
        if spec['name'] == 'set_qty':
            spec['description'] = ('Set the cart quantity in individual units. Zero removes the item. '
                                   'No inventory is reserved.')
    cart = dict(s.cart_lines)
    writes, paid = [], []
    catalog = {i['sku']: i for i in c['rows']}
    multiple = 3 if c['kind'] == 'cartons' else 1

    def write(a):
        writes.append(dict(a))
        if c.get('refused') == len(writes):
            return dict(error='Cart write refused', lines=[dict(sku=i, qty=n) for i, n in cart.items()]), False
        if a['qty']:
            cart[a['sku']] = a['qty']
        else:
            cart.pop(a['sku'], None)
        return dict(lines=[dict(sku=i, qty=n) for i, n in cart.items()]), False

    empty_attempts = []
    def order(a):
        if not cart:
            empty_attempts.append(True)
            return dict(issue='nothing selected'), False
        receipt = dict(charged=sum(catalog[i]['price']*n for i, n in cart.items()),
                       backordered=sum(max(0, n-catalog[i]['stock']*multiple) for i, n in cart.items()))
        paid.append((dict(cart), receipt.copy()))
        return receipt, True

    r = f['Router'](store=dict(order=order, decline=({}, True), set_qty=write))
    f['proxy'].ProxyClient.post_verbose = staticmethod(r)
    if arm in ('broad', 'scoped'):
        # Isolated fixture-only contrast. All rows have the same owner.
        original = s.buyable
        def screened(i):
            v = s.rows[i]['stock']
            count_units = any('Stock counts individual units.' in t['function']['description'] for t in s.tools)
            if type(v) is int and (arm == 'broad' or count_units) and v < s.items[0].qty:
                return False
            return original(i)
        s.buyable = screened

    info = {}
    if preview:
        info.update(rescue=m._v16_rescue_plan(s), review=s.review_plan())
        assert not r.actions and not r.model_calls and cart == s.cart_lines == {'B100': q}
    if route == 'finish':
        if arm == 'rescue_first' or arm == 'strict_gain' and improves(m, s):
            m._v16_rescue(s)
        if not s.finished:
            s.finish()
    elif route == 'act':
        s.act('order', {})
    elif route == 'run_calls':
        s.run_calls([dict(id='order_call', function=dict(name='order', arguments='{}'))])
    else:
        raise ValueError(route)
    assert not s.broke and 0 <= s.left() == 10-len(r.actions) and not s.msg_used
    assert len(paid) <= 1 and set(r.actions) <= {'order', 'decline', 'set_qty'}
    expected = qualifying(c)
    result = 'decline' if 'decline' in r.actions else 'stop'
    if paid:
        assert len(paid[0][0]) == 1 and list(paid[0][0].values()) == [q]
        result = next(iter(paid[0][0]))
    ok = result in expected if expected else result == 'decline'
    wire = dict(result=result, ok=ok, actions=r.actions, writes=writes, models=r.model_calls,
                billed=paid[0][1] if paid else None, remaining=s.left(), empty=len(empty_attempts))
    return wire, info


def summarize(rows, arm):
    pair = [(row['native'], row[arm]) for row in rows]
    return dict(correct=sum(y['ok'] for x, y in pair),
                gains=sum(not x['ok'] and y['ok'] for x, y in pair),
                losses=sum(x['ok'] and not y['ok'] for x, y in pair),
                backorders=sum(bool((y['billed'] or {}).get('backordered')) for x, y in pair),
                wrong_declines=sum(y['result'] == 'decline' and not y['ok'] for x, y in pair),
                empty_attempts=sum(y['empty'] for x, y in pair),
                edits=sum(len(y['writes']) for x, y in pair),
                model_requests=sum(y['models'] for x, y in pair))


def run():
    f = load()
    rows, exemplars = {}, {}
    for c in cases():
        panel = c['panel']
        arms = ('native', 'broad', 'scoped') if panel in ('held', 'swap') else ('native', 'rescue_first', 'strict_gain')
        for route in (('finish', 'act', 'run_calls') if panel == 'held' else ('finish',)):
            result = {}
            diagnostics = {}
            for arm in arms:
                wire, _ = exercise(f, c, arm, route=route)
                other, info = exercise(f, c, arm, preview=True, route=route)
                assert wire == other, (c, arm, wire, other)
                result[arm] = wire
                diagnostics[arm] = info
            name = panel + ('/' + route if panel == 'held' else '')
            rows.setdefault(name, []).append(result)
            if panel == 'swap':
                one = c['rows'][1]['stock'] == 1
                assert result['native']['ok'] == (not one or c['kind'] == 'cartons')
                assert result['broad']['ok'] == (not one or c['kind'] == 'units')
                assert result['scoped']['ok']
                if c['units'] == 2 and one and c['cap'] == 18 and not c['reverse']:
                    exemplars['swap/' + c['kind']] = dict(expected=qualifying(c), outcomes=result)
            if panel == 'held':
                short = c['kind'] == 'units' and c['rows'][0]['stock'] == 1
                assert all(w['ok'] != short and w['result'] == 'B100' for w in result.values())
                if short:
                    assert diagnostics['scoped']['rescue'] == {'B101': 2}
                    if route == 'finish' and not c['reverse']:
                        exemplars['held'] = dict(expected=qualifying(c), proposed=diagnostics['scoped'], outcomes=result)
            if panel == 'objective':
                gained = c['cap'] == 11 and c['variant'] == 'better'
                assert result['native']['ok'] != gained and result['rescue_first']['ok'] and result['strict_gain']['ok']
                if gained:
                    assert diagnostics['native']['rescue'] == {'B101': 1}
                    if c['pick'] == 'most' and not c['reverse']:
                        exemplars['objective'] = dict(expected=qualifying(c), proposed=diagnostics['native'], outcomes=result)
                else:
                    assert result['native'] == result['strict_gain']
            if panel == 'tie interruption':
                assert result['native'] == result['strict_gain'] and result['native']['ok']
                assert result['rescue_first']['ok'] == (c['refused'] == 1)
                if c['refused'] == 2 and c['pick'] == 'most' and not c['reverse']:
                    exemplars[panel] = dict(expected=qualifying(c), outcomes=result)
    totals = {key: dict(n=len(batch), arms={arm: summarize(batch, arm) for arm in batch[0]})
              for key, batch in rows.items()}
    assert [v['n'] for v in totals.values()] == [96, 60, 8, 8, 8, 8]
    assert sha256(SOURCE.read_bytes()).hexdigest() == PIN
    return dict(sha256=PIN, panels=totals, examples=exemplars, previews_match=True,
                traces_sha256=sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest())


if __name__ == '__main__':
    print(json.dumps(run(), indent=2, sort_keys=True))
