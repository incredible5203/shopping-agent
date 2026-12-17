"""Public raw charge tests for a stand-alone development source. No reference adapter is installed."""
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

BASE = Path(__file__).resolve().parents[1]
BUY = 'place_order'


def check_bill_states(m, tool):
    """Direct reader/control tests. These do not infer a terminal outcome."""
    doc = ('Read the current cart in US dollars. Distinct line IDs are additive. '
           'Repetitions of a line ID mirror that line. Shipping is a date label. '
           'Return all charges. Quote revision increases when binding prices change.')
    view = dict(query='Buy the requested units.', tools=[tool('read_cart',doc)], max_steps=20)
    held = dict(sku='L318', quantity=1, price=12)
    first, second = dict(held,line_id='A'),dict(held,line_id='B')
    records = []
    def cart(n):
        state = m.Cairn({'environment':{'binding':{},'policy_view':view}})
        state.roles = {'cart_view':'read_cart'}
        state.rows = {'L318':held.copy()}
        state.price_key, state.id_key = 'price','sku'
        state.brief = dict(budget_unit='USD')
        state.cart_lines = {'L318':n}
        return state
    def read(obj,case,data,expected):
        before = json.dumps(data,sort_keys=True)
        obj.step += 1
        obj.read_bill(data,True)
        assert before == json.dumps(data,sort_keys=True)
        actual = obj.order_figures()[0]
        records.append(dict(case=case,cart=dict(obj.cart_lines),observation=data,expected=expected,
                            actual=actual,ok=actual==expected,invoice=dict(obj.invoice)))
    for case,lines,qty,amount in [
        ('same row twice',[first,first],1,12),('two additive rows',[second,first],2,24),
        ('quantity equals price',[dict(first,quantity=12)],12,144),
        ('duplicate count conflict',[first,dict(first,quantity=2)],1,None),
        ('duplicate price conflict',[first,dict(first,price=11)],1,None),
        ('boolean count',[dict(first,quantity=True)],1,None),
    ]:
        read(cart(qty),case,dict(lines=lines),amount)
    obj = cart(1)
    quote = dict(lines=[first],quote_revision=2,cart_id='cart',total=15,handling_fee=3)
    read(obj,'verified',quote,15)
    read(obj,'unchanged metadata',dict(shipping='today',quote_revision=2,cart_id='cart'),15)
    read(obj,'newer but incomplete',dict(quote,quote_revision=3,handling_fee='unknown'),None)
    read(obj,'older arriving late',quote,None)
    read(obj,'fresh quote',dict(quote,quote_revision=4),15)
    read(obj,'foreign cart',dict(quote,quote_revision=5,cart_id='other'),None)
    for name,payment,amount in [
        ('layered payment',dict(due=13,tax=1),13),
        ('contradictory descendants',dict(due=13,tax=2),None),
        ('foreign nested charge',dict(due=13,tax=1,currency='JPY'),None),
        ('minor units',dict(grand_total_us_cents=1300,tax_us_cents=100),13),
        ('invalid minor unit',dict(grand_total_us_cents=True,tax_us_cents=100),None),
        ('unresolved fee',dict(due=13,handling_fee='unknown'),None),
    ]:
        read(cart(1),name,dict(lines=[first],checkout=dict(costs=payment)),amount)
    assert len(records)==18
    return records


