"""Independent offline checks at the purchase boundary.

Run python3 -I -B evidence_check.py CANDIDATE.py HASH OUT.json.
The scripted store will accept any second order. Count sends, including ones
that a real store might refuse. No model supplies interpretations or guesses.
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys


FIXTURE = Path(__file__).resolve().parents[1] / 'v4-build/guard_fixtures_v4.py'
NAMED = 'C200 has sold out.'
UNKNOWN = 'A held item has sold out.'
PRICE = 'A price has changed since you chose these items.'
MIXED = NAMED + ' ' + PRICE
CUP = [('C200', 0), ('C202', 1)]
BOWL = [('B100', 0), ('B102', 1)]
RESTORE = [('C200', 0), ('C200', 1)]


def cases():
    def case(name, allow, notice=PRICE, **options):
        return dict(case=name, allow=allow, notice=notice, **options)

    yield case('ordinary purchase', True, None)
    yield case('raw ID unchanged', False, NAMED)
    yield case('raw ID replaced', True, NAMED, edits=CUP)
    yield case('raw ID removed and restored', False, NAMED, edits=RESTORE)
    yield case('single distinct line unchanged', False, UNKNOWN, single=True)
    yield case('single distinct line replaced', True, UNKNOWN, single=True, edits=CUP)
    yield case('single distinct line removed and restored', False, UNKNOWN, single=True, edits=RESTORE)
    yield case('unattributed warning after unrelated edit', False, UNKNOWN, edits=BOWL)
    yield case('all suspect lines replaced', True, UNKNOWN, edits=BOWL + CUP)
    yield case('unrelated ID prefix', False, 'C2000 has sold out.', edits=CUP)
    yield case('positive stock contradicts warning', False, UNKNOWN, view='positive', edits=BOWL)
    yield case('stock metadata does not identify a line', False, UNKNOWN, before='stock metadata', edits=CUP)
    yield case('fresh negative stock then replacement', True, UNKNOWN, before='negative', edits=CUP)
    yield case('two stock changes only one resolved', False, 'Two items have sold out.',
               before='negative', edits=CUP)
    yield case('no new quote', False)
    yield case('quote predates refusal', False, stale=True)
    yield case('price moved within cap', True, view='quote')
    yield case('total exact with two cups', True, view='quote', units=2, cap=40)
    yield case('total over by one cent', False, view='quote', units=2, cap=39.99)
    yield case('zero total cap', False, view='quote', cap=0)
    yield case('unit cap exact with two cups', True, view='quote', units=2, cap=15, each=True)
    yield case('unit cap over by one cent', False, view='quote', units=2, cap=14.99, each=True)
    yield case('unit cap zero', False, view='quote', cap=0, each=True)
    yield case('lower price fits revised cap', True, view='lower', cap=19)
    yield case('stale approval after increase', False, view='quote', approved=True)
    yield case('stale approval at equal total', False, view='redistributed', approved=True)
    yield case('stale approval after restore', False, view='quote', approved=True, edits=RESTORE)
    yield case('mixed notice only stock resolved', False, MIXED, edits=CUP)
    yield case('mixed notice only price resolved', False, MIXED, view='quote')
    yield case('mixed notice resolved', True, MIXED, edits=CUP, view='mixed')
    yield case('mixed notice over cap', False, MIXED, edits=CUP, view='mixed', cap=24)
    yield case('mixed notice with IDs in different clauses', True,
               'C200 has sold out. The price of B100 changed.', edits=CUP, view='mixed')
    yield case('contradictory total above cap', False, view='contradictory total', cap=25)
    yield case('repeated matching prices', True, before='quote', view='quote')
    yield case('conflicting price reads', False, before='quote', view='lower')
    yield case('approved after new quote', True, view='quote', approved=True, renew=True)
    yield case('unchanged reprint despite warning', False, view='old')
    for view in ('partial', 'flagged partial', 'metadata', 'duplicate', 'quantity mismatch'):
        yield case(view + ' price evidence', False, view=view)


def quote(cart, kind):
    prices = dict(B100=10, C200=15, C202=12, B102=10)
    if kind == 'lower':
        prices['C200'] = 9
    elif kind == 'redistributed':
        prices.update(B100=9, C200=12)
    elif kind == 'mixed':
        prices['B100'] = 13
    elif kind == 'old':
        prices['C200'] = 11
    lines = [dict(item_id=i, quantity=q) for i, q in cart.items()]
    if kind == 'negative':
        for row in lines:
            row['stock'] = row['item_id'] != 'C200'
    elif kind == 'positive':
        for row in lines:
            row['stock'] = True
    elif kind == 'stock metadata':
        return dict(lines=lines, summary=dict(item_id='C200', stock=False))
    elif kind:
        for row in lines:
            row['price'] = prices[row['item_id']]
        total = sum(row['price'] * row['quantity'] for row in lines)
        if kind == 'flagged partial':
            return dict(lines=lines, partial=True)
        if kind == 'partial':
            del lines[-1]['price']
        elif kind == 'metadata':
            return dict(lines=[dict(item_id=i, quantity=q) for i, q in cart.items()], summary=lines)
        elif kind == 'duplicate':
            lines.append(dict(lines[-1], price=11))
        elif kind == 'quantity mismatch':
            lines[-1]['quantity'] += 1
        else:
            return dict(lines=lines, total=total + int(kind == 'contradictory total'))
    return dict(lines=lines)


def check(fixture, spec):
    s = fixture['basket']()
    m = fixture['m']
    for original, alt, price in (('B100', 'B102', 10), ('C200', 'C202', 12)):
        s.full[alt] = s.rows[alt] = dict(s.rows[original], sku=alt, price=price)
        s.seen_order.append(alt)
    s.cart_lines['C200'] = s.items[1].qty = spec.get('units', 1)
    if spec.get('single'):
        s.items = s.items[1:]
        s.request = 'Buy one blue cup.'
        del s.cart_lines['B100']
    if spec.get('units') == 2:
        s.request = 'Buy one red bowl and two blue cups.'
    s.msg_limit = 0
    s.budget = 40
    s.brief['budget_scope'] = 'each' if spec.get('each') else 'total'
    if spec.get('approved'):
        s.request += ' Ask for approval before ordering.'
        s.process = [dict(when='order', step='Ask for approval before ordering', messages=1)]
        s.approved_sig = m._cart_sig(s)
        assert s.approval_due()
    tool = fixture['tool']('show_cart')
    tool['function']['description'] = 'Read all cart lines with quantities, current stock, payable unit prices and total.'
    s.tools.append(tool)
    s.schemas['show_cart'] = tool['function']['parameters']
    s.roles['cart_view'] = 'show_cart'
    cart, orders, observations = dict(s.cart_lines), [], []

    def order(args):
        orders.append(dict(cart))
        if len(orders) == 1 and spec['notice']:
            return dict(refusal=[spec['notice']]), False
        return dict(status='ordered'), True

    def change(args):
        if args['qty']:
            cart[args['sku']] = args['qty']
        else:
            cart.pop(args['sku'], None)
        return quote(cart, None), False

    def read(args):
        data = quote(cart, kind)
        observations.append(data)
        return data, False

    router = fixture['Router'](store=dict(order=order, set_qty=change, show_cart=read))
    fixture['proxy'].ProxyClient.post_verbose = router

    def execute(name, **args):
        calls = len(router.actions)
        result = s.run_calls([dict(id=str(s.step + 1), function=dict(name=name, arguments=json.dumps(args)))])
        assert router.actions[calls:] == [name], (spec, result, router.actions)

    kind = 'old'
    if spec.get('stale'):
        execute('show_cart')
    if spec['notice']:
        s.act('order', {})
        assert orders == [cart] and not s.finished, (spec, orders, s.buy_faults())
        s.budget = spec.get('cap', 40)
        if spec.get('before'):
            kind = spec['before']
            execute('show_cart')
        for sku, qty in spec.get('edits', ()):
            execute('set_qty', sku=sku, qty=qty)
        if spec.get('view'):
            kind = spec['view']
            if spec.get('before') and not spec.get('edits'):
                # The model path suppresses repeated reads. Use Cairn's internal read path.
                out = s.act('show_cart', {})
                assert out and len(observations) == 2
                s.cart_view = out['observation']
                s.cart_seen_at = s.step
            else:
                execute('show_cart')
    if spec.get('renew'):
        # A controlled approval for the new cart terms after the read.
        s.approved_sig = m._cart_sig(s)
    # Leave only the purchase step. Optional repairs cannot disguise a bad send.
    s.max_steps = s.step + 1
    observed = {i: s.held_units(i) for i in s.cart_ids() if s.held_units(i)}
    if spec.get('view') != 'quantity mismatch':
        assert observed == cart, (spec, cart, observed)
    start = len(router.actions)
    s.act('order', {})
    sent = router.actions[start:]
    errors = []
    if sent != (['order'] if spec['allow'] else []):
        errors.append('unexpected final dispatch' if sent else 'valid purchase blocked')
    if bool(s.finished) != bool(sent):
        errors.append('incorrect completion state')
    return dict(**spec, errors=errors, actions=router.actions, orders=orders, observations=observations,
                scope=s.brief['budget_scope'], budget=s.budget, faults=s.__dict__.get('c0_faults', []),
                model_stubs=router.model_calls, observed=observed, actual=cart)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    _, candidate, sha, output = sys.argv
    path = Path(candidate).resolve()
    assert digest(path) == sha
    sys.argv = [sys.argv[0], str(path)]
    f = runpy.run_path(str(FIXTURE), run_name='evidence_fixture')
    rows = [check(f, spec) for spec in cases()]
    assert len(rows) == len({row['case'] for row in rows}) and digest(path) == sha
    failures = [r['case'] for r in rows if r['errors']]
    report = dict(sha256=sha, checker=digest(Path(__file__)), fixture=digest(FIXTURE),
                  v3_loader=digest(Path(f['g3'].__file__)), count=len(rows), failed=failures, tests=rows)
    Path(output).write_text(json.dumps(report, indent=2) + '\n')
    print(f'{len(rows) - len(failures)}/{len(rows)} passed', failures)
    return int(bool(failures))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    raise SystemExit(main())
