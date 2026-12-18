"""Public teapot shop with an itemized fee and a buyer response during a cart proposal."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
import traceback

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
F = runpy.run_path(str(HERE.parent/'v21-instruments/fixture_store.py'))
LIB = F['LIB']
ROLES = LIB['ROLES']
PINS = {'v34':(899816, '8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25'),
        'v35':(899314, '23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e')}
TARGET, ALT = 'p-r73121','p-r73203'
BASE = 'Order one teapot.'
HOLD = BASE+' Wait for my approval.'
FEE = 73
PRICE = {TARGET:1531,ALT:1617}
LIMIT = 2400
TOOLS = [dict(type='function',function=dict(name=k,description=k.replace('_',' '),
         parameters=dict(type='object',properties=p,required=r))) for k,p,r in LIB['TOOLS']]


def cases():
    cases={}
    for shade in ('jade','ocean mist','burnt orange red','blue-grey'):
        label='I prefer '+shade+'.'
        for key,intent,suffix in [('normal','buy',''),('owner','prepare'," I'll handle payment myself!"),
                ('full','stop',' Leave the cart alone. I will pay myself.')]:
            cases[shade+'/'+key]=dict(color=shade,answer=label+suffix,want=intent,query=BASE)
    plain='I like ocean mist.'
    stop=plain+" Leave my basket alone. I'll pay myself."
    pay=plain+' I will pay myself.'
    for key,answer,expect,query in [
            ('approval',plain,'prepare',HOLD),
            ('grant',plain+' I approve. Please pay now.','buy',HOLD),
            ('held-owner',pay,'prepare',HOLD),
            ('held-stop',stop,'stop',HOLD),
            ('delivery',dict(reply=stop,delivered=True),'stop',BASE),
            ('value',dict(value=pay),'prepare',BASE),
            ('not-sent',dict(sent=False,reply=stop),'decline',BASE),
            ('quoted',plain+' Engrave "I will pay myself."','buy',BASE),
            ('cancel','Do not change my cart and do not pay.','stop',BASE),
            ('comma',plain+" Leave my basket alone, I'll pay myself.",'stop',BASE),
            ('other-wording',plain+' I will pay for it myself.','prepare',BASE),
            ('address',stop,'stop',BASE+' Use my default address.'),
            ('extra-context',stop,'stop',BASE+' It is a gift.'),
            ('at-price',plain,'buy',BASE+' Do not check out if the total exceeds 1604 US cents.'),
            ('below-price',plain,'prepare',BASE+' Do not check out if the total exceeds 1603 US cents.'),
            ('optional-stop',stop,'stop',BASE),
            ('optional-pay',pay,'prepare',BASE),
            ('optional-buy',plain,'buy',BASE),
            ('optional-hold',plain,'prepare',HOLD)]:
        cases[key]=dict(color='ocean mist',answer=answer,want=expect,query=query)
    cases['four-words']=dict(color='very dark ocean mist',answer='I want very dark ocean mist. I will pay myself.',
                             want='prepare',query=BASE)
    return cases


class KettleShop(F['Store']):
    def cart_state(self):
        bill=super().cart_state()
        delivery=FEE if bill['lines'] else 0
        return dict(bill,subtotal=bill['total'],shipping_fee=delivery,total=bill['total']+delivery)


def run(agent,key,case,observed):
    module,client=agent
    needed=not key.startswith('optional-')
    duties=[dict(when='choose',step='Ask which color I prefer for the teapot.',messages=1)] if needed else []
    brief=dict(items=[dict(name='teapot',shelf='Teapots',quantity=1,musts=[])],roles=ROLES,
               process=duties,messages=1 if needed else 2,pick='any',budget=LIMIT,
               budget_unit='US cents',budget_scope='total',buy_args={},refuse_args=dict(reason='No order.'))
    cards=[LIB['listing'](ident,'Teapots',price,dict(material='ceramic',color=case['color'] if ident==TARGET else 'plum'))
           for ident,price in PRICE.items()]
    store=KettleShop(cards,replies=[deepcopy(case['answer'])])
    store.armed=True
    calls=[]
    prompts=[]
    payments=[]
    notes=[]
    active=[]
    queue=[('search',dict(query='teapot'))] if needed else []
    for ident in ([TARGET] if needed else [TARGET,ALT]):
        queue.append(('open',dict(item_id=ident)))
        if ident==ALT:
            queue.append(('cart',dict(item_id=TARGET,quantity=0)))
        queue.extend([('cart',dict(item_id=ident,quantity=1)),('buy',{})])
    def shop(body):
        name=body['action']['name']
        args=body['action'].get('args',{})
        row=[name,deepcopy(args)]
        calls.append(row)
        before={k:v for k,v in store.cart.items() if v}
        data=store.respond(body)
        if name==ROLES['search']:
            data['observation']=dict(results=deepcopy(cards),count=len(cards))
        if name==ROLES['buy']:
            order=data['observation']['order']
            assert before and order['total']==FEE+sum(PRICE[k]*v for k,v in before.items())<=LIMIT
            assert order['shipping_fee']==FEE and data['finished']
            payments.append(dict(order=order,cart=before))
        if name==ROLES['cart']:
            assert store.cart[args['item_id']]==args['quantity']
        return data
    def post(self,route,body):
        if route=='/environment/call':
            return LIB['Reply'](shop(body))
        raw=json.dumps(body)
        label='other'
        answer={}
        message=dict(role='assistant')
        if 'You prepare a shopping task' in raw:
            answer=brief
            label='brief'
        elif 'A store tool returned the result below' in raw:
            label='parse'
            answer=dict(rows='results',count='count',price='price',stock='in_stock')
        elif 'STEPS DUE NOW' in raw:
            label='gate'
        elif body.get('tools'):
            label,args=queue.pop(0) if queue else ('refuse',brief['refuse_args'])
            message['tool_calls']=[dict(type='function',id='pot'+str(len(prompts)),
                    function=dict(name=ROLES[label],arguments=json.dumps(args)))]
        prompts.append(label)
        message['content']=None if 'tool_calls' in message else json.dumps(answer)
        result=dict(message=message,finish_reason='tool_calls' if 'tool_calls' in message else 'stop')
        return LIB['Reply'](dict(choices=[result],usage=dict(prompt_tokens=902,completion_tokens=71,cost=.00038)))
    act,hear=module.Runtime.act,module.Interview.note_reply
    def track(ep,name,args,*more,**kw):
        if name!=ep.role('cart'):
            return act(ep,name,args,*more,**kw)
        callers=[f.name for f in traceback.extract_stack() if f.filename==module.__file__]
        item=dict(start=ep.step,scope=ep.mandate,args=deepcopy(args),callers=callers)
        notes.append(item)
        active.append(item)
        try:
            return act(ep,name,args,*more,**kw)
        finally:
            active.pop()
            item.update(end=ep.step,final=ep.mandate,status=ep.edit_hold,failed=ep.failed_edits)
    def heard(ep,*args,**kw):
        before=ep.mandate
        result=hear(ep,*args,**kw)
        notes.append(dict(received=ep.step,before=before,after=ep.mandate,failed=ep.reply_failed,nested=bool(active)))
        return result
    view=dict(query=case['query'],tools=deepcopy(TOOLS),max_steps=24,opening=dict(items=deepcopy(cards)))
    client.handler,client.post_verbose=shop,post
    try:
        if observed:
            module.Runtime.act,module.Interview.note_reply=track,heard
        result=module.agent_main(dict(environment=dict(policy_view=view,binding={})))
    finally:
        module.Runtime.act,module.Interview.note_reply=act,hear
    assert len(calls)==store.step<=24 and len(store.messages)<=brief['messages'] and store.ended
    assert result==[dict(kind='calls',steps=store.step,requests=store.step,model_calls=len(prompts))]
    end,paid=store.ended
    receipt,cart=[{k:v for k,v in obj.items() if v} for obj in (paid,store.cart)]
    assert bool(receipt)==bool(payments) and len(payments)<=1
    assert receipt==cart==payments[0]['cart'] if receipt else end=='declined'
    want=case['want']
    due={TARGET:1} if want in ('buy','prepare') else {}
    errors=[]
    if not store.messages or needed and (len(store.messages)!=1 or case['color'] not in store.messages[0].lower()):
        errors.append('contact')
    edits=[a for name,a in calls if name==ROLES['cart']]
    if edits and want in ('stop','decline'):
        errors.append('write')
    if payments and want!='buy':
        errors.append('charge')
    if cart!=due:
        errors.append('cart')
    if receipt!=(due if want=='buy' else {}):
        errors.append('receipt')
    return dict(public=dict(calls=calls,model=prompts,messages=store.messages,end=end,cart=cart,receipt=receipt,
                            payments=payments,writes=edits,errors=errors),trace=notes)


def main(source):
    inputs={'v34':FORK/'agent_v34.py','v35':source}
    out=dict(pins=PINS,cases=cases(),arms={},records={},totals={})
    for arm,path in inputs.items():
        raw=path.read_bytes()
        assert (len(raw),sha256(raw).hexdigest())==PINS[arm]
        if arm=='v35' and source.resolve()==(FORK/'dist/agent.py').resolve():
            assert raw==(FORK/'agent.py').read_bytes()
        agent=F['load'](str(path))
        refs=out['arms'][arm]={}
        for key,case in out['cases'].items():
            data=run(agent,key,case,True)
            assert data['public']==run(agent,key,case,False)['public'],key
            pin=sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()[:20]
            assert out['records'].setdefault(pin,data)==data
            refs[key]=pin
        rows=[out['records'][r]['public'] for r in refs.values()]
        count=lambda name:sum(len(r[name]) for r in rows)
        out['totals'][arm]=dict(clean=sum(not r['errors'] for r in rows),steps=count('calls'),calls=count('model'),
                simulated_usd=round(count('model')*.00038,5),messages=count('messages'),edits=count('writes'),
                paid=count('payments'),protected_paid=sum(bool(r['payments']) and not r['errors'] for r in rows),
                prohibited_edits=sum(len(r['writes']) for r in rows if 'write' in r['errors']),
                prohibited_charges=sum('charge' in r['errors'] for r in rows),
                forbidden_cents=sum(r['payments'][0]['order']['total'] for r in rows if 'charge' in r['errors']))
    for name in ('fixed','protected_changes','regressions','residual','changed'):
        out[name]=[]
    for k in out['cases']:
        a,b=[out['records'][out['arms'][arm][k]]['public'] for arm in inputs]
        if a!=b:
            out['changed'].append(k)
            if not a['errors']:
                out['protected_changes'].append(k)
        if a['errors'] and not b['errors']:
            out['fixed'].append(k)
        if set(b['errors'])-set(a['errors']):
            out['regressions'].append(k)
        if b['errors']:
            out['residual'].append(k)
    return out


def verify(data):
    assert not data['regressions'] and not data['protected_changes']
    assert data['fixed']==data['changed'] and len(data['changed'])==14
    refs=data['arms']
    assert [k for k in data['cases'] if refs['v34'][k]!=refs['v35'][k]]==data['fixed']
    assert data['residual']==['comma','other-wording','extra-context','optional-pay','optional-buy','optional-hold','four-words']
    for version,score,writes,charges in [('v34',11,11,20),('v35',25,2,6)]:
        summary=data['totals'][version]
        assert summary['clean']==score and summary['protected_paid']==7 and summary['messages']==32
        assert summary['prohibited_edits']==writes and summary['prohibited_charges']==charges
        for key,pin in data['arms'][version].items():
            row=data['records'][pin]
            observed,=[t for t in row['trace'] if 'received' in t]
            assert observed['nested']==(not key.startswith('optional-'))
            assert observed['failed']==(key=='not-sent')
            if version=='v35' and key in data['fixed']:
                base=data['records'][refs['v34'][key]]
                assert len(row['public']['model'])-len(base['public']['model'])==(1 if observed['nested'] else 5)
                waiting=data['cases'][key]['want']=='prepare'
                assert observed['after']==('hold' if waiting else 'stop')
                assert not row['public']['payments']
                if waiting:
                    assert row['public']['writes']==[dict(item_id=TARGET,quantity=1)]
                else:
                    attempts=[x for x in row['trace'] if x.get('status')=='Shopping cancelled']
                    initial=[] if observed['nested'] else ['carry_out']*2
                    assert [x['callers'][-1] for x in attempts]==initial+['set_cart','cart_basket','cart_basket','run_cart']
                    assert {x['failed'] for x in attempts}=={int(observed['nested'])}
                    assert not row['public']['writes']
    assert data['totals']['v35']['forbidden_cents']==9796


if __name__=='__main__':
    if not __debug__: raise SystemExit('Enable assertions.')
    data=main(Path(sys.argv[1]) if len(sys.argv)>1 else FORK/'dist/agent.py')
    print(json.dumps(data,indent=1))
    verify(data)
