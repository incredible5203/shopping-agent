"""Stress the position of continuation advice under the existing authority and resource checks."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base8 import *
import trial8 as t, stores8 as s

CASES='unseen known cap tight expired pending prior approved paused cancelled bound held-credit calls wrong-count discard bad-must exact'.split()
def check(a,c,k):
    q=p.setup(a,c)
    shop=h.Shop(c)
    d.p.Proxy.target=lambda path,b:d.p.result(shop.respond(b))
    valid,wrong=[ids[0] for _,ids in m.proposed(c)]
    for ident in ([valid,wrong] if k in ('known','cap','exact') else [wrong]):
        q.absorb(q.act('detail_product',{'chosen_item_id':ident})['observation'])
    q.note_read('browse',{'query':'all'},dict(products=[{'id':wrong}],nextPageToken='next'))
    args=dict(verb_type='plus',article=wrong,count_needed=q.items[0].qty)
    if k=='cap':q.total_bound=(q.listed_price(valid)*q.items[0].qty-1,q.brief['budget_unit'])
    if k=='tight':q.max_steps=q.step+2
    if k=='expired':q.started-=500
    if k=='pending':q.purchase_pending=True
    if k=='prior':q.receipts[1]=(('order','prior'),[])
    if k=='approved':q.gate_ok.add(q.gate_key('order'))
    if k=='paused':q.order_paused=q.gate_key('order')
    if k=='cancelled':q.order_cancelled=True
    if k=='bound':q.bound=[(1,2)]
    if k=='held-credit':q.no_credit=True
    if k=='calls':q.calls=q.limits.all_calls
    if k=='wrong-count':args['count_needed']+=1
    if k=='discard':args['verb_type']='discard'
    if k=='bad-must':q.items[0].musts=['material: cotton']
    if k=='exact':args['article']=valid
    old=q.step,q.billed,q.msg_used,q.calls
    first=q.reconsider_edit(args)
    again=q.reconsider_edit(args)
    assert not again and not shop.cart and not q.cart_lines and old==(q.step,q.billed,q.msg_used,q.calls)
    return dict(first=first,again=again,steps=q.step,messages=q.msg_used,paid=q.billed)
def study():
    c=next(c for c in p.panel.schedule() if c['mode']=='specified' and len(list(m.proposed(c)))==2 and len(c['products'])>8)
    data={}
    for arm in ('','C','CN',t.LATE,t.FINAL):
        a=d.load(t.trial(arm))
        cases={k:check(a,c,k) for k in CASES}
        for k,r in cases.items():
            want=k=='known' or ('N' in arm and k in ('unseen','cap'))
            assert bool(r['first'])==want,(arm,k,r)
            if want and arm:assert 'More results remain.' in r['first'] and 'Inspect ' not in r['first']
        runs={}
        for k in ('no-match','redundant','together','wrong-value','empty-partial'):
            obj=s.Shop(a,k)
            obj.view['opening']['next_cursor']='more'
            r=w.run(a,k,factory=lambda *args:obj)
            assert len(r['terminal'])==1 and len(r['contacts'])<=obj.brief['messages']
            assert r['outcome']=='leave' and not obj.offers and r['steps']<=obj.view['max_steps']
            runs[k]=r
        data[arm or 'v7']=dict(cases=cases,stores=runs)
    return d.e.normalized(data)
if __name__=='__main__':
    assert __debug__
    print(o.encode(study()),end='')
