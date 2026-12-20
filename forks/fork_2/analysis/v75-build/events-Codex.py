"""Intervene after the first actual local payment veto, before the loop can choose an exit."""
from itertools import product
from pathlib import Path
import runpy,sys,json,copy
B=runpy.run_path('forks/fork_2/analysis/v37-build/stores-Codex.py')
F=B['F']
items=[('p-a08b15','flask','Glassware',311),('p-04be87','rack','Storage',161),('p-b018e1','plug','Fittings',103)]
reason='the current checkout has no required shopper consent'
cases=('plain','contact','price','two','amend','read','refused','missing','combined','pending')
def test(pair,n,pre,shared,mode):
    goods=items[:n]
    cards=[F['LIB']['listing'](i,h,p,dict(color='blue',material='oak'))for i,s,h,p in goods]
    request='Order '+' and '.join('one '+s for i,s,h,p in goods)+'. Before you pay, show me the final total and wait for my consent.'
    amendment=mode in ('amend','combined')
    replies=['No. Please wait.']if amendment else ['I approve.']if mode=='contact' else []
    e,shop=B['start'](pair,[(s,h)for i,s,h,p in goods],cards,request,replies,fee=27,budget=1800)
    lines={i:1 for i,s,h,p in goods}
    if pre:
        shop.cart.update(lines)
        view=e.role('cart_view')
        # Seed the known opening basket, then require a fresh, matching read.
        e.cart_lines=dict(lines)
        e.cart_at=e.step
        assert e.act(view,{})['observation']==shop.cart_state()
    else:assert e.run_cart(dict(lines),[],1)
    assert e.held_cart()==shop.cart==lines,(n,pre,shared,mode,e.held_cart(),shop.cart)
    start=len(shop.calls)
    role=e.role('refuse')
    buy=e.role('buy')
    if shared:
        e.roles['refuse']=buy
        e.brief['buy_args']={'place':True}
        e.brief['refuse_args']={'place':False}
        e.schemas[buy]={'type':'object','properties':{'place':{'type':'boolean'}},'required':['place']}
    assert e.is_buy(buy,e.brief['buy_args']) and e.is_refuse(e.role('refuse'),e.brief['refuse_args'])
    decline=e.role('refuse')
    old=shop.respond
    rejected=[]
    def respond(body):
        action=body.get('action')or{}
        name=action.get('name')
        if shared and name==buy and action['args'].get('place')is False:
            body=copy.deepcopy(body)
            body['action']['name']=name=role
        if name==role and mode in ('refused','combined') and not rejected:
            shop.step+=1
            shop.calls.append('refusal rejected')
            rejected.append(shop.step)
            return dict(observation={'success':False,'error':'Not accepted. Try again.'},step=shop.step,finished=False)
        if name==e.role('cart_view') and mode in ('read','combined') and 'read failed' not in shop.calls:
            shop.step+=1
            shop.calls.append('read failed')
            return dict(observation={'error':'temporarily unavailable'},step=shop.step,finished=False)
        return old(body)
    shop.respond=respond
    e.asked=True
    e.ready_to_ask=lambda:False
    e.think=lambda *a,**kw:{'tool_calls':[dict(id='proposal',function=dict(name=buy,arguments=e.brief['buy_args']))]}
    def dispatch(content,calls):
        assert e.act(buy,dict(e.brief['buy_args']))is None and e.checkout_blocked==reason
        e.held_call=reason
        if mode in ('price','two','combined'):
            shop.listings[goods[0][0]]['price']+=13
            e.order_events['price',1]=e.step
        if mode in ('two','combined'):e.order_events['stock',1]=e.step
        if mode in ('read','combined'):
            obs=e.act(e.role('cart_view'),{})['observation']
            assert 'error'in obs
            e.checkout_quote_pending=True
        if amendment:assert e.send([(1,'','Any further instructions?')],1)
        if mode=='missing':e.roles.pop('refuse')
        if mode=='pending':e.pending_write=True
    e.answer_turn=dispatch
    e.turns(1,1.)
    early=bool(shop.ended or rejected)
    assert not shop.ended or shop.ended[0]=='declined'
    if mode=='missing':e.roles['refuse']=decline
    if mode in ('read','combined','pending'):
        view=e.role('cart_view')
        obs=e.act(view,{})['observation']
        assert obs==shop.cart_state()and e.held_cart()==lines
    if mode=='contact':
        due=shop.cart_state()['total']
        assert e.send([(1,'',f'The order total is {due} US cents. May I place the order?')],1)
        if not e.finished:e.act(buy,dict(e.brief['buy_args']))
    if not e.finished:e.finish()
    if not e.finished:e.bare_finish()
    assert e.finished and shop.ended and e.step==shop.step and e.left()>=0,(mode,shop.calls)
    calls=shop.calls[start:]
    assert shop.cart==lines and not any('='in x for x in calls)
    assert bool(shop.ended[1])==(mode=='contact'),(n,pre,shared,mode,shop.calls,e.trace[-3:])
    assert len(rejected)==int(mode in ('refused','combined'))
    assert sum(c.startswith('checkout ')for c in calls)==int(mode=='contact')
    assert e.msg_used==len(shop.messages)==len(replies)
    assert not any(t['kind']in ('crash','soft_crash')for t in e.trace)
    return dict(early=early,paid=bool(shop.ended[1]),calls=calls,events=len(e.order_events),rejected=len(rejected),messages=e.msg_used)
def run(path):
    pair=F['load'](str(path))
    return {'/'.join(map(str,j)):test(pair,*j)for j in product((1,3),(0,1),(0,1),cases)}
if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),sort_keys=True))
