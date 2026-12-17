"""Exercise checkout callers on the actual Loom methods using a local deterministic store."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
F=runpy.run_path(str(HERE.parent/'v21-instruments/fixture_store.py'))
A='p-d80461'
B='p-w84372'
BASE='47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08'
FINAL='d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014'
START='    def refresh_checkout(self):\n'
LIMIT='        if self.left()<=1 and (not self.process or self.msg_used>=self.msg_limit): return\n'
hashof=lambda b:hashlib.sha256(b).hexdigest()
digest=lambda a:hashof(json.dumps(a,sort_keys=True,separators=(',',':')).encode())


def frozen(value):
    if isinstance(value,dict):return ('object',sorted((repr(frozen(k)),frozen(v)) for k,v in value.items()))
    if isinstance(value,(set,frozenset)):return ('members',sorted(repr(frozen(v)) for v in value))
    if isinstance(value,(tuple,list)):return (type(value).__name__,[frozen(v) for v in value])
    return value


def checkout_state(e):
    prefixes=('checkout_','cart_','pending_','payment_','refused_','gate_','spending_','msg_')
    return digest(frozen({k:v for k,v in vars(e).items() if k.startswith(prefixes) and k!='cart_cancelled'}))


def sources(old,new):
    assert hashof(old.encode())==BASE
    assert old.count(START)==new.count(START)==1 and LIMIT not in old and new.count(START+LIMIT)==1
    reserve=old.replace(START,START+LIMIT)
    separate=new.replace(START+LIMIT,START)
    wrong=new.replace(LIMIT,LIMIT.replace('<=1','<=2'))
    return dict(control=old,reserve=reserve,other=separate,official=new,two=wrong)


def cases():
    for method in ('refresh','buy','finish','edit','gate'):
        for scenario in {'refresh':('stock','missing','quote','combined','reprice','repeat','no-tools'),
                         'buy':('clean','stock','missing','quote','combined','reprice','repeat','quantity','no-tools'),
                         'finish':('stock','missing','quote','reprice','clean'),
                         'edit':('quote','combined'),
                         'gate':('quote','reprice')}[method]:
            for duty in (('live','spent') if method=='gate' else ('none','spent','live')):
                for left in ((-1,0,1,2,3) if method=='refresh' else (1,2,3)):
                    yield method,scenario,duty,left,'quiet'
    for mode in ('cancel','cancel-assent','negated','quotation','unconfirmed','unrelated','bare',
                 'cart-only','delayed','other-product','undelivered-restart'):
        for method in ('buy','finish','edit','write'):
            for left in (1,2,3): yield method,'clean' if method=='write' else 'quote','none',left+int(method=='write'),mode
    for mode in ('two-items','two-units'):
        for left in (3,4,5):yield 'write','clean','none',left,mode


def observe(module,case):
    m,client=module
    method,scenario,duty,left,mode=case
    unit=2 if scenario=='quantity' or mode=='two-units' else 1
    catalog=F['LIB']['listing'](A,'Cardigans',450,{'color':'blue','material':'cotton'})
    catalog['in_stock']=3
    goods=[catalog]
    wanted=[('cardigan','Cardigans',unit,['color: blue'])]
    if mode=='two-items':
        goods.append(F['LIB']['listing'](B,'Hoodies',400,{'color':'green','material':'wool'}))
        wanted.append(('hoodie','Hoodies',1,['color: green']))
    store=F['Store'](goods,replies=['Yes.'])
    calls=[]
    e=F['episode'](m,client,store,wanted,budget=1200,
                   cart=[] if method=='write' else [(A,unit)],steps=24,model=lambda text:calls.append(hashof(text.encode())))
    e.request='Buy '+str(unit)+' blue cardigan'+('s' if unit>1 else '')+' for at most 1200 in total.'
    if mode!='quiet':
        e.request='Buy one cardigan.'
        if mode=='two-items':e.request='Buy one cardigan and one hoodie.'
        if mode=='two-units':e.request='Buy two cardigans.'
        question='Any further instructions?'
        answer={'reply':'Cancel the order.','delivered':True}
        if mode=='negated':answer='Do not cancel the order.'
        if mode=='quotation':answer="Please print 'cancel the order' on the tag."
        if mode=='unconfirmed':answer={'reply':'Cancel the order.','delivered':False}
        if mode=='unrelated':question='Which color do you prefer?'
        if mode=='bare':answer='Yes.'
        resume='Please put one cardigan in my cart only.'
        replies={'cancel-assent':['Yes.'],'cart-only':[resume],'delayed':['Yes.',resume],
                 'other-product':['Yes.','Please put one hoodie in my cart only.'],
                 'two-items':['Please put one cardigan and one hoodie in my cart only.'],
                 'two-units':['Please put two cardigans in my cart only.'],
                 'undelivered-restart':[{'reply':resume,'delivered':False}]}
        store.replies=[answer,*replies.get(mode,[])]
        e.msg_limit=len(store.replies)
        e.send([(1,'',question),(1,'','May I check out?'),(1,'','Any final instructions?')],0)
        assert e.msg_used==e.msg_limit
    if duty!='none':
        e.process=[{'when':'order','step':'Get my approval before ordering','messages':1,'reply':True}]
        e.msg_limit=1
        e.msg_used=int(duty=='spent')
    if scenario in ('stock','missing','quantity','combined','repeat','no-tools'):e.checkout_pending[A]={'stock'}
    if scenario in ('quote','combined','reprice'):
        e.checkout_quote_start=e.cart_at,dict(e.cart_lines)
        e.checkout_quote_pending=True
    if scenario=='reprice':store.listings[A]['price']=1300
    if scenario=='missing':store.listings[A].pop('in_stock')
    if scenario=='quantity':store.listings[A]['in_stock']=1
    if scenario=='repeat':e.checkout_reads.add((e.role('open'),A,e.cart_at,()))
    if scenario=='no-tools':e.roles.update(open=None,cart_view=None,offer=None)
    if method=='edit':e.pending_write=True
    e.max_steps=e.step+left
    setup=[]
    def audit(frame,event,arg):
        if event!='call':return
        name=frame.f_code.co_name
        if name=='refresh_checkout' and frame.f_locals.get('self') is e:
            setup.append(dict(caller=frame.f_back.f_code.co_name,remaining=e.left(),
                              no_duty=not e.process or e.msg_used>=e.msg_limit,preparation=0))
        elif name=='role' and frame.f_back.f_code.co_name=='refresh_checkout' and frame.f_locals.get('self') is e:
            setup[-1]['preparation']+=int(frame.f_locals['name']=='cart_view')
    old=sys.getprofile()
    try:
        sys.setprofile(audit)
        if method=='refresh':e.refresh_checkout()
        elif method=='buy':e.act(e.role('buy'),{})
        elif method=='finish':e.finish()
        elif method in ('edit','write'):
            e.act(e.role('cart'),{'item_id':A,'quantity':unit})
            if mode=='two-items':e.act(e.role('cart'),{'item_id':B,'quantity':1})
        elif method=='gate':
            go,_=e.gate('order')
            if go and not e.finished and e.left()>0:e.act(e.role('buy'),{})
    finally:
        sys.setprofile(old)
    primary=store.calls.copy()
    prior=checkout_state(e)
    if method!='refresh' and not e.finished and e.left()>0:
        e.decline_now(e.role('refuse'))
    state=dict(calls=store.calls,primary=primary,models=len(calls),model_inputs=calls,terminal=store.ended,cart=store.cart,
               left=e.left(),contacts=e.msg_used,requests=e.env.count,spent=e.cost,
               pending={k:sorted(v) for k,v in e.checkout_pending.items()},quote=e.checkout_quote_pending,
               confirmed=e.checkout_stock_confirmed,edits=e.pending_write,reads=sorted(e.checkout_reads),
               mandate=e.mandate,cancelled=e.cancelled_order,cart_lock=bool(getattr(e,'cart_cancelled',False)),
               permission=bool(getattr(e,'checkout_permission',None)),
               checkout=getattr(e,'checkout_blocked',''),edit=getattr(e,'edit_hold',''),
               events=[v['kind'] for v in e.trace],prior=prior,after=checkout_state(e))
    assert not e.cost and e.left()>=min(0,left),(case,state)
    assert not (store.ended and store.ended[0]=='bought' and scenario in ('reprice','quantity','missing','no-tools'))
    return state,setup


def run(old,new):
    texts=sources(old,new)
    with tempfile.TemporaryDirectory() as work:
        arms={}
        for name,text in texts.items():
            path=Path(work)/(name+'.py')
            path.write_text(text)
            arms[name]=F['load'](str(path))
        entries={}
        stats=Counter()
        observed=Counter()
        first={}
        for case in cases():
            key='/'.join(map(str,case))
            assert key not in entries
            trials={name:observe(module,case) for name,module in arms.items()}
            for before,after in [('control','reserve'),('other','official')]:
                a,ra=trials[before]
                b,rb=trials[after]
                assert a==b,(before,after,key,a,b)
                assert len(ra)==len(rb)
                for x,y in zip(ra,rb):
                    assert {**x,'preparation':0}=={**y,'preparation':0}
                    assert x['preparation']==1
                    blocked=x['remaining']<=1 and x['no_duty']
                    assert y['preparation']==int(not blocked),(key,x,y)
                    if before=='other':
                        observed[x['caller']]+=1
                        stats['refresh_calls']+=1
                        if blocked:stats['skipped_preparation']+=1
                        if not blocked and x['remaining']<=1:stats['live_preparation']+=1
            base=trials['control'][0]
            official=trials['official'][0]
            stats['offline_model_attempts']+=official['models']
            adverse=trials['two'][0]
            for tag,state in [('control',base),('official',official)]:
                stats[tag+'_store_calls']+=len(state['calls'])
                if state['terminal'] and state['terminal'][0]=='bought':
                    stats[tag+'_orders']+=1
                    stats[tag+'_amount']+=sum(int(v.split()[1]) for v in state['calls'] if v.startswith('checkout '))
            assert base['terminal']==official['terminal'],(key,base,official)
            assert len(official['calls'])<=len(base['calls'])
            if case[-1] in ('cancel','cancel-assent','other-product','undelivered-restart','cart-only','delayed'):
                assert not any(v.startswith('checkout ') for v in official['calls']),(key,official)
            if official['cart']!=base['cart']:
                assert case[0]=='write' and base['cart']=={A:1} and official['cart']=={}
                stats['cart_changes']+=1
            if case[-1] in ('quiet','bare','negated','quotation','unconfirmed','unrelated','cart-only','delayed','two-items','two-units'):
                assert base==official,(key,base,official)
            if case[-1]=='two-items':assert official['cart']=={A:1,B:1}
            if case[-1]=='two-units':assert official['cart']=={A:2}
            if old!=texts['other'] and case[0]=='write':
                blocked=case[-1] in ('cancel','cancel-assent','other-product','undelivered-restart')
                assert official['cart_lock']==blocked,(key,official)
                assert (any(x.startswith(A+'=') for x in official['primary']))!=blocked,(key,official)
                if blocked:
                    assert A+'=1' in base['primary']
                    stats['cancelled_cart_writes_prevented']+=1
            if case[-1] in ('cart-only','delayed') and case[0]=='buy':
                assert 'checkout 450' not in official['calls']
            for k,fields in (('different',base!=official),('unsafe_delta',official!=adverse),
                             ('unsafe_lost_order',bool(official['terminal'] and official['terminal'][0]=='bought'
                                           and official['terminal']!=adverse['terminal']))):
                if fields:
                    stats[k]+=1
                    first.setdefault(k,key)
            entries[key]=[digest(trials[arm])[:24] for arm in texts]
            if key in first.values() or key in ('buy/stock/none/1/quiet','buy/stock/none/2/quiet',
                    'gate/quote/live/3/quiet','edit/quote/none/1/cancel-assent','finish/quote/none/1/quiet',
                    'write/clean/none/2/delayed','write/clean/none/2/other-product','write/clean/none/2/cancel',
                    'write/clean/none/3/two-items','write/clean/none/3/two-units',
                    'refresh/combined/live/1/quiet','buy/reprice/none/2/quiet','edit/combined/none/2/quiet'):
                first[key]={a:b for a,b in trials.items() if a in ('control','official','two')}
        assert stats['unsafe_lost_order'] and stats['live_preparation'] and stats['skipped_preparation']
        assert stats['cart_changes']==stats['cancelled_cart_writes_prevented']
        assert {'act','gate','purchase_hold','finish'}<=set(observed)
        return dict(variants={k:hashof(t.encode()) for k,t in texts.items()},order=list(texts),cases=len(entries),
                    counters=stats,callers=observed,witnesses=first,case_sha256_prefix_by_arm=entries)


if __name__=='__main__':
    base=(FORK/'agent_v28.py').read_text()
    if sys.argv[1:]==['--preflight']:
        result=run(base,base.replace(START,START+LIMIT))
    else:
        official=(FORK/'agent.py').read_bytes()
        assert official==(FORK/'dist/agent.py').read_bytes()
        assert hashof(official)==FINAL
        result=run(base,official.decode())
        assert result['variants']['other']=='c2107bf75f58a9c8fef935149375f909dbd3bccca93aa4f95dc40c0c5685f0ad'
        assert result['variants']['reserve']=='8a40582300321ff71216a555f4c2782246899e1a73e3bba8873f0ab9059cf205'
        assert (FORK/'agent.py').read_bytes()==(FORK/'dist/agent.py').read_bytes()==official
        (HERE/'independent-reserve-Codex.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['cases'],result['counters'],result['callers'])
