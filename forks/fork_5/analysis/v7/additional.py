"""Independent store envelopes, read authority and pre-edit checks for the built bytes."""
from copy import deepcopy
from collections import Counter
import json
from common7 import d, p, w, h, m
from stores7 import Store

READS = ('relabel','extra-key','stateful','fake-read','negative-total','wrong-units','wrong-amount',
         'detail-extra','unreadable','echo-negative','echo-missing','recheck-due')
SNAPSHOTS = ('group-clean','group-stale','group-denied','group-line-pending','group-line-valid')
QUOTES = ('currency-alias','late-property','overlap','unit-missing','same-lower-stock','extra-approval')
PAY = {'relabel','group-clean','group-line-valid'}

class CartStore(Store):
    def __init__(self,a,label):
        super().__init__(a,'echo' if label in READS else 'same')
        self.label = label
        if label in READS:
            self.brief['roles']['cart_view']='read_basket'
            fn = self.view['tools'][-1]['function']
            fn.update(name='read_basket',description='Read current basket contents.')
            if label=='stateful':
                fn['parameters']['properties'].update(checkout={'type':'boolean'})
            if label=='fake-read':
                fn['description']='Read current basket contents and finalize.'
        if label=='overlap':
            self.view['query']=self.view['query'].replace('"finish" exactly "matte"','"title" exactly "blue"')
            self.view['opening']['results'][0]['attributes']={'title':'blue'}

    def env(self,body):
        action=body['action']
        name=action['name']
        if name=='read_basket':
            assert not action['args']
            body=deepcopy(body)
            body['action']['name']='view_cart'
        reply=super().env(body)
        obs=reply.data['observation']
        k=self.label
        if name=='insert':
            if k in SNAPSHOTS:
                inner={'items':[dict(sku='NB-52',units=2)],'total':16}
                if k=='group-stale':inner['stale']=True
                if k=='group-denied':inner['success']=False
                if k=='group-line-pending':inner['items'][0]['status']='pending'
                if k=='group-line-valid':inner['items'][0].update(confirmed=True,partial=False)
                obs={'basket':inner,'currency':'GBP'}
            if k=='echo-negative':obs['qty']=-2
            if k=='echo-missing':obs.pop('qty')
        if name=='read_basket':
            self.actions[-1]=deepcopy(action)
            line=obs['lines'][0]
            obs={'basket_lines':[line],'grand_total':16}
            if k=='extra-key':obs['unverified']=False
            if k=='negative-total':obs['grand_total']=-16
            if k=='wrong-units':line['qty']=2.0
            if k=='wrong-amount':line['price']=True
            if k=='detail-extra':line['name']='Changed after edit'
            if k=='unreadable':obs={'basket_lines':['NB-52'],'grand_total':16}
        if name=='consult' and k=='recheck-due':
            self.clock=272.
        if name=='current':
            if k=='currency-alias':obs['currency_code']='GBP'
            if k=='late-property':obs['properties']={'finish':'matte'}
            if k=='unit-missing':obs.pop('currency')
            if k=='same-lower-stock':obs['stock']=5
            if k=='extra-approval':obs['approved']=True
        self.received[-1]=deepcopy(obs)
        reply.data['observation']=obs
        return reply

def exercise(a,k):
    row=w.run(a,k,factory=CartStore)
    actions=[r['name'] for r in row['actions']]
    expected='pay' if k in PAY else 'leave'
    assert row['terminal']==[expected] and row['outcome']==expected and row['end'],(k,row)
    assert row['steps']<=8 and len(row['contacts'])<=1 and row['unknown']==0
    assert actions.count('read_basket')<=1
    if k in ('fake-read','stateful','echo-negative','echo-missing'):
        assert 'read_basket' not in actions
    if k in READS and k not in ('relabel','recheck-due') or k in SNAPSHOTS and k not in PAY:
        assert not row['contacts'], (k,row)
    if k in PAY:
        assert actions[-3:]==['consult','current','submit_order']
    if k=='relabel':assert actions[:2]==['insert','read_basket']
    if k=='recheck-due':assert actions==['insert','read_basket','consult','refuse_order']
    return row

EDITS = ('conflict','unverified','empty','exact','bound','revoked','different-unit','cap','tight','discard',
         'quantity','paused','calls','unresolved','other-duty','gone','repeated','wrong-schema','prior','pending')

def advice(a,case,k):
    shop = h.Shop(case)
    q = p.setup(a,case)
    d.p.Proxy.target=lambda path,b:d.p.result(shop.respond(b))
    valid,wrong=[ids[0] for _,ids in m.proposed(case)]
    for ident in (valid,wrong):
        q.absorb(q.act('detail_product',{'chosen_item_id':ident})['observation'])
    (scope,prop),=q.field_terms
    value=q.field_terms[(scope,prop)]
    assert q.field_rows[valid]==(scope,{prop:value})
    q.field_rows[wrong]=(scope,{prop:'contradictory'})
    qty=q.items[0].qty
    args=dict(verb_type='plus',article=wrong,count_needed=qty)
    if k in ('unverified','empty'):
        q.field_rows[wrong]=(scope,{})
        q.rows[wrong]['facts']={'width':'small','length':'long'} if k=='unverified' else {}
    if k=='exact':args['article']=valid
    if k=='bound':q.bound=[(1,2)]
    if k=='revoked':q.order_cancelled=True
    if k=='different-unit':q.rows[valid]['currency']='EUR'
    if k=='cap':q.total_bound=(q.listed_price(valid)*qty-1,q.brief['budget_unit'])
    if k=='tight':q.max_steps=q.step+2
    if k=='discard':args['verb_type']='discard'
    if k=='quantity':args['count_needed']+=1
    if k=='paused':q.order_paused=q.gate_key('order')
    if k=='calls':q.calls=q.limits.all_calls
    if k=='unresolved':q.field_terms[(scope,prop)]=False
    if k=='other-duty':q.items[0].musts=['material: cotton']
    if k=='gone':q.gone[valid]=q.step
    if k=='wrong-schema':
        q.schemas=deepcopy(q.schemas)
        q.schemas[q.roles['cart']]['properties']['article']['type']='number'
    if k=='prior':q.receipts[1]=(('order','prior'),[])
    if k=='pending':q.purchase_pending=True
    first=q.reconsider_edit(args)
    again=q.reconsider_edit(args)
    assert bool(first)==(k in ('conflict','unverified','repeated')) and not again,(k,first,again)
    if first:
        assert json.loads(first.split(' Inspect ',1)[1])==valid
        assert ('unverified' in first)==(k=='unverified')
    assert not shop.cart and q.step==2 and q.msg_used==0 and q.billed==0
    return dict(note=first,again=again,steps=q.step,messages=q.msg_used,paid=q.billed)

def run(a,sha):
    stores={k:exercise(a,k) for k in READS+SNAPSHOTS+QUOTES}
    case=next(c for c in p.panel.schedule() if c['mode']=='specified' and len(list(m.proposed(c)))==2)
    edits={k:advice(a,case,k) for k in EDITS}
    return dict(sha256=sha,stores=stores,edits=edits,summary=dict(Counter(r['outcome'] for r in stores.values())))
