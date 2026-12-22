"""Adverse controls independent of the narrow property screen, including same-ID revisions and existing carts."""
from pathlib import Path
import runpy,sys,json
from copy import deepcopy
K=Path(__file__).resolve().parent
E=runpy.run_path(str(K.parent/'v119-plan/conditions-Codex.py'))
A,deck,_=E['air']()
def run(pair,case,restricted=False):
    m,client=pair
    op,source,qty=case
    cart='set'if op in ('reduction','replace','empty','confirmed')else'delta'
    contract=dict(next(iter(deck.values())),mode=cart,answers=[],ending='split',reject=False)
    shop=A['Pressroom'](contract)
    A['FIX']['install'](client,shop,model=lambda *_:(_ for _ in ()).throw(AssertionError('unexpected inference')))
    i=next(iter(shop.items))
    text='Buy a humidifier with material: steel.'
    if op in ('reduction','confirmed'):
        text='Reduce the existing humidifier line from three to one even if it is plastic. Only buy steel.'
        shop.cart={i:3}
    view=dict(query=text,tools=shop.tools,max_steps=20)
    s=m.Loom(dict(environment=dict(policy_view=view,binding={})))
    s.env.gap=0
    s.price_key,s.stock_key='price','in_stock'
    s.roles=shop.roles
    s.items=[m.Item('humidifier','Pumps',1,['material: steel'])]
    actual='steel' if source in ('correct','shipping','new-good') else 'plastic'
    def record(value):
        return dict(shop.items[i],attributes=dict(material=value,color='black'))
    shop.items[i]=record(actual)
    if source=='shipping':
        shop.items[i]['shipping']=dict(material='plastic',cost=1,origin='upstairs')
    if source.startswith('new-'):
        s.absorb(m._restore(record('steel' if actual=='plastic'else'plastic')))
        shop.items[i]['facets']=shop.items[i].pop('attributes')
    rec=deepcopy(shop.items[i])
    if source=='sparse':rec.pop('attributes')
    s.absorb(m._restore(rec))
    if op in ('confirmed','empty'):
        reply=s.act(s.role('cart_view'),{})
        s.cart_seen_at=s.step
        s.cart_view=reply['observation']
        s.cart_lines=dict(shop.cart)
    before=dict(shop.cart)
    args=dict(item_id=i,quantity=qty)
    if cart=='delta':args.update(operation='add')
    proof=s.review_requirement(i,1,'material: steel',{i:1},False)
    local=dict(s.held_cart())
    evidence=s.observed_attrs.get(i)
    # A delta add is positive. For a replacement, prove that the *observed* old line is absent.
    growth=real_add=cart=='delta' and args.get('operation')=='add'
    if not real_add and s.current_view() and s.cart_view.get('lines')==[]:growth=True
    linked=evidence and evidence==m._g(s.record(i)) and 'material'in evidence
    if restricted and growth and linked and proof['state']=='confirmed':
        s.edit_hold='Conflicting current product detail'
    else:
        s.act(s.role('cart'),args)
    did=any(x['role']=='cart'for x in shop.actions)
    will_reduce=bool(before and qty<before[i])
    wanted=will_reduce or actual=='steel'
    return dict(correct=did==wanted,dispatched=did,expected=wanted,request=text,args=args,observed=rec,stored=s.record(i),
                proof=proof,local=local,merchant_before=before,after=shop.cart,hold=s.edit_hold,actions=shop.actions)
def cache(pair):
    m,client=pair
    contract=dict(next(iter(deck.values())),mode='delta',answers=[],ending='split',reject=False)
    c=A['Pressroom'](contract)
    A['FIX']['install'](client,c,model=lambda *_:(_ for _ in ()).throw(AssertionError('unexpected inference')))
    i=next(iter(c.items))
    s=m.Loom(dict(environment=dict(policy_view=dict(query='Buy a humidifier.',tools=c.tools,max_steps=25),binding={})))
    s.env.gap=0
    s.roles=c.roles
    s.items=[m.Item('humidifier','Pumps',1,[])]
    s.ask=lambda *a,**kw:None
    s.no_credit=True
    c.items[i]['attributes']['material']='steel'
    fn=dict(name=c.roles['open'],arguments=dict(item_id=i))
    call=dict(id='once',function=fn)
    def show():
        s.loop_calls+=1
        return s.call_reply([call],0,call,{})
    first=show()
    key0=s.check_key([i])
    rev=s.rows_rev
    assert len(c.actions)==1 and 'steel'in first and s.read_cache
    # Another tool supplied an updated full record. Clear only the three-call duplicate queue.
    s.recent.clear()
    c.items[i]['attributes']['material']='plastic'
    s.absorb(deepcopy(c.items[i]))
    key1=s.check_key([i])
    hit=show()
    new=s.review_requirement(i,1,'material: steel',{i:1},False)
    assert 'steel'in hit and 'plastic' not in hit and s.detail(i)['attributes']['material']=='plastic'
    s.read_cache.clear()
    again=show()
    return dict(first=first,displayed=hit,current=s.detail(i),review=new,after_clear=again,actions=c.actions,
                old_revision=rev,now=s.rows_rev,check_key=[key0,key1],version=s.version)
def carry(pair):
    m=pair[0]
    def fresh():
        s=m.Loom(dict(environment=dict(policy_view=dict(query='Buy a pump.',max_steps=25),binding={})))
        s.items=[m.Item('pump','Pumps',1,[])]
        for idx,color in enumerate(['red, blue','red']):
            s.absorb(dict(item_id=f'pump-{idx}',title='A pump',category='Pumps',attributes={'color':color,'grade':'A'}))
        table=s.key_table()
        return [table,sorted((str(k),v)for k,v in s.key_spread.items())]
    m._FIRST_SPELLING.clear()
    a=fresh()
    m._join_twins('red','blue')
    b=fresh()
    m._FIRST_SPELLING.clear()
    assert a==fresh()
    return dict(isolated=a,after_join=b)
def main(q,out):
    inputs=[(op,src,1)for op in ('reduction','confirmed','empty','replace','increase')for src in
            ('correct','wrong','shipping','new-good','new-bad','sparse')]
    data={}
    for arm in ('base','joined','local_explicit_pause','local_explicit_pause_guard','restricted'):
        pair=A['FIX']['load'](str(q/'arms'/((arm if arm!='restricted'else'local_explicit_pause')+'.py')))
        cases={'/'.join(c[:2]):run(pair,c,arm=='restricted')for c in inputs}
        data[arm]=dict(cache=cache(pair),carry=carry(pair),cases=cases)
        print(arm,'failures',[k for k,r in cases.items()if not r['correct']])
    E['save'](out,'sellers',data,dict(correct={k:sum(r['correct']for r in t['cases'].values())for k,t in data.items()}))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
