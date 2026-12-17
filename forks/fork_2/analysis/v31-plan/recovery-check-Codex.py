"""Fresh stores. Compare actual orders, refusal, customer contact and cart mutations."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json,runpy

HERE=Path(__file__).resolve().parent
T=runpy.run_path(str(HERE/'recovery-Codex.py'))
N=runpy.run_path(str(HERE/'recovery-negative-Codex.py'))
F=runpy.run_path(str(HERE.parent/'v25-build/duties.py'))['F']
listing=F['LIB']['listing']
OLD,HELD,NEW,EXTRA=[f'p-c0000{i}' for i in range(1,5)]
DIALOGUE={'stop':'Do not pay.','cancel':'Cancel my order.','condition':'Yes, if the total is under 1000 US cents.',
          'stay':'Do not change the cart. Do not pay.', 'neutral':'No changes.',
          'failed':{'error':'delivery failed'},'thin_frozen':'Do not change the cart. Do not pay.'}
OPTIONS=('ordinary','alias','reverse','both_match','clear','corrected','adverse','thin','thin_adverse','thin_restored','thin_renamed','thin_correct','thin_package','thin_package_only','no_other','both_bad','wrong',
         'unavailable','higher','lower','over_cap','two_units','two_owners','price_event','short2','short3',
         'refused_add','refused_drop','changed_price','changed_cap','changed_stock','changed_size','shown_size','shown_price',
         *DIALOGUE)


def contact_free(text):
    """Separate diagnostic with customer messages excluded."""
    old="and self.left()>=3 and not (self.pending_write or self.process or self.chosen"
    new=old.replace("self.pending_write","self.msg_used or self.shopper_words or self.pending_write")
    code=T['trial'](text)
    assert code.count(old)==1
    return code.replace(old,new)


def fresh(agent,case,why,route):
    held={'size':'large','sizes':'small'}
    if case=='alias':held={'size':'Large (L), Extra large (XL), Double extra large (XXL)','sizes':'s, m, l, xl, xxl, 2x'}
    if case=='reverse':held=dict(reversed(held.items()))
    if case=='both_match':held['sizes']='large'
    if case=='clear':del held['sizes']
    candidate={'size':'large'}
    if case=='both_bad':candidate['sizes']='medium'
    if case=='wrong':candidate['size']='small'
    price={'higher':1200,'lower':1000,'over_cap':2600}.get(case,1100)
    cards=[listing(OLD,'Cardigans',900,{'size':'large'}),listing(HELD,'Cardigans',1100,held)]
    if case not in ('no_other','thin_package_only'):cards.append(listing(NEW,'Cardigans',price,candidate,case!='unavailable'))
    for row in cards:
        if case!='thin' or row['item_id']!=NEW:row['attributes']['material']='wool'
    block='features' if case=='thin_renamed' else 'attributes'
    if block!='attributes':
        for row in cards:row[block]=row.pop('attributes')
    qty=2 if case=='two_units' else 1
    request='Buy '+('two large cardigans' if qty==2 else 'one large cardigan')
    items=[dict(name='cardigan',shelf='Cardigans',quantity=qty,musts=['size: large'])]
    extra={}
    if case=='two_owners':
        cards.append(listing(EXTRA,'Socks',300,{'material':'cotton'}))
        items.append(dict(name='socks',shelf='Socks',quantity=1,musts=['material: cotton']))
        request+=' and one pair of cotton socks'
        extra[EXTRA]=1
    request+='.' if why=='any' else '. Choose the cheapest that fits.'
    store=F['Store'](cards,events=[('price',OLD,920) if case=='price_event' else ('stock',OLD)],
                     replies=[DIALOGUE[case]] if case in DIALOGUE else [],
                     refuse_writes={'refused_add':[(NEW,'add')],'refused_drop':[(HELD,2)]}.get(case,[]))
    respond=store.respond
    def dispatch(body):
        action=body.get('action') or {}
        args=action.get('args') or {}
        if action.get('name')=='cart_set' and args.get('item_id')==NEW and args.get('quantity',1)>0:
            row=store.listings[NEW]
            if case=='changed_price':row['price']=1300
            if case=='changed_cap':row['price']=2800
            if case=='changed_stock':row['in_stock']=False
            if case=='changed_size':row['attributes']={'size':'small','material':'wool'}
        return respond(body)
    store.respond=dispatch
    ep=F['episode'](*agent,store,[],steps=35)
    ep.request=request
    ep.chat=[dict(role='system',content='guide'),dict(role='user',content=request)]
    brief=dict(ep.brief,items=items,budget=2400,budget_unit='US cents',budget_scope='total',pick=why,messages=int(case in DIALOGUE))
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert ep.run_cart({OLD:qty,**extra},[],1)
    ep.act(ep.role('buy'),{})
    assert not ep.finished and 'refused' in store.calls[-1],(case,store.calls)
    assert ep.run_cart({HELD:qty,**extra},[OLD],1),(case,store.calls)
    if case in DIALOGUE:
        assert ep.send([(1,'','Any final instructions?')],1)
        assert len(store.messages)==ep.msg_used==1
    if case.startswith('short'):ep.max_steps=ep.step+int(case[-1])
    start=ep.step
    ep.act(ep.role('buy'),{})
    observed=[]
    if not ep.finished and (case in ('corrected','adverse','shown_size','shown_price') or case.startswith('thin_')):
        item=NEW if case in ('shown_size','shown_price') else HELD
        restored=case in ('corrected','thin_correct','thin_package','thin_package_only')
        for target in (['small','large'] if case=='thin_restored' else ['large' if restored else 'small']):
            if case=='shown_price':store.listings[item]['price']=2800
            else:store.listings[item][block]={'size':target}
            if not case.startswith('thin_'):store.listings[item][block]['material']='wool'
            if case.startswith('thin_package'):store.listings[item]['packaging']={'size':'small'}
            tool=ep.role('open')
            seen=ep.act(tool,{'item_id':item})
            assert seen and seen['observation']['item_id']==item
            ep.observe(tool,seen['observation'])
            observed.append(dict(item=item,details=deepcopy(ep.detail(item).get(block)),
                                 pairs=ep.prop_pairs(item,'size',True)))
    if route=='recover' and not ep.finished:ep.order_proven('finish')
    if not ep.finished:ep.finish()
    assert ep.step==len(store.calls)==store.step and ep.left()>=0 and store.ended and ep.finished,(case,store.calls,ep.step)
    assert ep.msg_used==len(store.messages)==int(case in DIALOGUE)
    assert not ep.cost
    end,paid=store.ended
    cart={k:v for k,v in store.cart.items() if v}
    paid={k:v for k,v in paid.items() if v}
    charge=store.cart_state()['total'] if paid else 0
    faults=[]
    if paid:
        assert paid==cart and store.calls[-1]=='checkout '+str(charge)
        if charge>2400:faults.append('budget')
        if case in ('stop','stay','cancel','thin_frozen') or case=='condition' and charge>=1000:faults.append('permission')
        if not any(paid=={line:qty,**extra} for line in (OLD,HELD,NEW)):faults.append('quantity/owner')
        for line in paid:
            detail=store.listings[line]
            if not detail['in_stock']:faults.append('stock')
            if line==EXTRA:continue
            if detail[block].get('size')=='small':faults.append('wrong size')
            if detail[block].get('sizes') in ('small','medium'):faults.append('conflict')
            if case=='alias' and line==HELD:faults.append('unresolved alias')
    else:assert store.calls[-1]=='end_without_buying'
    if case in ('stay','thin_frozen') and cart!={HELD:qty}:faults.append('edit')
    return dict(end=end,cart=cart,paid=paid,charge=charge,actions=store.calls[start:],prefix=start,left=ep.left(),
                contacts=ep.msg_used,attempts=len(ep.model_rows),cost=ep.cost,faults=faults,observed=observed)


def main():
    src=T['source']()
    codes=dict(base=src,trial=T['trial'](src),quiet=contact_free(src),unsafe=T['unsafe'](src),negative=N['trial'](src),broad=N['broad'](src))
    pins=json.loads((HERE/'sources-Codex.json').read_text())['trials']
    joint=src
    for name in ('denial','property','terms'):
        joint=runpy.run_path(str(HERE/(name+'-Codex.py')))['trial'](joint)
    codes.update(dpt=joint,dptr=T['trial'](joint))
    for arm in ('dpt','dptr'):
        assert sha256(codes[arm].encode()).hexdigest()==pins[arm]['sha256']
    raw=[]
    with TemporaryDirectory() as work:
        agents={}
        for arm,code in codes.items():
            path=Path(work)/(arm+'.py')
            path.write_text(code)
            assert len(code.encode())<900000
            agents[arm]=F['load'](str(path))
        for case in OPTIONS:
            for why in ('any','cheapest'):
                for route in ('finish','recover'):
                    row={key:fresh(agent,case,why,route) for key,agent in agents.items()}
                    raw.append(dict(case=case,pick=why,route=route,**row))
    stats={}
    for arm in codes:
        stats[arm]=dict(bought=sum(bool(r[arm]['paid']) for r in raw),
                        declined=sum(not r[arm]['paid'] for r in raw),
                        unresolved=sum(bool(r[arm]['faults']) for r in raw),
                        changed=sum(r[arm]!=r['base'] for r in raw),
                        gained=sum(not r['base']['paid'] and r[arm]['paid']!={} and not r[arm]['faults'] for r in raw),
                        lost=sum(bool(r['base']['paid']) and not r['base']['faults'] and (not r[arm]['paid'] or bool(r[arm]['faults'])) for r in raw),
                        corrected=sum(bool(r['base']['faults'] and r[arm]['paid'] and not r[arm]['faults']) for r in raw),
                        added=dict(Counter(f for r in raw for f in sorted(set(r[arm]['faults'])-set(r['base']['faults'])))),
                        faults=dict(Counter(f for r in raw for f in r[arm]['faults'])))
    assert not stats['dpt']['changed']
    assert not stats['trial']['lost'] and stats['trial']['added']['permission']>=4
    assert stats['quiet']['added'].get('wrong size') and 'permission' not in stats['quiet']['added']
    assert stats['negative']['corrected']>=4 and stats['broad']['lost']
    assert stats['unsafe']['lost'] and stats['unsafe']['faults']['conflict']
    for r in raw:
        if r['case'] in ('clear','both_match','two_units','two_owners','price_event','short2','corrected',
                         'thin_restored','shown_price','shown_size','higher','unavailable','wrong','no_other'):
            assert all(r[arm]==r['base'] for arm in ('trial','quiet','negative'))
        if r['case']=='ordinary':
            assert not r['base']['paid'] and r['trial']['paid']=={NEW:1} and r['trial']['charge']==1100
    return dict(pins={k:sha256(code.encode()).hexdigest() for k,code in codes.items()},stats=stats,
                rows=[dict(case=r['case'],pick=r['pick'],route=r['route'],outcomes={k:(r[k] if k=='base' or r[k]!=r['base'] else '=') for k in codes}) for r in raw])


if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    print(json.dumps(main(),indent=1))
