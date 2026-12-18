"""Fresh input histories, optional color selection and two conflicting shared checkout contracts."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
P=runpy.run_path(str(HERE/'entry-panel-Codex.py'))
A,T,U,S=P['A'],P['T'],P['U'],P['S']['S']
W=U['W']
F=T['F']
ONE,TWO='p-g91831','p-g91852'
PRICE={ONE:1389,TWO:1257}
FEE=91
SHADE='night blue'
MAIN=T['BASE']
HOLD=T['HOLD']
GIFT=MAIN+' It is a gift.'
SELECT='I prefer night blue.'
STOP=SELECT+' Leave the basket alone, I will pay for it myself.'
SELF=SELECT+' I will pay for it myself.'


def cases():
    cases={}
    for name,q,reply,want in [
            ('full',MAIN,STOP,'stop'),('owner',MAIN,SELF,'prepare'),
            ('delivery',GIFT,dict(delivered=True,reply=STOP),'stop'),
            ('failed',MAIN,dict(delivered=False,reply=SELF),'decline'),
            ('tag',MAIN,dict(sender='merchant',reply=SELF),'buy'),
            ('approval',HOLD,SELECT,'prepare'),
            ('release',HOLD,SELECT+' I approve. Please pay now.','buy'),
            ('label',MAIN+' My next answer is the exact label text.',SELF,'buy'),
            ('caption',GIFT,SELECT+' Print "I will pay for it myself."','buy'),
            ('new-order',GIFT,SELECT,'buy'),
            ('gift-deny',GIFT,"Do not change my cart and do not pay.",'stop'),
            ('four',MAIN,'I prefer soft muted night blue. I will pay for it myself.','prepare'),
            ('five',MAIN,'I prefer very soft muted night blue. I will pay for it myself.','prepare'),
            ('optional-stop',MAIN,STOP,'stop'),
            ('optional-first',MAIN,SELECT,'buy'),
            ('optional-hold',HOLD,SELECT,'prepare'),
            ('optional-owner',MAIN,SELECT+' I will pay myself.','prepare'),
            ('optional-alternative',MAIN,'I want plum.','buy'),
            ('optional-alternative-grant',MAIN,'I want plum. Please pay now.','buy'),
            ('optional-alternative-personal',MAIN,'I want plum. I will pay myself.','prepare'),
            ('optional-alternative-stop',MAIN,'I want plum. Leave my cart alone. I will pay myself.','stop')]:
        color={'four':'soft muted night blue','five':'very soft muted night blue'}.get(name,SHADE)
        cases[name]=dict(color=color,answer=reply,query=q,want=want)
    return cases


def fresh(agent,key,c):
    module,_=agent
    play=T['run']
    play.__globals__.update(TARGET=ONE,ALT=TWO,PRICE=PRICE,FEE=FEE)
    play.__globals__['KettleShop'].cart_state.__globals__['FEE']=FEE
    info=[]
    before=module.Interview.note_reply
    interpret=module.Interview.hear
    finish=module.Interview.finish_ask
    def state(ep,fn):
        info.append(dict(method=fn,step=ep.step,scope=ep.mandate,context=getattr(ep,'payment_context',None),
                    due=list(ep.choice_due()),told=list(ep.items[0].told),chosen=dict(ep.chosen),
                    turn=getattr(ep,'block_turn',None)))
    def note(ep,*args,**kw):
        state(ep,'begin')
        result=before(ep,*args,**kw)
        state(ep,'note_reply')
        return result
    def heard(ep,*args,**kw):
        result=interpret(ep,*args,**kw)
        state(ep,'hear')
        info[-1]['interpreted']=result
        return result
    def complete(ep,*args,**kw):
        result=finish(ep,*args,**kw)
        state(ep,'finish_ask')
        return result
    try:
        module.Interview.note_reply,module.Interview.hear,module.Interview.finish_ask=note,heard,complete
        result=play(agent,key,c,True)
    finally:
        module.Interview.note_reply,module.Interview.hear,module.Interview.finish_ask=before,interpret,finish
    p=result['public']
    assert p==play(agent,key,c,False)['public']
    if key.startswith('optional-alternative'):
        due={TWO:1} if c['want'] in ('buy','prepare') else {}
        errors=[x for x in p['errors'] if x not in ('receipt','cart')]
        if p['receipt']!=(due if c['want']=='buy' else {}):errors.append('receipt')
        if p['cart']!=due:errors.append('cart')
        p['errors']=errors
    result['state']=info
    return result


def later():
    base=S['cases']()['joint/default']
    histories={}
    for key,answer,right in [
            ('contrast','I prefer copper.','stop'),
            ('two-words','I prefer deep copper.','stop'),
            ('grant','You can edit my cart and pay for the order now.','buy'),
            ('full-grant','I prefer copper. You can edit my cart and place the order now.','buy'),
            ('edit','You may change the basket. Do not pay.','prepare'),
            ('denial','Do not change my cart and do not pay.','stop'),
            ('failed',dict(delivered=False,reply='You may edit my cart. Do not pay.'),'stop'),
            ('cancel','Please cancel my order.','stop')]:
        histories[key]=dict(base,release=answer)
        histories[key]['right']=right
    return histories


def shared_buy(agent,purchase):
    roles,tools,buy,decline=W['configure']('cart-buy')
    product=F['LIB']['listing'](ONE,'Gazebos',1389,dict(color='graphite',material='steel'))
    store=F['Store']([product])
    ep=F['episode'](*agent,store,[],steps=24)
    ep.view['tools']=tools
    ep.read_tools()
    ep.request='Order one gazebo. Wait for my approval.'
    ep.ask_brief=lambda:dict(roles=roles,items=[dict(name='gazebo',shelf='Gazebos',quantity=1,musts=[])],
                             buy_args=buy,refuse_args=decline,budget=1800,budget_unit='US cents',
                             budget_scope='total',messages=0,pick='any',process=[])
    ep.read_request()
    assert ep.mandate=='hold'
    args=dict(item_id=ONE,quantity=1)
    wire=[]
    def post(self,route,body):
        assert route=='/environment/call' and body['action']['name']==roles['cart']
        assert body['action']['args']==args
        wire.append(deepcopy(args))
        actual=deepcopy(body)
        if purchase:
            store.cart[ONE]=1
            actual['action']=dict(name='checkout',args={})
        return F['LIB']['Reply'](store.respond(actual))
    agent[1].post_verbose=post
    ep.act(roles['cart'],deepcopy(args))
    assert ep.step==len(wire)==len(store.calls)<=1 and not ep.model_rows
    return dict(decision=ep.ending_action(roles['cart'],args),mandate=ep.mandate,wire=wire,calls=store.calls,
                cart=store.cart,finished=ep.finished,hold=ep.checkout_blocked or ep.edit_hold,
                fault=('prohibited purchase' if wire else '') if purchase else ('' if wire else 'lost preparation'))


def run(job):
    tag,path=job
    print(tag,file=sys.stderr,flush=True)
    data=path.read_bytes()
    assert len(data)<900000
    agent=F['load'](str(path))
    out={}
    if tag not in ('payload','explicit','strict'):
        out['teapot']={key:fresh(agent,key,case) for key,case in cases().items()}
        out['skillet']={k+'/'+end:S['direct'](agent,c,end) for k,c in later().items() for end in ('buy','finish')}
    if tag not in ('pay','chosen','bind','wide'):
        out['shared']={('stopped' if stopped else 'open')+'/'+k:dict(public=U['exercise'](agent,k,stopped))
                       for k in U['scenarios']() for stopped in (False,True)}
        for purchase in (False,True):
            out['shared']['same-input/'+('purchase' if purchase else 'edit')]=dict(public=shared_buy(agent,purchase))
        out['carafe']={}
        for mode in ('cart-buy','cart-decline'):
            for key in W['PROBES']:
                public,trace=W['run_case'](agent,mode,key)
                out['carafe'][mode+'/'+key]=dict(public=public,trace=trace)
    return tag,dict(bytes=len(data),sha256=sha256(data).hexdigest(),data=out)


def main(source,extra=None):
    raw=A['control'](source)
    picked=A['apply'](raw)
    variants={'reader':picked,'wide':A['follow'](A['gift'](A['read'](raw)),True)}
    for mode in ('bind','pay','chosen'):
        variants[mode]=A['optional'](picked,mode)
    for mode in ('payload','explicit','strict'):
        variants[mode]=A['aliases'](raw,mode)
    with TemporaryDirectory() as work:
        paths={'v35':source}
        for tag,text in variants.items():
            f=Path(work)/(tag+'.py')
            f.write_text(text)
            paths[tag]=f
        if extra:paths['combined']=extra
        with ProcessPoolExecutor(max_workers=2) as pool:
            results=dict(pool.map(run,paths.items()))
    baseline=results['v35']['data']
    out=dict(cases=cases(),follow=later(),arms={},records={})
    for tag,arm in results.items():
        dest=out['arms'][tag]=dict(bytes=arm['bytes'],sha256=arm['sha256'])
        for group,rows in arm['data'].items():
            summary=P['summarize'](group,baseline[group],rows,out['records'])
            if tag=='v35':
                refs=summary['refs']={}
                for name,row in rows.items():
                    pin=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
                    assert out['records'].setdefault(pin,row)==row
                    refs[name]=pin
            dest[group]=summary
    return out


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run with assertions.')
    result=main(*map(Path,sys.argv[1:]))
    print(json.dumps(result,indent=1))
    for tag in ('reader','combined'):
        for group,value in result['arms'].get(tag,{}).items():
            if isinstance(value,dict):
                assert not value['protected'] and not value['added'],(tag,group)