def run(path):
    raw = runpy.run_path(str(BASE / 'v10-review/projection.py'))
    lab, routes = raw['LAB'], raw['ROUTES']
    spec = spec_from_file_location('actual_checkout',path)
    engine = module_from_spec(spec)
    spec.loader.exec_module(engine)
    rows = []
    def test(group, name, doc, observation, route, cap, amount, unit='USD'):
        orders = []
        def capture(data):
            obj = engine.Cairn(data)
            orders.append(obj)
            return obj
        m = SimpleNamespace(Cairn=capture, Item=engine.Item)
        result = lab['trial'](m,doc,observation,cap,unit,*route,observe=False)
        obj, = orders
        wire = result['wire']
        actual = obj.order_figures()[0]
        expected = 'withhold' if amount is None else BUY if cap >= amount else 'decline'
        sent = [a['name'] for a in wire if a['name'] in (BUY,'decline')]
        ok = BUY not in sent if amount is None else actual == amount and sent == [expected]
        rows.append(dict(group=group, case=name, route=route, cap=cap, amount=amount,
                         expected=expected, actual=actual, ok=ok, wire=wire, invoice=obj.invoice,
                         input=sha256(json.dumps([doc,observation,unit],sort_keys=True).encode()).hexdigest()))
    for name,doc,amount,response,_ in lab['pairs']():
        for cap,route in product((amount,int(amount-.01)),routes):
            test('original',name,doc,response,route,cap,amount,'US dollars' if name=='currency' else 'USD')
    for key,case in json.loads((BASE/'v10-review/amount/evidence.json').read_text())['guards'].items():
        test('guards',key,case['contract'],case['raw_response'],routes[0],case['cap'],None)
    for case in raw['samples']():
        for route in routes:
            if case['name']=='incomplete' and not route[1]:
                continue  # The public driver requires a confirmed mutation. See the partial-write tests.
            amount = None if case['group']=='guards' else case['cap'] if case['expected']==BUY else round(case['cap']+.01,2)
            test('matrix',case['name'],raw['DOC'],case['wire'],route,case['cap'],amount)
    for nested,priced,cap,route in product((False,True),(False,True),(15,14.99),routes):
        extra = {'handling_fee':3,'grand_total':15}
        obs = lab['response']({'billing':extra} if nested else extra, priced=priced)
        test('placement',f'nested={nested} priced={priced}',raw['DOC'],obs,route,cap,15)
    for name,doc,extra,due in [
        ('date', 'Delivery is a date for dispatch. The listed price includes every charge.',{'delivery':'Friday'},12),
        ('live charge', 'Delivery is an additional charge for the cart.',{'delivery':3},15),
        ('unpriced mandatory charge', 'Delivery is a mandatory charge.',{'delivery':'pending'},None),
        ('two carts', 'Both tables describe live cart purchases.',{'other_lines':[{'sku':'L318','qty':1,'price':13}]},None),
        ('unrounded', 'Discount percent reduces the merchandise price before handling.',{'discount_percent':3.333},None),
        ('cash and percentage', 'Discount percent reduces the merchandise price before handling. Discount repeats it as cash.',
            {'discount':5,'discount_percent':5},None),
        ('different fee', 'A mandatory processing fee is added to the cart.',{'processing_fee':3,'billing':{'processing_fee':4}},None),
        ('bad quantity role', 'Total mass is the combined weight of all units.',{'total_mass':1},12),
        ('included label with separate charge', 'The tax_rate is a federal rate already included in the unit price. Tax is a separate local charge.',
            {'tax_rate':0.05,'tax':2},14),
        ('rounded discount','Discount percent reduces the merchandise price before handling. Discount amounts are rounded half up.',
            {'discount_percent':3.333},11.60),
    ]:
        for cap,route in product((due,round(due-.01,2)) if due is not None else (30,),routes):
            test('twins',name,doc,lab['response'](extra),route,cap,due)
    groups = Counter(r['group'] for r in rows)
    assert groups == dict(original=104, guards=4, matrix=349, placement=32, twins=60), groups
    failed = [[r['group'],r['case'],r['route'],r['cap'],r['actual'],r['expected']] for r in rows if not r['ok']]
    states = check_bill_states(engine,lab['fixture'].tool)
    failed.extend(['state',r['case'],r['actual'],r['expected']] for r in states if not r['ok'])
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),groups=groups,failed=failed,tests=rows,states=states)


if __name__ == '__main__':
    assert __debug__
    data = run(Path(sys.argv[1]).resolve())
    with Path(sys.argv[2]).open('x') as out:
        json.dump(data,out,indent=2,allow_nan=False)
    print(data['groups'],len(data['failed']),data['failed'][:4])
    sys.exit(int(bool(data['failed'])))
