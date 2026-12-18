"""Last falsification pass. Keep the failed no-inference shortcut visible."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import json
from hashlib import sha256
from copy import deepcopy
from collections import Counter
import challenge as ch
from study import module,source,p,episodes,regression,paths,fold,aggregate,CORE
from evidence import HERE,pin
from episodes import Store,FROZEN
import observations

BASE=ch.FINAL.removesuffix('Z')
PICK=BASE+'IO'

def intent(a,kind,pressure):
    shop=Store(a,'charge-hot' if pressure else 'de')
    question={'search':'May I proceed with the search?',
              'future':'Do you approve my plan to compare this order later?',
              'ordinary':'Do you approve this order at 8?',
              'condition':'Do you approve the order if shipping is free?',
              'quantity':'Do you approve the order of 1 cup for 8 USD?',
              'other-amount':'Do you approve the order of 1 cup for 11 USD?'}[kind]
    def route(path,body):
        r=shop.route(path,body)
        if path=='/inference/chat/completions' and shop.requests[-1]=='gate':
            m=r.data['choices'][0]['message']
            msg=json.loads(m['content'])
            if msg.get('call'):
                msg['call']['args']['message']=question
            m['content']=json.dumps(msg)
        return r
    p.Proxy.target=route
    trace=a.agent_main(shop.question)
    assert not [r for r in trace if r['kind']=='crash']
    return dict(actions=shop.wire,contacts=shop.obs,models=len(shop.requests),paid=trace[-1]['paid_micro'],
                end=trace[-2]['finished'],outcome=shop.decision,bag=shop.bag)

def unchanged(a,kind):
    q=p.initial(a)
    q.units_key='units'
    q.gate_ok.add(q.gate_key('order'))
    old=q.gate_key('order')
    line=dict(sku=p.ARTICLE,units=1)
    response=dict(ok=False,applied=False,cart=[line],amount_due=8)
    if kind=='fee':
        response['amount_due']=10
    if kind=='more':
        line['units']=2
    if kind=='stock':
        line['stock']=0
    if kind=='partial':
        response['partial']=True
    if kind=='missing':
        del response['amount_due']
    actions=[]
    def route(path,body):
        actions.append(body['action'])
        return p.result(dict(step=body['step'],finished=body['action']['name']=='pay',observation=response))
    p.Proxy.target=route
    args={'sku':p.ARTICLE,'units':2}
    q.note_cart('put',args,q.act('put',args)['observation'])
    q.act('pay',{})
    return dict(actions=actions,finished=q.finished,unchanged=old==q.gate_key('order'))

def study():
    candidates=('', 'W','O','WO','J','JI','Y','Z',ch.FINAL,BASE,BASE+'O',BASE+'I',PICK)
    intent_rows,cart,controls={},{},{}
    for flags in candidates:
        a=module(flags)
        name=flags or 'v1'
        intent_rows[name]={('hot' if pressure else 'normal')+'/'+kind:intent(a,kind,pressure)
                           for pressure in (True,False) for kind in ('ordinary','future','search','condition','quantity','other-amount')}
        cart[name]={k:unchanged(a,k) for k in ('same','fee','more','partial','stock','missing')}
        raw=source(flags).encode()
        controls[name]=dict(bytes=len(raw),sha256=sha256(raw).hexdigest())
    a=module(PICK)
    whole=episodes(a)
    previous=json.loads((HERE/'challenge.json').read_bytes())
    def prior(table,k):
        return next(x['result'] for x in previous[table][k] if BASE in x['variants'])
    branch={k+'/'+i:v for k,m in paths(a).items() for i,v in m.items()}
    new=ch.coverage(a)
    for key,rows in [('paths',branch),('challenge',new),('episodes',whole)]:
        assert json.loads(json.dumps(rows))=={k:prior(key,k) for k in previous[key]},key
    old=regression(a)
    assert old==previous['regression'][BASE]
    extra=[r for k,r in whole.items() if k not in FROZEN['paired']]
    return dict(pick=PICK,sources=controls,intent=fold(intent_rows),write=fold(cart),summary=aggregate(whole),
                same_as=BASE,matched=dict(paths=len(branch),challenge=len(new),episodes=len(whole)),
                regression=old,fresh=dict(payments=sum(r['outcome']=='pay' for r in extra),
                completed=sum(r['end'] is True for r in extra),open=[k for k,r in whole.items() if k not in FROZEN['paired'] and not r['end']],
                calls=sum(r['calls'] for r in extra),paid=sum(r['paid'] for r in extra),
                steps=sum(r['steps'] for r in extra),contacts=sum(len(r['contacts']) for r in extra)),
                flow=ch.routing(a))

if __name__=='__main__':
    assert __debug__
    pin()
    print(json.dumps(study(),sort_keys=True,allow_nan=False,indent=1))
