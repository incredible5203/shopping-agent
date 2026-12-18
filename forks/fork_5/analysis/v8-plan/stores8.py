"""Fresh, independent entrypoint variants. Every response is generated for the active request."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base8 import *
import trial8 as t

ACK='ok applied wrong-id changed-count duplicate-count boolean-count stale-echo pending-echo unavailable-echo wrong-echo-expired wrong-echo-live'.split()
GROUP='sold pending negative unavailable ordinary-stale ordinary-good clean fresh charged over declined uncertain nonexact-pending'.split()
EDIT='redundant lower-case different-key wrong-value extra-duty two-colons missing-group empty-group empty-stale empty-partial empty-duplicate no-match no-choice tie tie-last tie-cheapest tie-told tie-restricted tie-prefer tie-ignore together together-stale together-denied together-charge'.split()
ASK='question unrelated named no-room wrong-owner no-answer refusal no-permission silence'.split()
CASES=ACK+GROUP+EDIT+ASK

class Shop(z.Store):
    def __init__(self,a,k):
        case='echo' if k in ACK else 'pick' if k in EDIT else 'same'
        if k in ('tie','tie-last','tie-cheapest','tie-told','tie-restricted','tie-prefer','tie-ignore','together','together-stale','together-denied','together-charge'):case='pick-tie'
        if k in ('empty-group','empty-stale','empty-partial','empty-duplicate','missing-group','no-choice','no-match'):case='pick-empty'
        if k=='uncertain':case='uncertain'
        if k=='declined':case='declined'
        super().__init__(a,case)
        self.k=k
        self.offers=[]
        self.inserted=False
        self.approved=False
        self.count=2
        rows=self.view['opening']['results']
        if k in ('ordinary-stale','ordinary-good','nonexact-pending'):
            self.view['query']='Buy two notebooks. My total budget is 16 GBP. Ask me before checkout.'
        if k in EDIT:
            extra={'redundant':['finish: matte'],'lower-case':['finish: MATTE'],
                   'different-key':['Finish: matte'],'wrong-value':['finish: glossy'],
                   'extra-duty':['finish: matte','paper: recycled'],'two-colons':['finish: matte: grey']}
            self.brief['items'][0]['musts']=extra.get(k,[])
            if k.startswith('empty-') or k in ('no-choice','no-match') or k.startswith('together'):
                rows[-1]['attributes']={}
            if k=='empty-stale':rows[-1]['stale']=True
            if k=='empty-partial':rows[-1]['partial']=True
            if k=='empty-duplicate':rows[-1]['specifications']={}
            if k=='no-choice':rows[0]['stock']=0
            if k=='no-match':rows[0]['attributes']={'finish':'satin'}
            if k in ('tie-last','tie-cheapest','tie-told','tie-restricted','tie-prefer','tie-ignore') or k.startswith('together'):
                self.view['query']+=' Choose the cheapest matching product.'
            if k=='tie-told':
                self.view['query']+=' Break ties by delivery speed.'
            if k=='tie-prefer':
                self.view['query']+=' I prefer local sellers.'
            if k=='tie-restricted':
                self.brief['items'][0]['musts']=['paper: recycled']
            if k.startswith('together'):
                self.brief['items'][0]['musts']=['finish: matte']
        if k in ASK:
            self.view.update(max_steps=22,query='Get two items from category "notebooks". Ask me which "finish" I require for this item before ordering. My total budget is 16 GBP. Ask me before checkout.')
            if k=='silence':self.view['query']+=' Do not message me before paying.'
            self.brief['messages']=1 if k=='no-room' else 2
            for i in range(5):
                row=dict(self.product,sku='NB-'+str(52+i),attributes={'packaging':str(i),'cover':str(i+1),'finish':'matte'},price=8+i)
                if i:rows.append(row)
                else:rows[0]=row
            if k=='unrelated':
                for r in rows:r['attributes'].pop('finish')

    def route(self,path,body):
        if path=='/environment/call':return self.env(body)
        k=self.k
        result=super().route(path,body)
        text=d.stores.system(body)
        if k in ASK:
            if 'ATTRIBUTE KEYS SEEN:' in text:
                return d.p.reply(dict(ask=[dict(item=1,label='finish' if k=='named' else 'packaging',hint='request')]))
            if body.get('tools') and not self.inserted:return d.call('insert',self.line)
            if 'STEPS DUE NOW:' in text:
                if not any('approve' in x for x in self.contacts):
                    return d.p.reply(dict(call=dict(tool='consult',args={'message':'Do you approve this order at 16 GBP?'})))
                steps=text.split('STEPS DUE NOW:\n')[1].split('\n\n')[0]
                return d.p.reply(dict(call=None,steps=[dict(done=True,step=x[2:],lines=[len(self.contacts)]) for x in steps.splitlines() if x.startswith('- ')]))
        if k in EDIT and body.get('tools') and not self.actions:
            for msg in body['messages']:
                value=msg.get('content') or ''
                if isinstance(value,list):value=' '.join(part.get('text','') for part in value)
                if msg.get('role')!='tool' or not isinstance(value,str) or ' Inspect ' not in value:continue
                pick=json.JSONDecoder().raw_decode(value.split(' Inspect ',1)[1])[0]
                self.offers=pick if isinstance(pick,list) else [pick]
                if k!='tie-ignore':self.proposed=self.offers[-1 if k=='tie-last' else 0]
            return d.call('insert',dict(sku=self.proposed,units=2,mode='add'))
        return result

    def env(self,body):
        k=self.k
        action=body['action']
        name=action['name']
        if k in ASK and name=='consult':
            assert body['step']==len(self.actions)+1<=self.view['max_steps']
            self.actions.append(deepcopy(action))
            message=action['args']['message']
            self.contacts.append(message)
            if 'approve' in message:
                self.approved=k!='no-permission'
                answer='Yes.' if self.approved else 'No.'
            elif 'finish' in message.lower():
                answer={'wrong-owner':'For sketchbooks, I require finish exactly "matte".','no-answer':'I cannot say.',
                        'refusal':'No, cancel the order.'}.get(k,'For notebooks, I require finish exactly "matte".')
            else:answer='That is unimportant.'
            obs={'reply':answer}
            self.received.append(obs)
            return d.p.result(dict(step=body['step'],finished=False,observation=obs))
        if name=='current' and self.proposed!='NB-52':
            assert action['args']=={'sku':self.proposed}
            body=deepcopy(body)
            body['action']['args']={'sku':'NB-52'}
        res=super().env(body)
        obs=res.data['observation']
        if name=='insert':
            self.inserted=True
            if k in ACK:
                obs['applied' if k=='applied' else 'ok']=True
                if k=='wrong-id':obs['sku']='NB-93'
                if k in ('changed-count','wrong-echo-expired','wrong-echo-live'):obs.update(qty=1)
                if k=='boolean-count':obs['qty']=True
                if k=='duplicate-count':obs['quantity']=1
                if k=='stale-echo':obs['stale']=True
                if k=='pending-echo':obs['pending']=True
                if k=='unavailable-echo':obs['available']=False
                if k.startswith('wrong-echo'):obs.update(reserved=True,reservation_valid=k.endswith('live'))
                if k in ('changed-count','wrong-echo-expired','wrong-echo-live'):
                    self.count=1
                    self.actual[self.proposed]=1
            if k=='sold':obs['status']='out of stock'
            if k=='negative':obs['cart'][0]['orderable']=False
            if k=='unavailable':obs['cart'][0]['availability']='sold out'
            if k in ('pending','nonexact-pending'):obs['status']='pending'
            if k=='ordinary-stale':obs['stale']=True
            if k=='fresh':obs.update(confirmed=True,stale=False,orderable=True)
            if k in ('over','together-charge'):obs.update(amount_due=17)
            if k=='charged':obs.update(service_fee=1,amount_due=17)
            if k=='together-stale':obs.update(stale=True)
        if name=='current' and self.proposed!='NB-52':
            self.actions[-1]=deepcopy(action)
            obs['sku']=self.proposed
        if name=='consult' and k=='together-denied':obs['reply']='No.'
        self.received[-1]=deepcopy(obs)
        return res

def entry(a,k):
    obj=Shop(a,k)
    r=w.run(a,k,factory=lambda *args:obj)
    assert r['steps']<=obj.view['max_steps'] and len(r['terminal'])==1 and len(r['contacts'])<=obj.brief['messages']
    return dict(**r,offers=obj.offers,cart=obj.actual)

def run(arms):
    results={}
    for arm in arms:
        a=d.load(t.trial(arm))
        results[arm or 'v7']={k:entry(a,k) for k in CASES}
    return d.e.normalized(results)

if __name__=='__main__':
    assert __debug__
    print(o.encode(run(t.ARMS)),end='')
