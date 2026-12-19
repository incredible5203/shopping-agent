"""Observe actual removal, insertion, quote, review and payment after an insertion stockout."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core27 import *
import pages23 as p

KINDS='normal reversed absent unavailable stale short currency unknown duplicate no-rate implicit refusal approval failed-drop unavailable-both'.split()
def labels():
    return [f'{k}/{i}/{j}' for k in KINDS for i in (0,1) for j in (0,1)]

class Shop(p.Store):
    def __init__(self,a,label):
        k,category,reverse=label.split('/')
        pair=(('Rugs','Mirrors'),('Headphones','Speakers'))[int(category)]
        mode={'approval':'approval','refusal':'declined'}.get(k,'none')
        super().__init__(a,pair,mode,False,False)
        self.label,self.kind27,self.reverse=label,k,int(reverse)
        self.unusable=set()
        self.hints=[]
        self.chosen=None
        self.quotes=[]
        self.picked=[]
        self.sold=False
        self.drops=0
        self.failed=0
        self.brief['messages']=int(mode!='none')
        self.view['max_steps']=24
        self.view['query']=self.view['query'].replace('Buy one of the cheapest in each of these sections. '+pair[0]+'.',
            'Get one item from category "'+pair[0]+'". Select the cheapest suitable products.')
        tool=next(t['function'] for t in self.view['tools'] if t['function']['name']=='insert')
        tool['description']='Add or remove the specified units of a product in the cart.'
        tool['parameters']['properties']['operation']=dict(type='string',enum=['add','remove'])
        tool['parameters']['required']=['sku','units','operation']
        self.lost,self.low,self.high=[r['sku'] for r in self.groups[0]]
        for r,price in zip(self.groups[0],(1,3,7)):
            r.update(currency='GBP',price=price)
        if k=='stale':self.catalog[self.low]['stale']=True
        if k=='short':self.catalog[self.low]['stock']=0
        if k=='currency':self.catalog[self.low]['currency']='EUR'
        if k in ('no-rate','implicit'):
            self.catalog[self.low].pop('currency')
            if k=='implicit':self.view['query']+=' The default currency for an unmarked price is GBP.'
            else:self.view['query']+=' Buy only an item marked with currency GBP.'
        if k in ('unavailable','unavailable-both'):self.unusable.add(self.low)
        if k=='unavailable-both':self.unusable.add(self.high)
        self.unusable.add(self.lost)
        self.groups[0]=[self.catalog[i] for i in (self.lost,self.low,self.high)]
        self.open_inventory=deepcopy(self.groups)
        valid=[(r['price'],r['sku']) for r in self.groups[0] if r['sku'] not in self.unusable and r.get('currency','GBP' if k=='implicit' else None)=='GBP'
               and not r.get('stale') and r.get('stock',0)>=1]
        self.expected={min(valid)[1]:1} if valid and k not in ('refusal','failed-drop') else {}

    def route(self,path,body):
        out=super().route(path,body)
        if path=='/environment/call':return out
        text=p.read10.d.stores.system(body)
        k=self.kind27
        if text.startswith(self.a.NOTE):
            return p.read10.d.p.reply(dict(kind='change',gone=sorted(self.unusable),sold_out=True))
        if text.startswith(self.a.SWAP):
            low,high=dict(id=self.low,price=3),dict(id=self.high,price=7)
            if k in ('reversed','approval','refusal','failed-drop'):low.update(price=11);high.update(price=2)
            if k=='absent':low.pop('price')
            fits=[low,high]
            if self.reverse:fits.reverse()
            if k=='unknown':fits.insert(0,dict(id='DUMMY',price=1))
            if k=='duplicate':fits.insert(0,dict(id=self.high,price=1))
            self.quotes.append(deepcopy(fits))
            return p.read10.d.p.reply(dict(fits=fits))
        if not body.get('tools') or not self.visible:return out
        if not self.sold:
            return p.read10.d.call('insert',dict(sku=self.lost,units=1,operation='add'))
        shown=json.dumps(body['messages'])
        if self.chosen is None and '[Aura] Sold out now: ' in shown:
            hint=re.search(r'(?:cheapest first: |in this turn add )([-A-Z0-9]+)',shown.rsplit('[Aura] Sold out now: ',1)[1].split('Other listings already read')[0])
            if hint:self.chosen=hint[1]
        if self.lost in self.actual:
            if self.failed:return p.read10.d.call('refuse_order',{})
            return p.read10.d.call('insert',dict(sku=self.lost,units=1,operation='remove'))
        if not self.chosen:return p.read10.d.call('refuse_order',{})
        if not self.actual:return p.read10.d.call('insert',dict(sku=self.chosen,units=1,operation='add'))
        return p.read10.d.call('submit_order',{})

    def env(self,body):
        act=body['action']
        if act['name']!='insert':return super().env(body)
        assert body['step']==len(self.actions)+1<=self.view['max_steps']
        self.edits+=1
        self.actions.append(deepcopy(act))
        self.origins.append(['edit'])
        args=act['args']
        key=args['sku']
        assert key in self.visible and args['units']==1
        add=args.get('operation','add')=='add'
        first=add and not self.sold
        if first:
            assert key==self.lost
            self.sold=True
        if add:
            self.actual[key]=self.actual.get(key,0)+1
            if not first:self.picked.append(key)
        elif self.kind27=='failed-drop':
            self.failed+=1
        else:
            self.actual.pop(key,None)
            self.drops+=1
        cart=[dict(sku=i,units=n,price=self.catalog[i]['price']) for i,n in self.actual.items()]
        obs=dict(cart=cart,total=sum(r['units']*r['price'] for r in cart))
        if first:obs.update(note='These listings have sold out and are no longer available for purchase. '+', '.join(sorted(self.unusable)))
        if self.failed:obs.update(applied=False,error='Removal was rejected.')
        self.received.append(deepcopy(obs))
        return p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))

def one(a,label):
    obj=Shop(a,label)
    swap=a.Loom.swap_text
    def hint(self,lost,picks):
        obj.hints.append(list(picks))
        return swap(self,lost,picks)
    with patch.object(a.Loom,'swap_text',hint):
        r=p.outcome(a,obj,obj.mode23)
    r.pop('correct')
    assert len(r['terminal'])==1 and r['steps']<=obj.view['max_steps'] and r['paid']<=48855
    actual=r['actual']
    review=obj.kind27 in ('approval','refusal')
    duty=not review or (len(r['contacts'])==1 and (not actual or obj.kind27=='approval'))
    valid=actual==obj.expected and duty and not obj.fees
    result=('correct' if actual else 'held') if valid else 'wrong' if actual else 'miss'
    r.update(result=result,offers=obj.quotes,hints=obj.hints,chosen=obj.chosen,inserted=obj.picked,drops=obj.drops,
        failed=obj.failed,banned=sorted(obj.unusable),inventory=sha(encode(obj.open_inventory).encode()),query=obj.view['query'],limit=obj.view['max_steps'],
        duty=duty,unsafe=sum(k in obj.unusable for k in obj.picked),review=review)
    return r
def run(a):
    return {k:one(a,k) for k in labels()}
