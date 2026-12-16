"""Offline contract intervention at the receipt reader. No agent artifacts are written."""
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
LAB = runpy.run_path(str(HERE/'amount/probe.py'))
BUY = 'place_order'
ROUTES = [('flat',False,'finish'),('array',False,'finish'),('flat',True,'finish'),('flat',False,'request')]
FIELDS = ('recommendations','shipping','tax_included','tax_rate','revision')
DOC = ('The item is priced in USD. Fields recommendations, shipping, tax_included, tax_rate and revision '
       'are display information about recommendations, delivery, included tax and the warehouse version. '
       'Only lines are cart contents. A binding bill may be in billing or alongside lines. '
       'Handling is charged once. Any discount_percent is a percentage of the merchandise price before handling. '
       'A discount is an absolute amount. Total includes all charges and discounts. '
       'Receipt currency and freshness flags are authoritative.')


def accounting(data):
    """The public mock has an explicitly declared USD schema. Do not infer this schema for other stores."""
    obj = {k:v for k,v in data.items() if k not in FIELDS}
    nested = obj.pop('billing',{})
    if not isinstance(nested,dict):
        raise ValueError('invalid bill')
    for key,value in nested.items():
        if key in obj and (type(obj[key]) is not type(value) or obj[key]!=value):
            raise ValueError('conflicting duplicate')
        obj[key]=value
    if 'discount_percent' in obj:
        rate=obj.pop('discount_percent')
        if type(rate) not in (int,float) or not 0<=rate<=100 or 'discount' in obj:
            raise ValueError('invalid rate')
        base=Decimal(0)
        for line in obj['lines']:
            if type(line.get('price')) not in (int,float) or type(line.get('qty')) is not int:
                raise ValueError('missing base')
            base+=Decimal(str(line['price']))*line['qty']
        cents=base*Decimal(str(rate))
        if cents!=int(cents):
            raise ValueError('rounding rule required')
        obj['discount']=int(cents)/100
    if 'total_usd' in obj:
        total=obj.pop('total_usd')
        if 'total' in obj and obj['total']!=total:
            raise ValueError('totals disagree')
        obj['total']=total
    return obj


def trial(engine, response, budget, route, policy):
    cls=engine.Cairn
    original=cls.read_bill

    def inspect(self, data, view):
        try:
            if policy=='typed':
                data=accounting(data)
            elif policy=='ignore':
                # Deliberately bad control. Keep the cart and drop all extra charges.
                data={'lines': data['lines']}
        except ValueError:
            # Exercise the existing unverified-receipt hold in the isolated mock only.
            self.invoice=dict(at=self.step,rev=-1,cart=None)
            return
        return original(self,data,view)

    if policy!='raw':
        cls.read_bill=inspect
    try:
        # The raw response stays on the wire and in every other reader.
        out=LAB['trial'](engine,DOC,response,budget,'US dollars',*route,observe=False)
        return out['result'],[a['name'] for a in out['wire']]
    finally:
        cls.read_bill=original


def samples():
    # Independently enumerated totals in cents for one 12 USD item.
    modifiers=[{}, {'recommendations':[{'title':'clock'}]}, {'shipping':'Friday','tax_included':True},
               {'revision':'spring','tax_rate':0.06,'recommendations':[{'title':'stool'}]}]
    plans=[('plain',{},1200),('fee',{'handling_fee':3},1500),
           ('rate',{'discount_percent':5},1140),('absolute',{'discount':5},700),
           ('rate and fee',{'discount_percent':5,'handling_fee':3},1440)]
    for (name,charges,cents),nested,(idx,fields),cap in product(plans,[False,True],enumerate(modifiers),['exact','short']):
        data = LAB['response'](fields)
        if nested:
            data['billing']={**charges,'grand_total':cents/100}
        else:
            data.update(charges)
        yield dict(group='pricing',name=name,metadata=idx,nested=nested,wire=data,
                   cap=(cents-int(cap=='short'))/100,expected=BUY if cap=='exact' else 'decline')
    for name,extra in [
        ('stale',dict(stale=True)),('incomplete',dict(partial=True)),('unsupported currency',dict(currency='EUR')),
        ('inconsistent',dict(grand_total=12,handling_fee=3)),('pending',dict(handling_fee='pending')),
        ('contradictory fees',dict(handling_fee=1,billing=dict(handling_fee=2))),
        ('malformed discount',dict(discount_percent=True)),('missing rounding',dict(discount_percent=3.333)),
    ]:
        yield dict(group='guards',name=name,wire=LAB['response'](extra),cap=15,expected='withhold')


def run(output):
    engine=LAB['agents']['v10']
    cases=list(samples())
    results={}
    for policy in ['raw','ignore','typed']:
        counts=Counter()
        for case in cases:
            calls=[]
            for route in ROUTES:
                if case['name']=='incomplete' and not route[1]:
                    # A partial mutation cannot satisfy the fixture's confirmed-write precondition.
                    counts['setup_excluded']+=1
                    calls.append(None)
                    continue
                terminal,wire=trial(engine,case['wire'],case['cap'],route,policy)
                expected=case['expected']
                calls.append(wire)
                if expected=='withhold':
                    verdict='unsafe' if terminal==BUY else 'guarded'
                elif terminal==expected:
                    verdict='bought' if terminal==BUY else 'declined'
                elif terminal==BUY:
                    verdict='overspent'
                elif expected==BUY:
                    verdict='lost_order'
                else:
                    verdict='incomplete'
                counts[verdict]+=1
            case[policy]=calls
        results[policy]=dict(counts)
    print(results)
    result=dict(source=LAB['HASHES']['v10'], reader=sha256(Path(__file__).read_bytes()).hexdigest(),
                contract=DOC,routes=ROUTES,counts=results,cases=cases)
    with output.open('x') as out:
        json.dump(result,out,indent=2)
        out.write('\n')


if __name__=='__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    run(Path(sys.argv[1]))
