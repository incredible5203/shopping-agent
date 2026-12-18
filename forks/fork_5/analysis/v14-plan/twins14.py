"""Show why a repeated additive edit cannot be inferred from a missing line."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from regress14 import *

def replay(a,c,mode):
    q=p.setup(a,c)
    shop=h.Shop(c)
    ids=list(panel.m.proposed(c))[0][1]
    snapshots=[]
    def route(path,body):
        assert path=='/environment/call',path
        response=shop.respond(body)
        act=body['action']
        obs=response['observation']
        if act['name']=='put_quantity':
            obs['ok']=True
            if act['args']['article']==ids[0]:
                obs['stale']=True
                if mode=='lost':shop.cart.pop(ids[0])
        if act['name']=='trolley_contents' and mode=='masked':
            lines=[v for v in obs['lines_lines'] if v['id']!=ids[0]]
            obs.update(lines_lines=lines,grand_total_cost=sum(v['price']*v['qty'] for v in lines))
        snapshots.append(deepcopy([act,obs]))
        return d.p.result(response)
    d.p.Proxy.target=route
    for i in ids:q.absorb(q.act('detail_product',{'chosen_item_id':i})['observation'])
    for i,item in zip(ids,q.items,strict=True):
        job=a._Pending(q.roles['cart'],dict(verb_type='plus',article=i,count_needed=item.qty),{})
        job.mark=q.call_mark(job.name,job.args)
        q.carry_out(job)
    echo=q.echo_at
    ready,reason=q.gate('order')
    assert snapshots[-1][0]['name']=='trolley_contents'
    before=deepcopy(snapshots)
    actual=dict(shop.cart)
    counter=deepcopy(shop)
    repeat=next(action for action,_ in snapshots if action['name']=='put_quantity')
    counter.respond(dict(step=len(counter.history)+1,action=repeat))
    if ready:q.act(q.roles['buy'],{})
    if not shop.finish:q.act(q.roles['refuse'],{})
    assert shop.finish==('order' if mode=='present' else 'decline')
    return dict(observed=before,actual=actual,repeated=dict(counter.cart),required=q.items[0].qty,
                first=ids[0],issue=reason or q.dispatch_hold,terminal=shop.finish,verdict=shop.verdict(),steps=q.step,
                echo_before=echo,echo_after=q.echo_at,contacts=shop.messages)

def run():
    data={}
    for arm in ('v13',FINAL):
        a=ex.load(variant(arm))
        results={}
        for c in p.panel.schedule():
            if len(c['lines'])!=2 or c['hidden'] is not None or c['approval']:continue
            pair={k:replay(a,c,k) for k in ('lost','masked','present')}
            assert pair['lost']['observed']==pair['masked']['observed']
            for k,n in [('lost',1),('masked',2)]:
                r=pair[k]
                assert r['repeated'][r['first']]==n*r['required']
            results[c['task']]=pair
        data[arm]=results
    assert data['v13']==data[FINAL] and len(data[FINAL])>=3
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    data=run()
    print(len(data[FINAL]))
    write('twins.json.xz',data)
