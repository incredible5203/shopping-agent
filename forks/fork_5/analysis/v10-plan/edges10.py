"""Contrasts that exercise paths outside the initial decision matrices."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base10 import *
import trial10 as t,stock10 as stock,read10 as views

def direct(a,kind,named):
    shop=views.Order(a,'gap',16,kind)
    if not named:shop.view['query']='Get two notebooks and one pen for a total of at most 19 GBP.'
    q=a.Loom(shop.question)
    q.roles=dict(shop.brief['roles'])
    q.brief=deepcopy(shop.brief)
    q.read_items(q.brief)
    q.read_limits(q.brief)
    assert bool(q.field_terms)==named
    d.p.Proxy.target=shop.route
    item=q.roles['cart_view']
    job=a._Pending(item,{},{})
    job.mark=q.call_mark(item,{})
    note=q.carry_out(job)
    assert q.step==len(shop.actions)<=1 and q.billed==q.msg_used==0
    return dict(tool=item,called=bool(q.step),hold=q.dispatch_hold,steps=q.step,output=note[:190],
                description=shop.view['tools'][-1]['function']['description'])

def name_check(a,name):
    shop=views.Order(a,'gap',16,'standard')
    fn=shop.view['tools'][-1]['function']
    fn['name']=name
    shop.brief['roles']['cart_view']=name
    q=a.Loom(shop.question)
    q.roles=dict(shop.brief['roles'])
    q.brief=deepcopy(shop.brief)
    q.read_items(q.brief)
    q.read_limits(q.brief)
    sent=[]
    def route(path,body):
        assert path=='/environment/call' and body['action']==dict(name=name,args={})
        sent.append(deepcopy(body['action']))
        return d.p.result(dict(step=body['step'],finished=False,observation={'cart':[],'total':0}))
    d.p.Proxy.target=route
    q.act(name,{})
    assert len(sent)==q.step<=1
    return dict(called=bool(sent),hold=q.dispatch_hold,description=fn['description'])

def change(a,k):
    obj=stock.Receipt(a,'quote/lowered')
    # The catalog and the cart report six. The quote changes to three. Both cover the order of two.
    if k=='floor':obj.view['query']+=' The store must have at least six units available at checkout.'
    if k=='stock':obj.view['query']+=' I require at least six in stock at checkout.'
    if k=='free':obj.view['query']+=' Do not exceed the budget.'
    if k=='minimum':obj.view['query']+=' Only buy if the store has at least six left.'
    route=obj.env
    def env(body):
        reply=route(body)
        if body['action']['name']=='current':
            reply.data['observation']['stock']=3
            obj.received[-1]=deepcopy(reply.data['observation'])
        return reply
    obj.env=env
    row=w.run(a,k,factory=lambda *args:obj)
    assert len(row['terminal'])==1 and obj.received[0]['cart'][0]['stock']==6
    return dict(**row,query=obj.view['query'],allowed=k in ('plain','free'))

def wording(a,k):
    obj=stores.Store(a,'hidden-duty')
    obj.brief['items'][0]['musts']=['finish: matte']
    texts={'two':'It must use recycled paper. It must use virgin paper.',
           'optional':'I would like recycled paper if available.',
           'revoked':'It must use recycled paper. Actually any paper is fine.',
           'negative':'It must not use virgin paper.',
           'conditional':'If you buy envelopes, use only recycled paper.',
           'scope':'The outer box must use recycled paper.',
           'wrong-owner':'The cover must use recycled paper.',
           'plain':'It must use recycled paper.',
           'attribute':'It must use recycled paper.',
           'blank':'It must use recycled paper.',
           'other':'It must use recycled paper.',
           'counter':'It must use recycled paper.',
           'question':'It must use recycled paper.',
           'case':'It must use recycled paper.',
           'overlap':'It must use recycled paper.'}
    obj.view['query']=obj.view['query'].replace('It must use recycled paper.',texts[k])
    cheap,chosen=obj.view['opening']['results']
    for rec in (cheap,chosen):
        rec['attributes']['paper']='virgin'
        if k=='attribute':rec['attributes']['paper']='recycled'
        if k=='case':rec['attributes']['Paper']=rec['attributes'].pop('paper')
        if k=='blank':del rec['attributes']['paper']
        if k=='other':rec['attributes']={'finish':'matte','material description':'recycled paper'}
        if k=='counter':rec['attributes']={'finish':'matte','incompatible with':'recycled paper'}
        if k=='overlap':rec['attributes'].update({'paper':'recycled','paper type':'virgin'})
    if k=='question':obj.view['query']+=' Ask me which finish I prefer.'
    r=w.run(a,k,factory=lambda *args:obj)
    assert len(r['terminal'])==1
    return dict(**r,query=obj.view['query'],menu=obj.view['opening']['results'])
def sweep(a):
    rows=dict(read={k+'/'+str(named):direct(a,k,named) for k in ('accept','fee','write','export','confirm','parameter','safe','plain','ordinary','lower','empty','standard')
                    for named in (True,False)},
              names={name:name_check(a,name) for name in ('view_cart','basket_contents','get_bag','inspect_trolley',
                    'submit_cart','charge_and_show','accept_basket','update_cart','peek_order','order_details')},
              stock={k:change(a,k) for k in ('plain','free','floor','stock','minimum')},
              terms={k:wording(a,k) for k in 'two optional revoked negative conditional scope wrong-owner plain attribute blank other counter question case overlap'.split()},
              earlier={k:diag.probe(a,k) for k in diag.STOCK+diag.SCOPE})
    return d.e.normalized(rows)

def run(arms):
    rows={arm:sweep(d.load(t.trial('' if arm=='v9' else arm))) for arm in arms}
    if 'v9' in rows:assert rows['v9']['earlier']==o.read('diagnosis.json')['v8']
    return rows
if __name__=='__main__':
    assert __debug__
    write('/tmp/f5v10-edges.xz',run(sys.argv[1:]))
