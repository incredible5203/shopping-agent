"""Forward purchase checks against an isolated scripted store with a stale catalog.

Run from private/oro with python3 -I -B payable_tests.py AGENT.py SHA256 OUT.json.
The fixture supplies the agent and a local transport. Only the script knows
the expected decision, independently of any internal price representation.
"""
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys

FIXTURE = Path(__file__).resolve().parents[1] / 'v4-build/guard_fixtures_v4.py'


def cases():
    yield 'higher', True, {}
    yield 'lower', True, dict(price=8, cap=18)
    yield 'total cap', False, dict(cap=24)
    yield 'item cap', False, dict(limit=14)
    yield 'item cap exact', True, dict(limit=15)
    yield 'zero item cap', False, dict(limit=0)
    yield 'goal quantity', False, dict(limit=29, units=2)
    yield 'unit limit', True, dict(each=True, units=2, cap=15)
    yield 'unknown charge', False, dict(hidden=True)
    yield 'conflicting total', False, dict(total=26)
    yield 'fee over limit', False, dict(fee=2, cap=26)
    yield 'fee exact', True, dict(fee=2, cap=27)
    yield 'changed variant', False, dict(variant=True)
    yield 'wrong quantity', False, dict(mismatch=True)
    yield 'partial', False, dict(partial=True)
    yield 'same variant', True, dict(known_variant=True)
    yield 'variant changes later', False, dict(known_variant=True, later_variant=True)
    yield 'same currency', True, dict(same_currency=True)
    yield 'fourteen is above catalog but under payable', True, dict(rank=True)
    yield 'no cheaper fit', True, dict(rank=True, price=13)
    yield 'goal cap per unit', True, dict(limit=15, units=2, goal_each=True)
    yield 'unit changes later', False, dict(same_currency=True, later_unit=True)
    yield 'conflicting currency', False, dict(currency=True)
    yield 'same named fee with inconsistent total', False, dict(fee=1, total=25)
    yield 'price changed after approval', False, dict(approval=True)
    yield 'renewed approval', True, dict(approval=True, renew=True)
    yield 'new refusal', False, dict(again=True)
    yield 'cart revision', False, dict(edited=True)
    yield 'conflicting second receipt', False, dict(conflict=True)


def trial(f, route, case, allow, opt):
    s, m = f['basket'](), f['m']
    units, price = opt.get('units', 1), opt.get('price', 15)
    s.cart_lines['C200'] = s.items[1].qty = units
    s.budget = 45
    s.brief.update(budget_unit='US cents', budget_scope='each' if opt.get('each') else 'total')
    if 'limit' in opt:
        s.request = ('For the red bowl I can spend 10 US cents. Also, for the blue cup '
                     f'I can spend {opt["limit"]} US cents.')
        if opt.get('goal_each'):
            s.request = s.request[:-1] + ' each.'
    if opt.get('known_variant'):
        s.rows['C200']['variant'] = 'small'
    if opt.get('approval'):
        s.process = [dict(when='order', step='Ask for approval before ordering', messages=1)]
        s.approved_sig = m._cart_sig(s)
    tool = f['tool']('read_cart')
    tool['function']['description'] = 'Read the whole cart and its payable total.'
    s.tools.append(tool)
    s.schemas['read_cart'] = tool['function']['parameters']
    s.roles['cart_view'] = 'read_cart'
    lines = [dict(item_id='B100', quantity=1, price=10),
             dict(item_id='C200', quantity=units + int(bool(opt.get('mismatch'))), price=price)]
    if opt.get('variant'):
        lines[1]['variant'] = 'large'
    if opt.get('known_variant'):
        lines[1]['variant'] = 'small'
    invoice = dict(lines=lines, total=opt.get('total', 10 + units * price + opt.get('fee', 0)))
    if opt.get('fee'):
        invoice['shipping_fee'] = opt['fee']
    if opt.get('same_currency'):
        invoice['currency'] = 'US cents'
    if opt.get('currency'):
        invoice['currency'] = 'EUR'
    if opt.get('partial'):
        invoice['partial'] = True
    orders = []

    def order(args):
        orders.append(s.step)
        if len(orders) == 1 or opt.get('again') and len(orders) == 2:
            return dict(refusal=['A price changed since this cart was selected.']), False
        return dict(done=True), True

    router = f['Router'](store=dict(order=order, read_cart=lambda _: (invoice, False)))
    f['proxy'].ProxyClient.post_verbose = router
    s.act('order', {})
    assert len(orders) == 1 and not s.finished, case
    s.budget = opt.get('cap', None)
    if not opt.get('hidden'):
        s.act('read_cart', {})
    if opt.get('conflict'):
        invoice['lines'][1]['price'] += 1
        invoice['total'] += units
        s.act('read_cart', {})
    if opt.get('edited'):
        s.cart_at = s.step + 1
        s.step += 1
    # A subsequent product page gets absorbed into the normal catalog.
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
        assert ('C205' in hint) == (price > 14), (case, hint)
        if price > 14:
            # Exercise the ranked choice through a normal replacement in the mock store.
            def edit(args):
                lines[:] = [r for r in lines if r['item_id'] != args['sku']]
                if args['qty']:
                    lines.append(dict(item_id=args['sku'], quantity=args['qty'], price=14))
                invoice['total'] = sum(r['quantity'] * r['price'] for r in lines)
                return invoice, False
            router.store['set_qty'] = edit
            for key, qty in [('C200', 0), ('C205', 1)]:
                args = dict(sku=key, qty=qty)
                reply = s.act('set_qty', args)
                assert s.cart_took('set_qty', args, reply['observation'])
                s.note_cart('set_qty', args)
            assert set(s.cart_lines) == {'B100', 'C205'}
    if opt.get('renew'):
        s.approved_sig = m._cart_sig(s)
    if opt.get('again') and s.price_of('C200') == price:
        s.act('order', {})
        assert len(orders) == 2 and not s.finished
    s.max_steps = s.step + 1
    before = len(router.actions)
    if route == 'direct':
        s.act('order', {})
    else:
        s.run_calls([dict(id='end', function=dict(name='order', arguments='{}'))])
    sent = router.actions[before:]
    expected = ['order'] if allow else []
    return dict(case=case, route=route, expected=expected, sent=sent,
                success=sent == expected and bool(s.finished) == allow,
                catalog=s.rows['C200']['price'], price=s.price_of('C200'),
                actions=router.actions, faults=vars(s).get('c0_faults', []))


def main(source, expected, output):
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    assert digest(source) == expected
    sys.argv = [sys.argv[0], str(source.resolve())]
    f = runpy.run_path(str(FIXTURE), run_name='payable_fixture')
    rows = [trial(f, route, *spec) for route in ('direct', 'model') for spec in cases()]
    failed = [r['case'] + '/' + r['route'] for r in rows if not r['success']]
    result = dict(sha256=expected, reader=digest(Path(__file__)), fixture=digest(FIXTURE),
                  count=len(rows), failed=failed, tests=rows)
    assert digest(source) == expected
    with output.open('x') as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')
    print(len(rows) - len(failed), '/', len(rows), failed)
    return int(bool(failed))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions required')
    sys.exit(main(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])))
