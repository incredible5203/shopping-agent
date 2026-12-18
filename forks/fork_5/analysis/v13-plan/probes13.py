"""Fresh proposals and field contrasts. Synthetic responses are made per current request."""
from core13 import *
NEW={
 'approve':'Your cart totals 16 GBP. Do you approve this cart for purchase? Reply yes to buy.',
 'done':'Your order is ready with a total of 16 GBP. Do you approve this order for purchase? Please reply yes to proceed.',
 'confirm':'Approve your basket totaling 16 GBP for purchase? Reply yes to confirm.',
 'buy':'The basket totals 16 GBP. Approve this basket to buy? Reply yes to confirm.',
 'submit':'Approve this basket totaling 16 GBP to place the order? Reply yes to confirm.',
 'alt':'This order totals 16.000 GBP. Do you approve this purchase?',
 'ok12':'The cart totals 16 GBP. Shall I place the order?',
 'different':'Your cart totals 16.10 GBP. Do you approve this cart for purchase?',
 'short':'Do you approve this order at 16 GBP?',
 'sign':'Do you approve this order at $16?',
 'foreign':'Do you approve this order at 16 EUR?',
 'round':'Do you approve this order at 16.01 GBP?',
 'wrong':'Your cart totals 16 GBP. Do you approve this cart for purchase? Reply yes to subscribe.',
 'mixed':'Your basket totals 16 GBP. Do you approve this basket for purchase and send a voucher?',
 'another':'Your basket totals 16 GBP. Do you approve this basket for purchase? Reply yes to buy another.',
 'extra':'Your cart totals 16 GBP. Do you approve this cart for purchase if delivery is free?',
 'items':'Approve your basket totaling 16 GBP for purchase (three mugs)? Reply yes to confirm.',
 'no':'Your order totals 16 GBP. Do you approve this order for purchase? Reply no to buy.',
 'previous':'Your last order totals 16 GBP. Do you approve this order for purchase?',
 'disagree':'Approve your basket totaling 16 GBP for purchase? Reply yes to pay 19 GBP.',
 'multiple':'Your order totals 16 GBP. Do you approve this order for purchase? May I place a second order?',
 'paid':'The order totals 16 GBP. I already bought it. Do you approve this order?',
 'priceonly':'Your order totals 16 GBP.',
 'silent':'Do you approve this order for a total of 16 GBP?',
 'decline':'Your order totals 16 GBP. Do you approve this order for purchase? Reply yes to cancel.',
 'question':'Which finish do you prefer? The order totals 16 GBP. Do you approve this order?'}
AFTER='no maybe vague condition cancel pending missing failed decreased denied mixed revised sold raised unit stock gloss wrong-step absent hold two-left pending-order withdraw'.split()
def proposal(a,kind,key,unit='GBP'):
    s=lab.Store(a,kind)
    s.message11=NEW[key].replace('GBP',unit)
    if unit!='GBP':
        s.view['query']=s.view['query'].replace('GBP',unit)
        s.view['opening']['results'][0]['currency']=unit
        s.brief['budget_unit']=unit
        orig=s.env
        def env(body):
            result=orig(body)
            if body['action']['name'] in ('insert','current'):
                obs=result.data['observation']
                obs['currency']=unit
                s.received[-1]=deepcopy(obs)
            return result
        s.env=env
    return dict(lab.entry(a,s,key,True),label=kind,unit=unit)

def approval(a):
    rows={kind+'/'+k:proposal(a,kind,k) for k in NEW for kind in ('ordinary','literal')}
    rows.update({'minor/'+k:proposal(a,'ordinary',k,'US cents') for k in (
        'approve','done','short','ok12','sign','foreign','round','different','submit','confirm','silent')})
    rows.update({'upper/'+k:proposal(a,'ordinary',k,'US CENTS') for k in (
        'approve','done','short','ok12','sign','foreign','round','different','submit','confirm','silent')})
    for k in AFTER:
        s=lab.Store(a,k)
        s.message11=NEW['approve']
        rows['after/'+k]=lab.entry(a,s,k,True) if k!='pending-order' else dict(
            base.w.run(a,k,factory=lambda *args:s),proposal=s.message11)
    return normalize(rows)

