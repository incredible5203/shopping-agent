"""Public contract probes. Run with python3 -I -B probes.py V9_PATH V10_PATH."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import types

HASHES = {
    'v9': '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10',
    'v10': '17081e984d4a28d6b9295f2b0588572caaf3edd0e43042df1b181deeaf8f69ae',
}

class FakeClient:
    def __init__(self, *a, **kw):
        self.timeout = 20
        self.max_retries = 1

    def post_verbose(self, path, body):
        if path == '/environment/call':
            action = body['action']
            wire.append(action)
            obs, end = answers[action['name']]
            data = dict(step=body['step'], observation=obs, finished=end)
        else:
            data = {'choices':[{'message':{'content':'{}'}}], 'usage':{'cost':0.0}}
        return types.SimpleNamespace(data=data, error=None)

stub = types.ModuleType('src.agent.proxy_client')
stub.ProxyClient = FakeClient
sys.modules[stub.__name__] = stub


def load(label, path):
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == HASHES[label]
    spec = importlib.util.spec_from_file_location('public_probe_' + label, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def tool(name, doc, **props):
    schema = dict(type='object', properties=props, required=list(props), additionalProperties=False)
    return dict(type='function', function=dict(name=name, description=doc, parameters=schema))


def run(m, *, extra=None, reason=None, supply=False, method='place_order', price=12, budget=None, unit='USD', quote=True, array=False, merchant=False, purchase_doc=False):
    global wire, answers
    wire = []
    nofit = reason is not None
    query = 'Buy one lamp. If none are available, decline.'
    if budget is not None:
        query += f' My budget is {budget} USD for the whole order. Decline if over budget.'
    cols = dict(sku=dict(type='string'), qty=dict(type='integer'))
    params_cart = dict(items=dict(type='array', items=dict(type='object',properties=cols,required=['sku','qty']))) if array else cols
    params = {} if not nofit else {'reason':dict(type='string', minLength=1, description=reason)}
    if merchant:
        params['merchant_reference'] = dict(type='string', minLength=1, description='Preserve the merchant reference exactly as supplied.')
    order_doc = ('Purchase' if purchase_doc else 'Complete purchase of') + ' the current cart at the displayed US dollar prices. No extra fees.'
    tools = [tool('search', 'List all matching goods with final unit prices in US dollars.', query=dict(type='string')),
             tool('set_qty', 'Set quantity in cart and return all lines. Prices in US dollars include all charges. Total quantity counts units.',
                  **params_cart),
             tool(method, order_doc),
             tool('decline', 'Decline this shopping request without placing an order.', **params)]
    view = dict(query=query, tools=tools, max_steps=12)
    s = m.Cairn({'environment': {'binding': {}, 'policy_view': view}})
    s.items = [m.Item('lamp', 'lamp', 1, [])]
    s.roles = dict(search='search', cart='set_qty', buy=method, refuse='decline')
    s.price_key, s.stock_key, s.id_key = 'price', 'stock', 'sku'
    s.brief = dict(budget_unit=unit, budget_scope='total')
    s.budget = budget
    if supply:
        s.brief['refuse_args'] = {'reason':'No lamps are available.'}
    if merchant:
        s.brief.setdefault('refuse_args', {})['merchant_reference'] = 'QX-718'
    s.env_gap = 0
    row = dict(sku='L318', category='lamp', price=price, stock=True)
    line = dict(sku='L318', qty=1)
    if quote:
        line['price'] = price
    answers = {'search':(dict(items=[] if nofit else [row], complete=True),False),
               'set_qty':(dict(lines=[line],**(extra or {})),False),
               method:({},True), 'decline':({},True)}
    def call(name, args):
        return s.run_calls([dict(id=name,function=dict(name=name,arguments=args))])
    if not nofit:
        call('search',dict(query='lamp'))
        assert 'L318' in s.rows, (s.rows,wire)
        target = dict(sku='L318',qty=1)
        result = call('set_qty', dict(items=[target]) if array else target)
        assert s.cart_lines == {'L318':1}, (result, s.cart_lines, wire)
    point = dict(budget=s.budget, price_limit=s.price_limit(), cart=dict(s.cart_lines), invoice=getattr(s,'invoice',None),
                 faults=[] if nofit else s.buy_faults(), buy=s.ending(method,{}),
                 decline=s.quiet('decline',s.ending_args('refuse')))
    s.finish()
    terminal = wire[-1] if s.finished else None
    blocked = not terminal or (merchant and terminal['args'].get('merchant_reference') != 'QX-718')
    expected = 'decline' if nofit or (budget is not None and price > budget) else method
    return dict(before_finish=point, wire=wire, finished=s.finished, expected=expected,
                valid=not blocked and terminal['name']==expected)


CASES = {
    'plain': {},
    'money_total':dict(extra=dict(total=12)),
    'count_total':dict(extra=dict(total_quantity=1)),
    'money_and_count':dict(extra=dict(total=12,total_quantity=1)),
    'count_only':dict(extra=dict(total_quantity=1), quote=False),
    'unpriced_lines':dict(quote=False),
    'array_money_total':dict(array=True, extra=dict(total=12)),
    'array_count_total':dict(array=True, extra=dict(total_quantity=1)),
    'over_cap_unpriced_lines':dict(budget=5,quote=False),
    'over_cap_count_only':dict(budget=5,extra=dict(total_quantity=1),quote=False),
    'over_cap_money_total':dict(budget=5,extra=dict(total=12),quote=False),
    'purchase_verb':dict(method='complete_purchase'),
    'purchase_doc':dict(method='complete_purchase', purchase_doc=True),
    'reason_empty':dict(reason=''),
    'reason_supplied':dict(reason='', supply=True),
    'reason_merchant_complete':dict(reason='', supply=True, merchant=True),
    'reason_merchant_partial':dict(reason='', merchant=True),
    'reason_merchant_visible':dict(reason='Explain to the customer why the order is declined.', merchant=True),
    'reason_customer':dict(reason='Explain to the customer why the order is declined.'),
}
if __name__ == '__main__':
    modules = {k:load(k,v) for k,v in zip(HASHES,sys.argv[1:],strict=True)}
    print(json.dumps({tag:{v:run(m,**kwargs) for v,m in modules.items()} for tag,kwargs in CASES.items()},indent=2))
