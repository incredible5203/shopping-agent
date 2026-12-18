"""Different sequences sharing the same final cart edit and authority rules."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base9 import *
import trial9 as t

CASES='good short pending stale missing grouped fee recovered read-first final-group applied opaque extra no-id disputed lost late low failed-read wrong-read grant held pending-order stopped reserved'.split()
def run(a,c,k,first=None):
    q=p.setup(a,c)
    ids=list(m.proposed(c))[0][1]
    shop=h.Shop(c)
    def wire(path,body):
        assert path=='/environment/call'
        r=shop.respond(body)
        act=body['action']
        obs=r['observation']
        if act['name']=='put_quantity':
            obs['ok']=True
            if act['args']['article']==ids[0]:
                if k=='missing':obs.clear()
                elif k=='short':obs['qty']+=1
                elif k=='pending':obs['status']='pending'
                elif k=='fee':obs['service_fee']=2
                elif k=='grouped':
                    obs.clear()
                    obs.update(cart=[dict(id=ids[0],qty=c['lines'][0]['qty'])],status='pending')
                elif k!='good':obs['stale']=True
                if first:
                    row=dict(id=ids[0],qty=c['lines'][0]['qty'])
                    if first=='status':row.update(status='not available')
                    if first=='units':row.update(count=True)
                    obs.clear()
                    obs.update(result=dict(payload=dict(cart=[row]),stale=first=='ancestor'))
                if k=='lost':shop.cart.pop(ids[0])
            else:
                if k=='applied':obs['applied']=obs.pop('ok')
                if k=='extra':obs['updated']=True
                if k=='reserved':obs['reserved']=True
                if k=='no-id':obs.pop('id')
                if k=='disputed':obs['qty']+=1
                if k=='final-group':
                    obs.clear()
                    obs.update(cart=[dict(id=i,qty=count,price=shop.by_id[i]['price']) for i,count in shop.cart.items()],
                               total=sum(shop.by_id[i]['price']*count for i,count in shop.cart.items()))
        if act['name']=='trolley_contents':
            if k=='wrong-read':obs['lines_lines'][0]['qty']+=1
            if k=='failed-read':obs['partial']=True
        return d.p.result(r)
    d.p.Proxy.target=wire
    for i in ids:q.absorb(q.act('detail_product',{'chosen_item_id':i})['observation'])
    def call(role,args):
        job=a._Pending(q.roles[role],args,{})
        job.mark=q.call_mark(job.name,args)
        q.carry_out(job)
    states=[]
    for j,(i,line) in enumerate(zip(ids,c['lines'],strict=True)):
        call('cart',dict(verb_type='plus',article=i,count_needed=line['qty']))
        states.append(dict(lines=dict(q.cart_lines),issues=q.order_view()[-1],uncertain=q.cart_uncertain,
                           edit=q.cart_at,snapshot=q.cart_seen_at,echo=q.echo_at))
        if (j==0 and k=='read-first') or (j==1 and k=='recovered'):call('cart_view',{})
    if k=='opaque':q.unassigned_end.add(q.roles['cart_view'])
    if k=='low':q.max_steps=q.step+1
    if k=='late':q.started-=500
    if k=='grant':q.receipts[1]=(('order','prior'),[])
    if k=='held':q.order_paused=q.gate_key('order')
    if k=='pending-order':q.purchase_pending=True
    if k=='stopped':q.order_cancelled=True
    gates=[q.gate('order') for _ in range(2)]
    issue=q.dispatch_issue(q.roles['buy'],{})
    if k not in ('held','pending-order','stopped','late'):
        q.act(q.roles['buy'],{})
        if not shop.finish:q.act(q.roles['refuse'],{})
    calls=[act['name'] for act,_ in shop.history]
    assert calls.count('trolley_contents')<=1 and calls.count('put_quantity')==2
    assert sum(name in ('submit_purchase','decline') for name in calls)<=1 and q.billed==q.msg_used==0
    assert q.step<=q.max_steps and not any(ev.get('kind') in ('crash','soft_crash') for ev in q.trace)
    return dict(calls=calls,states=states,gates=gates,issue=issue,finish=shop.finish or 'held',
                result=shop.verdict(),reads=calls.count('trolley_contents'),cart=dict(shop.cart),wire=prior.digest(shop.history))

def scope(a,c,k):
    q=p.setup(a,c)
    wanted=c['lines'][1]
    group=sorted((r['price'],r['id']) for r in c['products'] if h.matches(r,wanted))
    low=group[0][1]
    high=next(i for price,i in group if price>group[0][0])
    q.request+=' The second item must include a stand.'
    shop=h.Shop(c)
    d.p.Proxy.target=lambda path,b:d.p.result(shop.respond(b))
    for ident in (low,high):
        row=q.act('detail_product',{'chosen_item_id':ident})['observation']
        row['includes_stand']=ident==high
        q.absorb(row)
    if k=='known':q.items[1].musts=['includes_stand: yes']
    args=dict(verb_type='plus',article=high,count_needed=wanted['qty'])
    note=q.reconsider_edit(args)
    return dict(note=note,required=high,without=low,steps=q.step,messages=q.msg_used)
def study():
    c=next(c for c in p.panel.schedule() if len(c['lines'])==2 and not c['approval'] and c['hidden'] is None and c['mode']=='basket')
    plain=next(c for c in p.panel.schedule() if len(c['lines'])==2 and not c['approval'] and c['lines'][1]['criterion'] is None
               and len({r['price'] for r in c['products'] if h.matches(r,c['lines'][1])})>1 and c['mode']=='basket')
    groups={}
    for arm in ('','K','R','KR','Y','PVWU',t.UNGUARDED,t.GUARDED,t.FINAL):
        a=d.load(t.trial(arm))
        groups[arm or 'v8']=dict(chains={k:run(a,c,k) for k in CASES},
            category={k:scope(a,plain,k) for k in ('known','omitted')},
            preserved={k:d.run(a,k) for k in ('stock/line-zero','stock/line-short','stock/line-okay')})
    for arm in ('D','J'):
        a=d.load(t.trial(arm))
        groups[arm]=dict(preserved={k:d.run(a,k) for k in ('stock/line-zero','stock/line-short','stock/line-okay')})
    return d.e.normalized(groups)
if __name__=='__main__':
    assert __debug__
    print(o.encode(study()),end='')
