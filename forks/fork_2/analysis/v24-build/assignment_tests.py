"""Small independent assignment oracle and end-to-end controls. From private/oro, pass the candidate path."""
from collections import Counter
import hashlib
from itertools import permutations, product
import json
from pathlib import Path
import runpy
import sys
import time

src = Path(sys.argv[1]).resolve()
pin = hashlib.sha256(src.read_bytes()).hexdigest()
fx = runpy.run_path('forks/fork_2/analysis/v21-instruments/fixture_store.py')
agent = fx['load'](str(src))
allocate = agent[0]._allocate
counts = Counter()
failures = []


def emit(case, expected, actual, **details):
    row = dict(case=case, expected=expected, actual=actual, ok=expected == actual, **details)
    print(json.dumps(row, sort_keys=True))
    counts['cart'] += 1
    counts['cart_passed'] += row['ok']
    if not row['ok']:
        failures.append(case)


def oracle(supply, demand, options, distinct):
    """Enumerate assignments of physical units for small cases only."""
    a, b = tuple(supply), tuple(demand)
    if sum(supply.values()) != sum(demand.values()):
        return False
    if distinct:
        return len(a) == len(b) and any(
            all(owner in options[i] and supply[i] == demand[owner] for i, owner in zip(a, owners))
            for owners in permutations(b))
    units = [i for i in a for q in range(supply[i])]
    left = demand.copy()
    def assign(k):
        if k == len(units):
            return not any(left.values())
        for owner in options[units[k]]:
            if left[owner]:
                left[owner] -= 1
                found = assign(k+1)
                left[owner] += 1
                if found:
                    return True
        return False
    return assign(0)


def exhaustive():
    for m, n in product(range(1,4), repeat=2):
        names = 'abc'[:m]
        owners = range(1,n+1)
        options = [tuple(k for k in owners if mask & (1 << (k-1))) for mask in range(1 << n)]
        for groups in product(options, repeat=m):
            candidates = dict(zip(names, groups))
            for q in product((1,2), repeat=m+n):
                lines = dict(zip(names,q[:m]))
                demand = dict(zip(owners,q[m:]))
                for separate in (False, True):
                    expected = oracle(lines,demand,candidates,separate)
                    actual = allocate(lines,demand,candidates,separate)
                    assert actual is expected, (lines,demand,candidates,separate,expected,actual)
                    counts['oracle'] += 1
    huge = 10**80
    for separate in (False, True):
        for groups, want in [({'x':[1,2],'y':[1]},True),({'x':[1],'y':[1]},False)]:
            # The capacities should be handled as counts even when the quantities dwarf memory.
            assert allocate({'x':huge,'y':huge+1},{1:huge+1,2:huge},groups,separate) is want
            counts['extreme'] += 1


def trial(name, good, *, colors=('blue','white'), cats=('Cardigans','Cardigans'), stock=(2,2),
          titles=('Wool cardigan','Wool cardigan'), held=(2,1), requested=(2,1),
          prices=(100,100), terms=('color: blue','color: white'), extra=False,
          query='Buy two blue cardigans and one white cardigan.', correction=None, reverse=False):
    listing = fx['LIB']['listing']
    ids = ['p-a00001','p-b00002','p-c00003']
    rows = []
    for i, (color,cat,qty,price,title) in enumerate(zip(colors,cats,stock,prices,titles)):
        row = dict(listing(ids[i], cat or 'Cardigans', price, {'color': color, 'material':'wool'}),
                   title=title, in_stock=qty)
        if cat is None:
            del row['category']
        rows.append(row)
    items = [('cardigan', 'Cardigans', q, [v] if v else []) for q,v in zip(requested,terms)]
    if extra:
        row = listing(ids[2], 'Hoodies', 50, {'material':'cotton','color':'black'})
        rows.append(row)
        items.append(('hoodie','Hoodies',1,['material: cotton']))
        held += (1,)
        query += ' Also buy a cotton hoodie.'
    if reverse:
        rows.reverse()
    store = fx['Store'](rows)
    ep = fx['episode'](*agent,store,items,budget=1500,steps=14)
    ep.request = query
    ep.brief['budget_unit'] = 'US cents'
    want = {i:q for i,q in zip(ids, held) if q}
    if reverse:
        want = dict(reversed(list(want.items())))
    assert ep.run_cart(want, [], 1) and store.cart == want
    if correction:
        key, value = correction
        store.listings[ids[0]][key] = value
        if key == 'in_stock':
            ep.observe(ep.roles['open'],store.listings[ids[0]])
        else:
            assert ep.act(ep.roles['cart_view'], {}) is not None
    groups = ep.line_owners(want)
    mapping = ep.line_items()
    result = ep.assignments_fit(want)
    ep.bare_finish()
    reason = next((row.get('why') for row in ep.trace if row.get('kind') == 'checkout_blocked'), None)
    state = store.ended or ('unfinished', {})
    charges = [int(c.split()[1]) for c in store.calls if c.startswith('checkout ')]
    total = sum(store.listings[i]['price'] * q for i,q in want.items())
    expected = ['bought',want,[total]] if good else ['declined',{},[]]
    assert not ep.model_rows and ep.left() >= 0
    emit(name, expected, [*state,charges], original_lines=want, groups=groups,
         selected=mapping, feasible=result, hold=reason, calls=store.calls)


