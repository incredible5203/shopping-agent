"""Public contract pairs for two exact checkout files. Run with python3 -I -B."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[6] / 'local-runs/anthony-2026-12-16'
FIXTURE = HERE.parents[1] / 'v10-build/d30/probes.py'
HASHES = {
    'v9': '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10',
    'v10': '08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb',
    'public': 'd91a7b764046501c30cf3702b017da05ecb7a1452237203f87d5c08adba38a0c',
}


def load(name, path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == HASHES[name], path
    spec = importlib.util.spec_from_file_location('paired_'+name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fixture = load('public', FIXTURE)
agents = {v: load(v, LAB/f'f3{v}/checkout/agent.py') for v in ('v9', 'v10')}
NO_EXTRA = 'The listed unit price includes all charges. There are no additional charges or deductions.'
FEE = 'The handling fee adds 3 US dollars once to the listed cart amount. The grand total includes this fee.'
RATE = ('discount_percent gives the percentage off the listed amount, before payment. '
        'A discount of 5 percent on 12 US dollars saves 0.60 US dollars. No other charges apply.')
FIXED = 'discount is an absolute amount in US dollars deducted once from the listed price. No other charges apply.'
BASE = {'sku':'L318', 'qty':1}
QUOTED = {**BASE, 'price':12}
ADD = {'handling_fee':3, 'grand_total':15}


def response(extra=None, priced=True):
    return {'lines':[QUOTED if priced else BASE], **(extra or {})}


def pairs():
    metadata = [
        ('second_table', 'Recommendations list accessories outside the cart.',
         {'recommendations':[{'title':'mirror'}]}),
        ('shipping', 'Shipping is a date label for dispatch.', {'shipping':'today'}),
        ('tax_included', 'The tax_included flag records whether tax is already included.', {'tax_included':True}),
        ('tax_rate', 'tax_rate is the fractional tax rate already included in every price.', {'tax_rate':0.07}),
        ('reference', 'revision is a warehouse software release identifier independent of pricing.', {'revision':'winter'}),
    ]
    for name, description, extra in metadata:
        yield name, NO_EXTRA+' '+description, 12, response(extra), response()
    yield 'unpriced_table', NO_EXTRA+' Notes are packing instructions.', 12, response(
        {'notes':[{'text':'Fragile'}]}, False), response(priced=False)
    yield 'fee_nested', FEE+' The binding charges and grand total may be grouped in billing.', 15, response(
        {'billing':ADD}, False), response(ADD, False)
    yield 'fee_nested_with_price', FEE+' The binding charges and grand total may be grouped in billing.', 15, response(
        {'billing':ADD}), response(ADD)
    yield 'fee_table', FEE+' Recommendations are outside the cart.', 15, response(
        {**ADD,'recommendations':[{'title':'mirror'}]}), response(ADD)
    yield 'discount_rate', RATE+' If supplied instead, discount is its exact US dollar equivalent.', 11.4, response({'discount_percent':5}), response({'discount':0.60})
    yield 'cash_discount', FIXED, 7, response({'discount':5}), response({'discount':5})
    yield 'count', NO_EXTRA+' total_items counts individual units.', 12, response(
        {'total_items':1}, False), response(priced=False)
    yield 'currency', NO_EXTRA+' Every price and total is denominated in USD.', 12, response(
        {'total_usd':12}), response({'total':12})


def trial(m, description, obs, budget, unit, mode, use_view, route, observe=True):
    request = f'Buy one lamp. My budget is {budget} USD for the whole order. Decline if over budget.'
    cols = dict(sku=dict(type='string'), qty=dict(type='integer'))
    params = cols if mode == 'flat' else dict(items=dict(type='array',items=dict(
        type='object',properties=cols,required=['sku','qty'])))
    tool = fixture.tool
    doc = 'Return all current cart lines and any charges in US dollars. '+description
    tools = [tool('search','List all matching goods with unit prices in US dollars.',query=dict(type='string')),
             tool('set_qty', 'Set quantity in cart. '+doc, **params),
             tool('place_order','Purchase the current cart in US dollars. '+description),
             tool('decline','Decline this shopping request without placing an order.')]
    if use_view:
        tools.append(tool('read_cart',doc))
    policy = dict(query=request, tools=tools, max_steps=12)
    s = m.Cairn({'environment': {'binding': {}, 'policy_view': policy}})
    s.items = [m.Item('lamp', 'lamp', 1, [])]
    s.roles = dict(search='search', cart='set_qty', buy='place_order', refuse='decline')
    if use_view:
        s.roles['cart_view'] = 'read_cart'
    s.price_key, s.stock_key, s.id_key = 'price', 'stock', 'sku'
    s.brief = dict(budget_unit=unit, budget_scope='total')
    s.budget, s.env_gap = budget, 0
    row = dict(sku='L318', category='lamp', price=12, stock=True)
    fixture.wire = []
    fixture.answers = {'search':(dict(items=[row],complete=True), False),
                       'set_qty':(response(priced=False) if use_view else obs, False),
                       'read_cart':(obs,False), 'place_order':({},True), 'decline':({},True)}
    lines = []
    def trace(frame, event, arg):
        if frame.f_code is s.read_bill.__func__.__code__:
            if event == 'return':
                lines.append(frame.f_lineno)
            return trace
    def call(name, args):
        return s.run_calls([dict(id=name,function=dict(name=name,arguments=args))])
    call('search',dict(query='lamp'))
    assert 'L318' in s.rows
    sys.settrace(trace if observe else None)
    try:
        call('set_qty', BASE if mode=='flat' else dict(items=[BASE]))
        if use_view:
            call('read_cart',{})
    finally:
        sys.settrace(None)
    assert s.cart_lines == {'L318':1} and not s.incidents, (s.cart_lines, fixture.wire)
    assert [a['name'] for a in fixture.wire] == ['search','set_qty']+(['read_cart'] if use_view else [])
    invoice = getattr(s,'invoice',None)
    before = dict(read_bill_returns=lines, invoice=invoice, faults=s.buy_faults(), price_limit=s.price_limit()) if observe else {}
    if route=='request':
        call('place_order',{})
    if not s.finished:
        s.finish()
    terms = [a['name'] for a in fixture.wire if a['name'] in ('place_order','decline')]
    assert len(terms)<=1
    result = dict(**before, wire=fixture.wire, result=terms[0] if terms else 'stop')
    if observe:
        native = trial(m, description, obs, budget, unit, mode, use_view, route, False)
        assert native['wire'] == result['wire'], (native, result)
    return result


def run():
    data = {}
    counts = Counter()
    for name, doc, due, raw, projected in pairs():
        unit = 'US dollars' if name=='currency' else 'USD'
        cells = {}
        for budget in (due, int(due-0.01)):
            expect = 'decline' if budget<due else 'place_order'
            for mode,view,route in [('flat',False,'finish'),('array',False,'finish'),
                                    ('flat',True,'finish'),('flat',False,'request')]:
                key = f"{budget}/{mode}/{'view' if view else 'mutation'}/{route}"
                results = {v:trial(m,doc,raw,budget,unit,mode,view,route) for v,m in agents.items()}
                results['projected'] = trial(agents['v10'],doc,projected,budget,unit,mode,view,route)
                check = results['projected']
                assert check['result'] == expect
                assert check['invoice'].get('due', 12) == due
                assert not results['v9']['read_bill_returns']
                cells[key] = dict(expected=expect,**results)
                for v,r in results.items():
                    counts[v+'_'+expect+'_'+r['result']] += 1
        data[name] = dict(contract=doc,raw_response=raw,
                          projected_response=projected,payable=due,budget_unit=unit,trials=cells)
    guards = {}
    for key,extra in {
        'currency_conflict': {'currency':'EUR'},
        'stale_quote': {'stale':True},
        'disagreeing_total': {'handling_fee':3, 'grand_total':12},
        'unresolved_fee': {'handling_fee':'pending'},
    }.items():
        doc = 'Require a current and consistent US dollar cart quote including all mandatory charges before purchase.'
        answers = {v:trial(m,doc,response(extra),15,'USD','flat',False,'finish') for v,m in agents.items()}
        assert answers['v10']['result'] != 'place_order'
        guards[key] = dict(contract=doc,cap=15,raw_response=response(extra),expected='withhold',**answers)
    print(counts)
    report = dict(hashes=HASHES, counts_by_version_expected_observed=counts, groups=data,
                  guards=guards, traced_and_untraced_wires_equal=True)
    (HERE/'evidence.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    run()
