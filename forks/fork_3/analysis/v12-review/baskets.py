"""Public two-item mock. Compare native finish with paired carts and limits."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parents[1]
PIN = '9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3'
FILES = {'v10-review/limits.py': '8cfb95e63a1e9a403416a45886867c56343f49de4fbda2036c225bd6ce49e435',
         'v4-build/guard_fixtures_v4.py': 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
         'v3-build/guard_fixtures_v3.py': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47'}


def panel(f, name, cap, strict, *, cheaper='available', reverse=False, steps=10, preview=False):
    s = f['basket']()
    s.cart_lines['C200'] = 1
    bound = 'less than' if strict else 'at most'
    s.request = (f'Buy a red bowl and a blue cup. Spend {bound} {cap} US cents in total. '
                 'If unavailable, end without buying.')
    s.budget = cap
    s.brief.update(budget_unit='US cents', budget_scope='total')
    s.max_steps = s.step + steps
    s.lead_items = {'1':['B100'], '2':['C200']}
    if cheaper != 'absent':
        attrs = dict(s.rows['B100']['properties'])
        if cheaper == 'wrong color':
            attrs['color'] = 'green'
        s.full['B102'] = s.rows['B102'] = dict(s.rows['B100'], sku='B102', price=9,
                                               stock=cheaper != 'sold', properties=attrs)
        s.seen_order.append('B102')
        s.lead_items['1'].append('B102')
        if cheaper == 'held':
            del s.cart_lines['B100']
            s.cart_lines['B102'] = 1
    if reverse:
        s.seen_order.reverse()
        s.lead_items['1'].reverse()
    # These listings use integer cents, exact colors, fixed quantities and no fees.
    # This is an independent feasibility witness for this mock only.
    valid = []
    for i, row in s.rows.items():
        amount = row['price'] + s.rows['C200']['price']
        if (row['category']=='bowl' and row['properties']['color']=='red' and row['stock']
                and (amount < cap if strict else amount <= cap)):
            valid.append([i, amount])
    before = dict(s.cart_lines)
    cart = before.copy()
    changes, bills = [], []
    def write(a):
        changes.append(dict(a))
        if a['qty']:
            cart[a['sku']] = a['qty']
        else:
            cart.pop(a['sku'], None)
        return dict(lines=[dict(sku=i, qty=q) for i,q in cart.items()]), False

    def buy(a):
        amount = sum(s.rows[i]['price']*q for i,q in cart.items())
        bills.append(amount)
        assert any(cart == {i:1, 'C200':1} and amount == cost for i,cost in valid)
        return dict(charged=amount), True

    router = f['Router'](store=dict(set_qty=write, order=buy, decline=({},True)))
    f['proxy'].ProxyClient.post_verbose = staticmethod(router)
    observed = {}
    if preview:
        observed.update(limit=s.price_limit(), review=s.review_plan(), rescue=f['m']._v16_rescue_plan(s))
        assert not router.actions and s.left()==steps and s.cart_lines==before
    s.finish()
    assert s.finished and 0 <= s.left() == steps-len(router.actions)
    assert len(bills) <= 1 and not s.msg_used
    wire = dict(actions=router.actions, edits=changes, bills=bills, model_calls=router.model_calls,
                remaining=s.left(), rescue_entered=bool(s.__dict__.get('v16_rescued')), cart=cart)
    return dict(case=name, bound=bound, cents=cap, steps=steps, initial=before,
                feasible=valid, observed=observed, wire=wire)


def run(path):
    assert __debug__ and sha256(path.read_bytes()).hexdigest()==PIN
    for src, pin in FILES.items():
        assert sha256((BASE/src).read_bytes()).hexdigest()==pin
    f = runpy.run_path(str(BASE/'v10-review/limits.py'))['load'](path, PIN)
    rows = {}
    for case, cap, strict, kwargs in [
            ('strict',21,True,{}), ('reversed',21,True,dict(reverse=True)),
            ('equivalent',20,False,{}), ('already cheaper',21,True,dict(cheaper='held')),
            ('equality allowed',21,False,{}), ('strict higher',22,True,{}),
            ('no qualifying amount',20,True,{}), ('missing',21,True,dict(cheaper='absent')),
            ('sold',21,True,dict(cheaper='sold')), ('wrong color',21,True,dict(cheaper='wrong color')),
            ('four strict',21,True,dict(steps=4)), ('four equivalent',20,False,dict(steps=4)),
            ('three equivalent',20,False,dict(steps=3))]:
        a = panel(f,case,cap,strict,**kwargs)
        b = panel(f,case,cap,strict,preview=True,**kwargs)
        assert a['wire']==b['wire']
        rows[case] = b
    for case in ('strict','reversed','four strict'):
        row = rows[case]
        assert row['feasible']==[['B102',20]] and row['wire']['actions']==['decline']
        assert row['observed']['limit'] and row['observed']['review']==row['observed']['rescue']==row['initial']
    for case in ('equivalent','four equivalent'):
        assert rows[case]['wire']['actions']==['set_qty','set_qty','order']
        assert rows[case]['wire']['bills']==[20]
    assert rows['already cheaper']['wire']['bills']==[20]
    for case in ('equality allowed','strict higher'):
        assert rows[case]['wire']['bills']==[21] and not rows[case]['wire']['edits']
    for case in ('no qualifying amount','missing','sold','wrong color'):
        assert not rows[case]['feasible'] and not rows[case]['wire']['bills']
    assert rows['no qualifying amount']['wire']['edits']
    assert not rows['three equivalent']['wire']['edits']
    assert sha256(path.read_bytes()).hexdigest()==PIN
    return dict(sha256=PIN, previews_match_native_wire=True, rows=rows)


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