def cases():
    for reverse in (False,True):
        trial('valid reordered '+str(reverse),True,reverse=reverse)
        trial('invalid reordered '+str(reverse),False,reverse=reverse,colors=('green','green'))
    trial('valid identical compatible, distinct',True,terms=('material: wool',)*2,query='Buy two of one wool cardigan and one of a different wool cardigan.')
    trial('valid price assignment',True,terms=('price: at most 120 US cents','price: under 100 US cents'),prices=(120,90),query='Buy two cardigans up to 120 cents each and one under 100 cents.')
    trial('invalid strict cap',False,terms=('price: at most 120 US cents','price: under 100 US cents'),prices=(120,100),query='Buy two cardigans up to 120 cents each and one under 100 cents.')
    trial('restock',True,stock=(1,2),correction=('in_stock',2))
    trial('late shortage',False,stock=(2,2),correction=('in_stock',1))
    trial('price increased',False,terms=('price: at most 100 US cents','price: at most 100 US cents'),prices=(90,100),correction=('price',150),query='Buy three cardigans for at most 100 cents each.')
    trial('price corrected',True,terms=('price: at most 100 US cents','price: at most 100 US cents'),prices=(130,100),correction=('price',90),query='Buy three cardigans for at most 100 cents each.')
    trial('all uncategorized, wrong colors',False,cats=(None,None),colors=('green','green'))
    trial('all uncategorized, missing quantity',False,cats=(None,None),held=(1,1))
    trial('all uncategorized, valid evidence',True,cats=(None,None))
    trial('partly uncategorized, wrong colors',False,cats=('Cardigans',None),colors=('green','green'))
    trial('unrelated category',False,cats=('Cardigans','Notebooks'),titles=('Wool cardigan','Notebook'))
    trial('mixed known and unknown, wrong colors',False,extra=True,cats=(None,None),colors=('green','green'))
    trial('mixed categories',True,extra=True)
    trial('mixed known and unknown, undersupplied',False,extra=True,cats=(None,None),held=(1,1))
    trial('mixed known and unknown, valid',True,extra=True,cats=(None,None))
    trial('mixed known and unknown, price',False,extra=True,cats=(None,None),terms=('price: at most 85 US cents',)*2,query='Buy three cardigans for at most 85 cents each.')
    trial('mixed known and unknown, sold out',False,extra=True,cats=(None,None),stock=(1,2))
    trial('anonymous missing quantity',False,cats=(None,None),held=(1,1),titles=('Blue wool overlayer','White wool overlayer'))
    trial('anonymous mismatched colors',False,cats=(None,None),colors=('green','green'),titles=('Green knit overlayer','Green wool overlayer'))
    trial('split interchangeable order',True,held=(1,2),colors=('blue','blue'),terms=('color: blue',)*2,
          query='Buy three blue cardigans in any combination.')
    trial('cannot split distinct demand',False,held=(1,2),terms=('color: blue','material: wool'),
          query='Buy two of one blue cardigan and one of a different wool cardigan.')
    trial('infeasible even though totals match',False,held=(1,2),colors=('blue','white'))
    trial('one SKU allowed, same product',True,held=(3,0),stock=(3,3),terms=('color: blue',)*2,
          query='Buy two blue cardigans and an extra one of the same product.')
    trial('two SKU forbidden, same product',False,held=(2,1),stock=(3,3),colors=('blue','blue'),terms=('color: blue',)*2,
          query='Buy two blue cardigans and an extra one of the same product.')
    trial('one SKU allowed, irrelevant term',True,held=(3,0),stock=(3,3),terms=('color: blue',)*2,
          query='Buy two blue cardigans and an extra blue one. Send separate receipts.')
    trial('one SKU forbidden, distinct products',False,held=(3,0),stock=(3,3),terms=('color: blue',)*2,
          query='Buy two blue cardigans and another one of a different blue cardigan.')


if __name__ == '__main__':
    print(json.dumps(dict(source=pin)))
    exhaustive()
    cases()
    print(json.dumps(dict(counts=counts,failures=failures)))
    assert pin == hashlib.sha256(src.read_bytes()).hexdigest()
    if failures and '--check' in sys.argv:
        raise SystemExit(1)
