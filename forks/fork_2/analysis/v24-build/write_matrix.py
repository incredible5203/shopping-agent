"""Direct state checks for mixed status, absent evidence and cart action shapes."""
from pathlib import Path
import runpy
import sys

f = runpy.run_path('forks/fork_2/analysis/v21-instruments/fixture_store.py')
agent = f['load'](str(Path(sys.argv[1]).resolve()))
a, b = 'p-core001', 'p-core002'
rows = [f['LIB']['listing'](a,'Cardigans',100,{}), f['LIB']['listing'](b,'Hoodies',70,{})]
ep = f['episode'](*agent, f['Store'](rows), [('cardigan','Cardigans',1,[]),('hoodie','Hoodies',1,[])])
name = ep.roles['cart']
schema = ep.schemas[name]
outcomes = [
    ({'ok': True}, True),
    ({'status': 'accepted', 'product_metadata': {'status': 'rejected'}}, True),
    ({'success': True, 'metadata': {}}, True),
    ({'result': {'metadata': {'status': 'success'}}}, True),
    ({'metadata': {'result': {'applied': False}}}, False),
    ({'status': 'pending', 'success': True}, False),
    ({'operation_status': 'unknown'}, False),
    ({'result_status': 'partial'}, False),
    ({'transaction': {}}, False),
    ({'operation': None}, False),
    ({'lines': [{'id': b, 'qty': 1, 'operation_status': 'unknown'}]}, False),
    ({'lines': [{'id': b, 'qty': 1, 'status': 'refused'}]}, False),
    ({'status': None}, False),
    ({'status': 'no verdict'}, False),
    (None, False)
]
case_count = 0
for mode, props, args, expected in [
    ('add', {'item':{'type':'string'}, 'qty':{'type':'integer', 'minimum':1}}, {'item':a, 'qty':2}, {a:3}),
    ('set', schema['properties'], {'item_id':a,'quantity':2}, {a:2}),
    ('delete', schema['properties'], {'item_id':a,'quantity':0}, {}),
    ('replace', {'rows':{'type':'array','items':{'type':'object'}}}, {'rows':[{'item':b,'qty':1}]}, {b:1})
]:
    for raw, accepted in outcomes:
        store = f['Store'](rows)
        e = f['episode'](*agent, store, [('cardigan','Cardigans',1,[]),('hoodie','Hoodies',1,[])], cart=[(a,1)])
        e.schemas[name] = dict(type='object',properties=props)
        ok = e.note_cart(name, args, raw)
        assert ok is accepted, (mode, raw, ok)
        assert e.cart_lines == (expected if accepted else {a:1}), (mode, raw, e.cart_lines)
        if e.pending_write:
            assert e.checkout_quote_pending and e.payment_receipt is None and e.checkout_permission is None
            assert e.checkout_quote_cart() == expected
        case_count += 1
print(case_count, 'mutation state cases passed')
