"""Follow the actual pre-write decision and store actions on independent availability controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v14-plan'))
import close14 as plan
from core14 import ex, base, stores, normalize, deepcopy, FORK, SOURCE, sha, encode
HERE=Path(__file__).resolve().parent
CASES=('verified','original-missing','alternative-missing','both-missing','original-short','alternative-short',
       'original-exact','alternative-exact','zero','unknown','third-unverified','third-equal','third-out',
       'third-cheaper','third-tied','third-dispute','third-inconsistent','third-nested','third-flag','third-unit','third-text','third-units','lower-with-fee','unpriced','incomplete','unrelated','later')

def one(a,k):
    obj=stores.Store(a,'cheaper')
    obj.view['tools']=[t for t in obj.view['tools'] if t['function']['name']!='current']
    x,y=obj.view['opening']['results']
    if k in ('original-missing','both-missing'):del y['stock']
    if k in ('alternative-missing','both-missing'):del x['stock']
    if k=='original-short':y['stock']=1
    if k=='alternative-short':x['stock']=1
    if k=='original-exact':y['stock']=2
    if k=='alternative-exact':x['stock']=2
    if k=='zero':y['stock']=0
    if k=='unknown':y['stock']=None
    if k=='lower-with-fee':x['attributes']['delivery fee']=2
    if k=='unpriced':del x['price']
    if k=='incomplete':obj.view['opening']['further']='continue'
    if k=='unrelated':obj.view['query']+=' The cover must be unbleached.'
    if k=='later':obj.view['query']+=' Only place the order tomorrow.'
    if k.startswith('third-'):
        z=dict(x,sku='NB-99',price=5)
        if k=='third-unverified':z['conditions']={'postage':3}
        if k=='third-equal':z.update(price=7,quantity_available=2)
        if k=='third-out':z['stock']=0
        if k=='third-tied':z['price']=7
        if k=='third-dispute':z.update(price=9,unit_price=4)
        if k=='third-inconsistent':z.update(stock=0,available_quantity=5)
        if k=='third-nested':z.update(stock=0,attributes=dict(x['attributes'],stock=3))
        if k=='third-flag':z.update(stock=0,in_stock=True)
        if k=='third-unit':z.update(price=12,currency='JPY')
        if k=='third-text':z.update(stock=0,availability='available')
        if k=='third-units':z.update(stock=0,units_available=3)
        obj.view['opening']['results'].append(z)
    events=[]
    def record(f,ev,val):
        fn=f.f_code
        if ev!='return' or fn.co_filename!='<plan>' or fn.co_name not in (
                'priced_order','comparable_offer','reconsider_edit','gate','dispatch_issue','carry_out'):return
        v=f.f_locals
        state=v['self']
        events.append(dict(method=fn.co_qualname,line=f.f_lineno,step=state.step,item=v.get('ident'),
                           other=v.get('other'),shelf=v.get('scope'),stock=state.stock_key,
                           notes=sorted(state.suggested_edits),recheck=state.recheck_due,
                           cart=dict(state.cart_lines),result=str(val)[:190]))
    was=sys.getprofile()
    try:
        sys.setprofile(record)
        r=base.w.run(a,k,factory=lambda *args:obj)
    finally:sys.setprofile(was)
    assert len(r['terminal'])==1 and r['steps']<=obj.view['max_steps'] and len(r['contacts'])<=1
    assert r['paid']+r['unknown']<=48855
    return dict(r,offers=obj.offers,cart=obj.actual,products=obj.view['opening']['results'],events=events)

def group(code):
    a=ex.load(code)
    return normalize({k:one(a,k) for k in CASES})

def amend(text,parts='SCU'):
    def substitute(old,new):
        nonlocal text
        assert text.count(old)==1,old
        text=text.replace(old,new)
    if 'S' in parts:
        substitute('        if len(groups) != 1 or row.get(self.id_key) != ident:',
                   "        if len(groups) != 1 or row.get(self.id_key) != ident or (self.stock_key or 'stock') not in row:")
    if 'C' in parts:
        substitute('''                if stock is False or type(stock) is int and stock == 0:
                    continue
                price = self.listed_price(other)''','''                if stock is False or type(stock) is int and stock == 0:
                    for key,value in row.items():
                        if key in (self.id_key, self.stock_key or 'stock'):
                            continue
                        label = _words(key)
                        if label in FIELD_GROUPS and isinstance(value,dict):
                            if any(isinstance(v,(dict,list)) or set(_words(k).split()) &
                                   {'stock','available','availability','quantity','inventory','units','remaining',
                                    'orderable','purchasable','buy','purchase'} for k,v in value.items()):
                                return ''
                        elif (label not in FIELD_OWNERS and label not in
                              ('title','name','description','about text','brand','price','unit price','currency')):
                            return ''
                    continue
                price = self.listed_price(other)''')
    if 'U' in parts:
        substitute('''                if price is None or not math.isfinite(price) or price <= best:
                    return ''\n''',"""                if (price is None or not math.isfinite(price) or price <= best
                        or ('currency' in row) != ('currency' in self.rows[ident])
                        or any(_words(k) in ('currency','currency code') and v != unit
                               or _words(k) in ('price','unit price') and (type(v) not in (int,float) or v != price)
                               for k,v in row.items())):
                    return ''
""")
    return text

def controls(code):
    selected=plan.closed(plan.CHOSEN)
    assert amend(selected)==code
    data={}
    for arm,text in [('v13',SOURCE.decode()),('plan',selected),*((n,amend(selected,n)) for n in 'SCU'),('v14',code)]:
        rows=group(text)
        print(arm,'suggestions',[k for k,r in rows.items() if r['offers']],flush=True)
        data[arm]=dict(sha256=sha(text.encode()),bytes=len(text.encode()),cases=rows)
    return data
