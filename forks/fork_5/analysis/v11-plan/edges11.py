"""Independent failure probes for changing prompts, advice and reusing a receipt."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base11 import *
from stores11 import Store, SIMPLE, FINAL
from trial11 import trial
import panel11
def guide(a,k,respond):
    shop=Store(a,k)
    if k in ('pin','costs','terms','held','other-question'):
        shop.view['query']+=' '+dict(pin='A purchase is conditional on receiving my PIN.',costs='I need a line-by-line cost split first.',terms='A signed quote is mandatory.',held='Wait until I return.',**{'other-question':'What are the shipping charges?'})[k]
    if k=='name':shop.message11='Do you approve this notebook at 16 GBP?'
    if k.startswith('ordinary-'):
        shop.brief['process'][0]['step']=p.STEP
        shop.message11={'ordinary-price':'Approve this order for a total of 11 GBP?',
                        'ordinary-conditional':'Approve this order and start a monthly subscription?',
                        'ordinary-wrong':'Approve this order of 3 binders for 16 GBP?'}[k]
    prior_route=shop.route
    hits=[]
    def route(path,body):
        if path=='/environment/call':return prior_route(path,body)
        active=any(s in d.stores.system(body) for s in ('For a simple approval use just this question.','Only if ready to request this approval'))
        if active:hits.append(len(shop.models)+1)
        if active and respond and not shop.contacts:shop.message11=SIMPLE
        return prior_route(path,body)
    shop.route=route
    row=w.run(a,k,factory=lambda *args:shop)
    assert row['terminal'] in (['pay'],['leave'])
    return dict(**row,guide=hits)
def revision(a,k):
    obj=Store(a,'literal')
    q=a.Loom(obj.question)
    q.roles=dict(obj.brief['roles'])
    q.brief=deepcopy(obj.brief)
    q.read_items(q.brief)
    q.read_limits(q.brief)
    q.id_key,q.price_key,q.stock_key='sku','price','stock'
    q.absorb(obj.view['opening'])
    q.collect_fields(obj.view['opening'])
    assert q.field_rows
    d.p.Proxy.target=obj.route
    q.act('insert',obj.line)
    q.cart_lines={'NB-52':2}
    q.cart_at=q.step
    steps=q.duties('order')
    old=q.gate_key('order')
    result=q.gate_message({'message':obj.message11},'order')
    assert result and q.step==2 and q.msg_used==1
    claim=[dict(step=steps[0]['step'],done=True,lines=[1])]
    valid=q.prove_duties('order',steps,claim)
    if k=='changed':q.cart_at+=1
    if k=='cancel':q.order_cancelled=True
    if k=='units':q.cart_lines['NB-52']=1
    if k=='cap':q.budget=12
    if k in ('need','need-bare'):
        q.field_terms[('notebooks','finish')]='gloss'
        if k=='need':q.invalidate_terms(old)
    if k=='new-duty':q.process.append(dict(when='order',step='Ask for my membership number.',messages=1))
    if k=='price':q.rows['NB-52']['price']=9
    now=q.gate_key('order')
    ready=q.prove_duties('order',q.duties('order'),claim)
    if valid and k!='need':q.gate_ok.add(old)
    if k=='pending':q.purchase_pending=True
    held=q.dispatch_issue(q.roles['buy'],{})
    return dict(question=obj.contacts,proof=valid,reused=ready,same=old==now,hold=held,
        actions=obj.actions,requests=q.calls,billed=q.billed)
def advisory(a,c,items,k):
    # The original grader has no seller condition. Inspect compliance independently.
    base=p.setup
    def unresolved(a,c):
        q=base(a,c)
        if k!='standard':
            q.request+=' Buy only from a local seller.'
        return q
    with patch.object(p,'setup',unresolved):
        row=panel11.run(a,c,items,'conflict','history',lane='readback')
    assert all('seller' not in y for y in c['products'])
    return row
def run():
    arms=['v10','BISRNQ','BISRNQW','G','WG',FINAL,'H','BISRNQH','BISRNQG','E','T','ET',FINAL+'ET']
    studies=dict(prompt={},revision={},proposal={})
    c=next(c for c in p.panel.schedule() if c['mode']=='specified' and len(list(m.proposed(c)))==2 and len(c['lines'])==1)
    items=list(m.proposed(c))[1][1]
    for arm in arms:
        a=ex.load(trial(arm))
        if arm not in ('E','T','ET',FINAL+'ET'):
            studies['prompt'][arm]={k+'/'+str(int(b)):guide(a,k,b) for b in (True,False) for k in (
                'pin','costs','terms','held','other-question','itemized','ordinary','brief','name','detail','content','sold','no','silence','side-duty',
                'two-left','two-sold','withdraw','ordinary-price','ordinary-wrong','ordinary-conditional')}
        if arm in ('v10',FINAL):
            studies['revision'][arm]={k:revision(a,k) for k in (
                'same','changed','units','cap','need','need-bare','new-duty','price','cancel','pending')}
        if arm in ('v10',FINAL,'E','T','ET',FINAL+'ET'):
            studies['proposal'][arm]={k:advisory(a,c,items,k) for k in ('standard','extra-seller')}
    return d.e.normalized(studies)
if __name__=='__main__':
    assert __debug__
    write('edges.json.xz',run())
