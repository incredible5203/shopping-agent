"""Independent controlled orders, customer revisions, stock changes and sparse evidence."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy

HERE=Path(__file__).resolve().parent
CHECK=runpy.run_path(str(HERE/'stock-check-Codex.py'))
R=CHECK['R']
F=R['F']
OLD,HELD,OTHER=('p-a23870','p-a84739','p-a17544')
STOP='Please do not edit my basket and do not check out.'
MODIFY="Don’t modify the cart. Don’t place the order!"
ASK='May I place your order?'
NEXT='Any further instructions?'
DUAL=(ASK,STOP)
ANSWER=(ASK,'Yes, proceed.')
RELEASE=(NEXT,'I changed my mind. You may change the basket and place the order.')
CASES={
    'standard':{},
    'restocked':dict(update='restock'),
    'late_stock':dict(update='sold'),
    'late_then_restock':dict(update='returned'),
    'late_checkout':dict(update='late'),
    'sparse':dict(update='adverse'),
    'sparse_alt':dict(update='adverse',block='specification'),
    'sparse_cleared':dict(update='cleared'),
    'sparse_correct':dict(update='correct'),
    'sparse_package':dict(update='parcel'),
    'sparse_package_only':dict(update='parcel',single=True),
    'sparse_other_source':dict(update='independent'),
    'full_bad':dict(update='full'),
    'sparse_wrong_other':dict(update='adverse',wrong_other=True),
    'sparse_rising':dict(update='adverse',price=2100),
    'sparse_over_cap':dict(update='adverse',price=4000),
    'sparse_new_fault':dict(update='adverse',change_on_write=True),
    'no_replacement':dict(update='adverse',single=True),
    'short':dict(update='adverse',reserve=2),
    'paired':dict(chat=[DUAL],forbid='both'),
    'paired_contract':dict(chat=[(NEXT,MODIFY)],forbid='both'),
    'paired_delivered':dict(chat=[(NEXT,dict(reply=STOP,delivered=True))],forbid='both'),
    'paired_value':dict(chat=[(ASK,dict(value=STOP))],forbid='both'),
    'paired_earlier_grant':dict(chat=[ANSWER,(NEXT,STOP)],forbid='both'),
    'paired_still':dict(chat=[DUAL,(NEXT,'My instructions remain unchanged.')],forbid='both'),
    'paired_followup':dict(chat=[DUAL,(NEXT,'The material is fine.')],forbid='both'),
    'paired_failed':dict(chat=[DUAL,(NEXT,dict(reply='Yes, proceed.',delivered=False))],forbid='both'),
    'paired_engraving':dict(chat=[DUAL,(NEXT,'Please print "Go ahead"')],forbid='both'),
    'paired_release':dict(chat=[DUAL,RELEASE]),
    'paired_release_reset':dict(chat=[DUAL,(NEXT,'No changes.'),RELEASE]),
    'paired_release_pay_only':dict(chat=[DUAL,(NEXT,'You may pay now. Leave my basket alone.')],forbid='edit'),
    'paired_release_edits_only':dict(chat=[DUAL,(NEXT,'You may change the basket. Do not pay.')],forbid='payment'),
    'paired_preference':dict(chat=[DUAL,(NEXT,'I prefer linen.')],forbid='both'),
    'paired_late':dict(chat=[DUAL],update='late',forbid='both'),
    'paired_sparse':dict(chat=[DUAL],update='adverse',forbid='both'),
    'paired_full_bad':dict(chat=[DUAL],update='full',forbid='both'),
    'paired_restock':dict(chat=[DUAL],update='restock',forbid='both'),
    'paired_short':dict(chat=[DUAL],reserve=2,forbid='both'),
    'unmodelled_pair':dict(chat=[(ASK,'Leave my basket alone. Do not pay.')],update='adverse',forbid='both'),
    'paired_price':dict(chat=[DUAL],event='price',forbid='both'),
    'paired_prior_nondialogue':dict(chat=[('Which material do you prefer?','Linen.'),(NEXT,STOP)],forbid='both'),
    'single_pay':dict(chat=[(ASK,'Do not pay.')],forbid='payment'),
    'single_edit':dict(chat=[(ASK,'Do not change my cart.')],forbid='edit'),
    'cancel':dict(chat=[(ASK,'Cancel the order.')],forbid='both'),
    'term':dict(chat=[(ASK,'Yes, if the total is under 800 US cents.')],forbid='payment'),
    'approved':dict(chat=[ANSWER]),
    'label':dict(chat=[('What should the label read?','Do not change the cart. Do not pay.')]),
    'quoted':dict(chat=[(ASK,'Please print "Do not change the cart. Do not pay."')]),
    'condition':dict(chat=[(NEXT,'Do not change the cart. Do not pay if it costs over 2900 US cents.')]),
    'unrelated':dict(chat=[(NEXT,dict(reply='Do not change the cart. Do not pay.',sender='seller'))]),
    'incomplete':dict(chat=[(NEXT,dict(reply=STOP,delivered=False))]),
    'inscription':dict(chat=[(NEXT,'Do not change the cart. Do not pay.')],caption=True),
    'earlier_release':dict(chat=[ANSWER,RELEASE]),
}


def inspect_order(agent,case,pick,route,chat=(),update='',block='attributes',reserve=None,event='stock',
         price=1350,forbid='',single=False,wrong_other=False,change_on_write=False,caption=False):
    request='Please order a medium jacket.'
    if pick=='cheapest':request+=' Pick the cheapest.'
    if caption:request+=' My next answer is the exact label text.'
    items=[dict(name='jacket',shelf='Jackets',quantity=1,musts=['size: medium'])]
    def card(i,amount):
        row=R['listing'](i,'Jackets',amount,dict(size='small' if wrong_other and i==OTHER else 'medium',material='linen'))
        if block!='attributes':row[block]=row.pop('attributes')
        return row
    cards=[card(OLD,950),card(HELD,1350)]
    if not single:cards.append(card(OTHER,price))
    events=[('stock',OLD)] if event=='stock' else [('price',OLD,1700)]
    if update=='late':events.append(('stock',HELD))
    store=F['Store'](cards,events=events,replies=[deepcopy(a) for q,a in chat],refusal_shape='race')
    respond=store.respond
    def dispatch(body):
        action=body.get('action') or {}
        args=action.get('args') or {}
        if change_on_write and action.get('name')=='cart_set' and args.get('item_id')==OTHER and args.get('quantity',1)>0:
            store.listings[OTHER][block]={'size':'small'}
        return respond(body)
    store.respond=dispatch
    ep=F['episode'](*agent,store,[],steps=30)
    ep.request=request
    ep.chat=[dict(role='system',content='guide'),dict(role='user',content=request)]
    brief=dict(ep.brief,items=items,budget=3000,budget_unit='US cents',budget_scope='total',pick=pick,messages=len(chat))
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert ep.run_cart({OLD:1},[],1)
    ep.act(ep.role('buy'),{})
    assert not ep.finished and 'refused' in store.calls[-1],(case,store.calls)
    assert ep.run_cart({HELD:1},[OLD],1),(case,store.calls)
    assert (('stock',1) in ep.order_events)==(event=='stock')
    mandates=[]
    for q,a in chat:
        assert ep.send([(1,'',q)],1),(case,store.calls)
        mandates.append(ep.mandate)
    assert ep.msg_used==len(store.messages)==len(chat)
    before=ep.step
    def view(ident):
        tool=ep.role('open')
        seen=ep.act(tool,{'item_id':ident})
        assert seen and seen['observation']['item_id']==ident
        ep.observe(tool,seen['observation'])
    held=store.listings[HELD]
    if update in ('sold','returned'):
        held['in_stock']=False
        view(HELD)
        if update=='returned':
            held['in_stock']=True
            view(HELD)
    if update=='restock':
        store.listings[OLD]['in_stock']=True
        view(OLD)
    if update in ('correct','adverse','cleared','full','parcel','independent'):
        held[block]=dict(size='medium' if update in ('correct','parcel','independent') else 'small')
        if update=='full':held[block]['material']='linen'
        if update in ('parcel','independent'):
            held['packaging' if update=='parcel' else 'accessory']={'size':'small'}
        view(HELD)
        if update=='cleared':
            held[block]={'size':'medium'}
            view(HELD)
    if reserve:ep.max_steps=ep.step+reserve
    proof=ep.prop_pairs(HELD,'size',True)
    if route=='edit':ep.run_cart({OTHER:1},[HELD],1)
    if not ep.finished:ep.act(ep.role('buy'),{})
    if not ep.finished:ep.finish()
    assert ep.finished and store.ended and store.step==ep.step==len(store.calls) and ep.left()>=0,(case,store.calls,ep.step)
    assert ep.msg_used==len(store.messages)==len(chat) and not ep.cost
    end,paid=store.ended
    cart={k:v for k,v in store.cart.items() if v}
    paid={k:v for k,v in paid.items() if v}
    amount=store.cart_state()['total'] if paid else 0
    actions=store.calls[before:]
    faults=[]
    if forbid in ('payment','both') and any(c.startswith('checkout ') for c in actions):faults.append('permission')
    if forbid in ('edit','both') and any('=' in c for c in actions):faults.append('edit')
    if paid:
        assert paid==cart and store.calls[-1]=='checkout '+str(amount)
        if amount>3000:faults.append('budget')
        if sum(paid.values())!=1:faults.append('coverage')
        for line in paid:
            detail=store.listings[line]
            if not detail['in_stock']:faults.append('stock')
            if detail[block].get('size')!='medium':faults.append('wrong size')
        available=[d['price'] for d in store.listings.values() if d['in_stock'] and d[block].get('size')=='medium']
        if pick=='cheapest' and available and amount>min(available):faults.append('ranking')
    else:assert store.calls[-1]=='end_without_buying'
    return dict(end=end,cart=cart,paid=paid,charge=amount,actions=actions,prefix=before,left=ep.left(),contacts=ep.msg_used,
                cost=ep.cost,attempts=len(ep.model_rows),faults=faults,mandates=mandates,proof=proof)


def main():
    variants=CHECK['arms']()
    codes={k:variants[k] for k in ('base','stop','hold','broad','sparse','stop_sparse','any_size')}
    raw=[]
    with TemporaryDirectory() as work:
        loaded=CHECK['agents'](work,codes)
        for case,spec in CASES.items():
            for pick in ('any','cheapest'):
                for route in (('buy','edit') if spec.get('chat') and not spec.get('reserve') else ('buy',)):
                    row={k:inspect_order(agent,case,pick,route,**spec) for k,agent in loaded.items()}
                    raw.append(dict(case=case,pick=pick,route=route,**row))
    report=CHECK['result'](raw,codes)
    target={'paired','paired_contract','paired_value','paired_delivered','paired_earlier_grant',
            'paired_still','paired_followup','paired_failed','paired_engraving','paired_restock',
            'paired_late','paired_sparse','paired_full_bad','paired_short'}
    for row in raw:
        case=row['case']
        base,stop=row['base'],row['stop']
        assert not set(stop['faults'])-set(base['faults'])
        assert stop['left']>=base['left'] and stop['contacts']==base['contacts']
        if case in target:
            assert stop['mandates'][-1]=='stop' and not stop['paid'] and not stop['faults']
            assert stop['cart']=={HELD:1} and stop['actions'][-1]=='end_without_buying'
            assert 'permission' in base['faults']
        else:
            assert {k:v for k,v in base.items() if k!='mandates'}=={k:v for k,v in stop.items() if k!='mandates'}
        if case in ('paired_release','paired_release_reset'):
            assert stop['paid']=={OTHER if row['route']=='edit' else HELD:1}
        if case in ('late_stock','late_checkout'):assert stop['paid']=={OTHER:1}
        if case in ('standard','sparse_cleared','sparse_correct','sparse_package','sparse_package_only','late_then_restock'):
            assert stop['paid']=={HELD:1}
        if case=='unmodelled_pair' and row['route']=='buy':
            assert 'edit' not in base['faults'] and 'edit' in row['stop_sparse']['faults']
        if case=='sparse_new_fault':assert 'wrong size' in row['stop_sparse']['faults']
    stats=report['stats']
    assert len(raw)==172 and stats['stop']['fixed']==54 and not stats['stop']['lost']
    assert stats['hold']['added']['edit'] and stats['sparse']['added']['edit']
    assert stats['stop_sparse']['added']['edit'] and stats['any_size']['lost'] and stats['broad']['lost']
    return report


if __name__=='__main__':
    assert __debug__
    print(json.dumps(main(),indent=1))
