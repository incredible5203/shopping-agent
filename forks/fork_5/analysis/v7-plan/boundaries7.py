"""Ordinary cart reads, uncertainty, repeated gates and authority boundaries."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common7 import o,p,h,d,m,prior
import trial7 as t

GOOD={'clean':{},'explicit':dict(ok=True,success=True,stale=False,partial=False,complete=True,errors=[])}
BAD={'partial':dict(partial=True),'stale':dict(stale=True),'error':dict(error='not current'),
     'negative':dict(ok=False),'failed':dict(success=False),'unapplied':dict(applied=False),
     'status':dict(status='pending'),'incomplete':dict(complete=False),'pending':dict(pending=True),
     'expired':dict(status='expired'),'unconfirmed':dict(confirmed=False),'cancel':dict(cancelled=True)}
CASES=['view/'+k for k in {**GOOD,**BAD}]+['line/'+k for k in {**GOOD,**BAD}]
CASES+=['echo/'+k for k in ('again','error','partial','pending','low','broke','cancel','held','unassigned',
           'shared','known','wrong-count','dropped','tight','time','previous','no-receipt','read-again')]

def run(a,c,label):
    path,key=label.split('/')
    q=p.setup(a,c)
    shop=h.Shop(c)
    ident=list(m.proposed(c))[0][1][0]
    qty=q.items[0].qty
    def route(url,body):
        assert url=='/environment/call'
        data=shop.respond(body)
        obs=data['observation']
        if body['action']['name']=='trolley_contents':
            target=obs['lines_lines'][0] if path=='line' else obs
            if key in BAD and (path!='echo' or key in ('error','partial')):target.update(BAD[key])
            if key=='read-again' and sum(act['name']=='trolley_contents' for act,_ in shop.history)==1:target.update(partial=True)
            if key=='wrong-count':target['lines_lines'][0]['qty']+=1
        if key=='no-receipt' and body['action']['name']=='put_quantity':obs.clear()
        return d.p.result(data)
    d.p.Proxy.target=route
    q.absorb(q.act('detail_product',{'chosen_item_id':ident})['observation'])
    def call(role,args):
        name=q.roles[role]
        job=a._Pending(name,args,{})
        job.mark=q.call_mark(name,args)
        q.carry_out(job)
    call('cart',dict(verb_type='plus',article=ident,count_needed=qty))
    if path!='echo' or key in ('known','read-again'):call('cart_view',{})
    initial=q.order_view()[-1]
    if path=='echo':
        if key=='pending':q.purchase_pending=True
        if key=='broke':q.env.broke=True
        if key=='tight':q.max_steps=q.step+1
        if key=='low':q.max_steps=q.step+2
        if key=='held':q.order_paused=q.gate_key('order')
        if key=='unassigned':q.unassigned_end.add(q.roles['cart_view'])
        if key=='shared':q.roles['ask']=q.roles['cart_view']
        if key=='dropped':q.gone[ident]=q.step
        if key=='cancel':q.order_cancelled=True
        if key=='time':q.started-=500
        if key=='previous':q.receipts[1]=(('order','prior'),[])
    for _ in range(2):q.gate('order')
    issue=q.dispatch_issue(q.roles['buy'],{})
    if path!='echo' or key in ('again','low','known','error','partial','wrong-count','read-again'):
        q.act(q.roles['buy'],{})
    calls=[act['name'] for act,_ in shop.history]
    assert calls.count('trolley_contents')<=1 and shop.messages==0 and q.billed==0 and q.step<=q.max_steps
    assert not any(v.get('kind') in ('crash','soft_crash') for v in q.trace)
    return dict(calls=calls,initial=initial,issue=issue,paid=q.billed,steps=q.step,messages=shop.messages,
                wire=prior.digest(shop.history),terminal=shop.finish or 'none',pending=q.purchase_pending)

def study():
    c=next(c for c in p.panel.schedule() if c['mode']=='specified')
    rows={}
    for arm in ('','G','W','GW','WHJR',t.FINAL):
        a=d.load(t.trial(arm))
        rows[arm or 'v6']={k:run(a,c,k) for k in CASES}
    return rows

if __name__=='__main__':
    assert __debug__
    print(o.encode(study()),end='')
