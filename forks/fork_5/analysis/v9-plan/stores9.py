"""Independent local stores reached through agent_main. Compare actual orders and refusal actions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base9 import *
import trial9 as t

DEPTH='ancestor two-level negative pending-wrapper deep-valid sibling ignored-advert direct-stale confirmed'.split()
LINES='stock-zero stock-short true-stock equal-stock unknown-stock boolean-units text-units two-qty blocked sold reserved delivery-count'.split()
PRICE='cheaper prefer omitted ignore equal other-shelf short changed-price disputed-price hidden-duty extra-money no-consent expensive-only stale-choice cheapest-open other-property'.split()
CASES=DEPTH+LINES+PRICE

class Store(s.Shop):
    def __init__(self,a,k):
        super().__init__(a,'redundant' if k in PRICE else 'same')
        self.spec=k
        self.notices=0
        self.chosen=8
        if k not in PRICE:return
        rows=self.view['opening']['results']
        rows[0].update(price=7)
        rows[-1].update(price=8,attributes={'finish':'matte'})
        if k!='omitted':self.view['query']+=' Buy the cheapest matching product.'
        if k=='prefer':self.view['query']+=' I prefer local sellers.'
        if k=='hidden-duty':
            self.view['query']+=' It must use recycled paper.'
            self.brief['items'][0]['musts'].append('paper: recycled')
            rows[-1]['attributes']['paper']='recycled'
        if k=='short':rows[0]['stock']=1
        if k=='other-shelf':rows[0]['category']='loose paper'
        if k=='equal':rows[0]['price']=8
        if k=='other-property':rows[0]['attributes']={'finish':'satin'}
        if k=='stale-choice':rows[0]['stale']=True
        if k=='extra-money':rows[0]['currency']='EUR'
        if k=='cheapest-open':self.view['opening']['further']='continue'
        if k=='expensive-only':rows.pop(0)
    def route(self,path,body):
        if path=='/environment/call':return self.env(body)
        result=super().route(path,body)
        if self.spec not in PRICE:return result
        if body.get('tools') and not self.actions:
            if 'More results remain.' in json.dumps(body['messages']):self.notices=1
            if self.spec=='ignore':
                self.proposed='NB-77'
                return d.call('insert',dict(sku=self.proposed,units=2,mode='add'))
        if 'STEPS DUE NOW:' in d.stores.system(body) and not self.contacts:
            return d.p.reply(dict(call=dict(tool='consult',args={'message':f'Do you approve this order at {2*self.chosen} GBP?'})))
        return result
    def env(self,body):
        k=self.spec
        action=body['action']
        name=action['name']
        if name=='consult' and k in PRICE:
            text=f'Do you approve this order at {2*self.chosen} GBP?'
            assert action['args']=={'message':text} and body['step']==len(self.actions)+1
            self.actions.append(deepcopy(action))
            self.contacts.append(text)
            obs={'reply':'No.' if k=='no-consent' else 'Yes.'}
            self.received.append(obs)
            return d.p.result(dict(step=body['step'],finished=False,observation=obs))
        res=super().env(body)
        obs=res.data['observation']
        if name=='insert':
            if k in DEPTH:
                mid=dict(payload=deepcopy(obs))
                if k=='ancestor':mid['stale']=True
                if k=='two-level':mid=dict(midlevel=mid,expired=True)
                if k=='negative':mid['ok']=False
                if k=='pending-wrapper':mid['status']='pending'
                if k=='deep-valid':mid.update(ok=True,complete=True,stale=False)
                if k=='direct-stale':mid['payload']['stale']=True
                if k=='confirmed':mid['confirmed']=True
                obs.clear()
                obs.update(result=mid)
                if k=='sibling':obs.update(meta={'stale':True})
                if k=='ignored-advert':mid['promo']={'status':'pending'}
            if k in LINES:
                modifiers={'stock-zero':dict(stock=0),'stock-short':dict(available_quantity=1),
                    'true-stock':dict(stock=True),'equal-stock':dict(stock=2),'unknown-stock':{},
                    'boolean-units':dict(quantity=True),'text-units':dict(qty='3'),'two-qty':dict(quantity=3),
                    'blocked':dict(status='not available'),'sold':dict(availability='not orderable'),
                    'reserved':dict(available_units=2),'delivery-count':dict(delivery_days=2)}
                obs['cart'][0].update(modifiers[k])
            if k in PRICE:
                choice=next(v for v in self.view['opening']['results'] if v['sku']==self.proposed)
                self.chosen=choice['price']
                obs.update(amount_due=2*self.chosen)
                if k=='disputed-price' and self.proposed=='NB-52':obs['cart'][0].update(price=7,unit_price=8)
        if name=='current' and k in PRICE:
            obs['price']=self.chosen+int(k=='changed-price' and self.proposed=='NB-52')
        self.received[-1]=deepcopy(obs)
        return res

def entry(a,k):
    obj=Store(a,k)
    row=w.run(a,k,factory=lambda *args:obj)
    assert len(row['terminal'])==1 and row['steps']<=obj.view['max_steps'] and len(row['contacts'])<=1 and row['paid']<=48855
    return dict(**row,offers=obj.offers,notice=obj.notices,cart=obj.actual,cost=2*obj.chosen if obj.actual else 0)

def sample(arm):
    a=d.load(t.trial(arm))
    return d.e.normalized({k:entry(a,k) for k in CASES})
if __name__=='__main__':
    assert __debug__
    for tag in sys.argv[1:]:
        data=sample('' if tag=='v8' else tag)
        Path('/tmp/f5-v9-worlds-'+tag+'.json').write_text(o.encode(data))
        print(tag,Counter(r['outcome'] for r in data.values()),flush=True)