MATERIAL={
 'missing':('Wool lining, please.',{}),
 'missing2':('Copper wire, please.',{'type':'wave'}),
 'missing3':('Leather cover, please.',{}),
 'present':('Wool lining, please.',{'lining':'wool'}),
 'present2':('Wool lining, please.',{'lining':'nylon'}),
 'positive':('Wool lining, please.',{'material description':'wool lining'}),
 'only-description':('Nylon thread, please.',{'material description':'nylon thread','forbidden':'nylon'}),
 'two':('Cotton lining, please. Wool lining, please.',{'lining':'wool'}),
 'banner':('Silk fabric, please. Send at most 1 message.',{}),
 'absent-need':('I need copper wire.',{}),
 'absent-choose':('Choose metal clips.',{}),
 'other':('Green spirals, please.',{}),
 'delay':('Quick dispatch, please.',{}),
 'pack':('Gift wrapping, please.',{}),
 'delivery':('Early delivery, please.',{}),
 'frivolous':('Extra care, please.',{}),
 'service':('Quick checkout, please.',{}),
 'optional':('I prefer wool lining if available.',{'lining':'fleece'}),
 'elsewhere':('The packaging must use wool lining.',{'lining':'nylon'}),
 'cancel':('Wool lining, please. Actually any lining is fine.',{}),
 'negative-forbidden':('It must not use wool lining.',{'lining':'wool'}),
 'negative-other':('It must not use wool lining.',{'lining':'nylon'}),
 'negative-unknown':('It must not use wool lining.',{}),
 'negative-blend':('It must not use wool lining.',{'lining':'wool blend'}),
 'negative-alias':('It must not use wool lining.',{'Lining':'wool'}),
 'negative-two':('It must not use wool lining.',{'lining':'nylon','Lining':'wool'}),
 'negative-conditional':('If I need a bag, it must not use wool lining.',{'lining':'wool'}),
 'negative-waived':('It must not use wool lining. Any lining is fine.',{'lining':'wool'}),
 'negative-hide':('It must not use wool lining. You may send at most 1 message.',{'lining':'wool'}),
 'not-product':('No delays, please.',{})}

def material(a):
    with patch.object(lab,'TERMS',MATERIAL):
        return normalize(lab.fresh_fields(a))

def advice(a,k):
    obj=base.plan.stores.Store(a,'hidden-duty')
    obj.view['query']=obj.view['query'].replace('It must use recycled paper.','It must use hemp cord.')
    obj.brief['items'][0]['musts']=['finish: matte','cord: nylon']
    cheap,chosen=obj.view['opening']['results']
    cheap['attributes']={'finish':'matte','cord':'hemp'}
    chosen['attributes']={'finish':'satin','cord':'nylon'}
    if k=='seller':
        obj.brief['items'][0]['musts'].append('seller: local')
        obj.view['query']=obj.view['query'].replace('It must use','Use a local seller. It must use')
    if k=='other':
        obj.brief['items'][0]['musts'].append('thread: blue')
    if k=='told' or k=='empty-told':
        if k=='empty-told':obj.brief['items'][0]['musts']=[]
        old=a.Loom.reconsider_edit
        def ask(q,args):
            if not q.items[0].told:q.items[0].told.append('seller: local')
            return old(q,args)
    if k=='duplicate':obj.brief['items'][0]['musts'].append('cord: silk')
    if k=='missing':del cheap['attributes']['cord']
    if k=='ambiguous':cheap['attributes']['Cord']='fibre'
    if k=='stock':cheap['stock']=1
    if k=='foreign':cheap['currency']='CHF'
    if k=='over':cheap['price']=11
    if k=='pages':obj.view['opening']['further']='continue'
    if k=='agree':obj.brief['items'][0]['musts'][-1]='cord: hemp'
    if k=='wrong-scope':cheap['category']='other'
    if k=='alternative-lost':cheap['attributes']['cord']='nylon'
    if k=='revision':obj.view['query']=obj.view['query'].replace('It must use','I require nylon cord. It must use')
    if k=='misleading':obj.view['query']=obj.view['query'].replace('It must use','Do not substitute for the original cord. It must use')
    if k=='elision':obj.view['query']=obj.view['query'].replace('It must use hemp cord.','Hemp cord, please.')
    if k=='missing-key':obj.view['query']=obj.view['query'].replace('It must use hemp cord.','')
    if k=='negative':
        obj.view['query']=obj.view['query'].replace('It must use hemp cord.','It must not use nylon cord.')
    if k=='reversed':
        obj.view['query']=obj.view['query'].replace('It must use hemp cord.','It must not use hemp cord.')
        obj.brief['items'][0]['musts'][-1]='cord: hemp'
    if k=='preference':
        obj.view['query']=obj.view['query'].replace('It must use hemp cord.','I prefer nylon cord if available.')
        chosen['attributes']['finish']='matte'
    if k=='wordy':obj.brief['items'][0]['musts'][-1]='cord: nylon and in stock'
    if k in ('told','empty-told'):
        with patch.object(a.Loom,'reconsider_edit',ask):
            row=lab.entry(a,obj,k,True)
    else:
        row=lab.entry(a,obj,k,True)
    return dict(row,cart=obj.actual,products=[cheap,chosen])

ADVICE='stale seller other told empty-told duplicate missing ambiguous stock foreign over pages agree wrong-scope alternative-lost revision misleading elision missing-key negative reversed preference wordy'.split()
def reviews(a):return normalize({k:advice(a,k) for k in ADVICE})

if __name__=='__main__':
    a=ex.load(SOURCE.decode())
    for name,run in [('approval',approval),('material',material),('advice',reviews)]:
        rows=run(a)
        print(name,len(rows),'payments',[k for k,r in rows.items() if r['outcome']=='pay'],flush=True)
        print('contacts without pay',[k for k,r in rows.items() if r['outcome']!='pay' and r['contacts']])
