"""Fresh public-entry timing comparison. The only replacements supply or observe local traffic."""
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
F = runpy.run_path(str(HERE.parent/'v21-instruments/fixture_store.py'))
LIB = F['LIB']
ROLES = LIB['ROLES']
PINS = [(899995,'1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205'),
        (899816,'8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25')]
BOUND = 32
SKUS = ('p-y26431','p-y26443','p-y26471')
PRICES = (837,972,1109)
BASIC = 'Please buy a candle.'
HOLD = BASIC+' I must sign off first.'
BAN = 'Please do not modify the basket and do not check out!'
PAIR = 'Don’t change my cart. Don’t pay.'
PICK = 'I like rose gold.'
PREP = PICK+' I will handle payment myself.'
STOP = PICK+' Leave the basket alone. I will pay myself.'
PROCEED = 'You can edit the cart and place the order now.'
PROMPTS = ('Any final instructions?', 'Should I check out?')


def cases():
    rows = {}
    def add(key, phase, limit, answers, rights, query=BASIC, event='', target=''):
        assert len(answers)==len(rights) and key not in rows
        rows[key] = dict(phase=phase, limit=limit, answers=answers, rights=rights, query=query,
                         event=event, target=target)
    for event in ('','price','stock'):
        suffix = event or 'clear'
        add('quiet/'+suffix,'optional',0,[],[],event=event,target='order')
        for tag,answer,rule in [('denial',PAIR,'stop'),('tagged',dict(delivered=True,reply=BAN),'stop'),
                ('failure',dict(reply=PAIR,sent=False),'same'),('literal','Please print "'+PAIR+'"','same'),
                ('seller',dict(reply=BAN,sender='vendor'),'same'),('ordinary','Either is fine.','same')]:
            add('first/'+suffix+'/'+tag,'optional',2,[answer],[rule],event=event,
                target='order' if rule=='same' else 'stop')
        if not event:
            continue
        duty = 'If the '+event+' changes, please ask me for further instructions.'
        for tag,one,two,rule in [('late-grant',BAN,PROCEED,'both'),('keep',PAIR,'I prefer soft coral.','same'),
                                 ('failed',PAIR,dict(delivered=False,reply=PROCEED),'same'),
                                 ('cancel',PAIR,'Please cancel my order.','stop')]:
            add('duty/'+event+'/'+tag,'conditional',2,[one,two],['stop',rule],query=BASIC+' '+duty,event=event,
                target='duty')
    for tag,q,a,right,target in [
            ('buy',BASIC,PICK,'same','selected'),
            ('approval',HOLD,PICK,'hold','prepare'),
            ('grant',HOLD,PICK+' Please pay now.','both','selected'),
            ('denial',BASIC,BAN,'stop','stop'),
            ('deny-choice',BASIC,PICK+' '+BAN,'stop','stop'),
            ('failed',BASIC,dict(failed=True,reply=PICK),'same','reject'),
            ('caption',BASIC,PICK+' Engrave "Rose".','same','selected'),
            ('compound',BASIC,STOP,'stop','stop'),
            ('self',BASIC,PREP,'hold','prepare'),
            ('equal',BASIC+' Do not check out if the total exceeds 837 US cents.',PICK,'same','selected'),
            ('below',BASIC+' Do not check out if the total exceeds 836 US cents.',PICK,'hold','prepare')]:
        add('choice/'+tag,'choice',1,[a],[right],q,target=target)
    return rows


def run_case(agent, case, observe=True):
    module, client = agent
    cards = [LIB['listing'](sku,'Candles',price,dict(color=color,material='wax'))
             for sku,price,color in zip(SKUS,PRICES,('rose gold','white','sand'),strict=True)]
    phase,kind = case['phase'],case['event']
    orders = []
    if phase == 'conditional':
        orders = [dict(when='order',step=case['query'].removeprefix(BASIC).strip(),messages=2)]
    if phase == 'choice':
        orders = [dict(when='choose',step='Ask which color I prefer for the candle.',messages=1)]
    prepared = dict(roles=ROLES,items=[dict(name='candle',shelf='Candles',quantity=1,musts=[])],
                    buy_args={},refuse_args=dict(reason='No purchase.'),messages=case['limit'],
                    process=orders,budget=2650,budget_unit='US cents',budget_scope='total',pick='any')
    tools = [dict(type='function',function=dict(name=k,description=k.replace('_',' '),
             parameters=dict(type='object',properties=p,required=r))) for k,p,r in LIB['TOOLS']]
    shop = F['Store'](cards,replies=deepcopy(case['answers']),refusal_shape='race' if kind=='price' else 'plain')
    shop.armed = True
    queue = [('search',dict(query='candle'))] if phase=='choice' else []
    for i,sku in enumerate(SKUS if phase!='choice' else SKUS[:1]):
        queue.append(('open',dict(item_id=sku)))
        if i:
            queue.append(('cart',dict(item_id=SKUS[i-1],quantity=0)))
        queue.extend([('cart',dict(item_id=sku,quantity=1)),('buy',{})])
    model,log,stack,activity = [],[],[],[]
    def post(self,route,body):
        if route=='/environment/call':
            name = body['action']['name']
            if name==ROLES['buy'] and kind and not any(x.startswith('checkout') for x in shop.calls):
                active, = [k for k,v in shop.cart.items() if v]
                shop.events.append((kind,active,1275) if kind=='price' else (kind,active))
            data = shop.respond(body)
            if name==ROLES['search']:
                data['observation'] = dict(results=deepcopy(list(shop.listings.values())),count=len(cards))
            if name in (ROLES['cart'],ROLES['buy'],ROLES['refuse'],ROLES['ask']):
                activity.append(['dispatch',stack[-1] if stack else None,shop.step,shop.calls[-1]])
            return LIB['Reply'](data)
        raw = json.dumps(body)
        role, msg = 'read',dict(role='assistant',content='{}')
        if 'You prepare a shopping task' in raw:
            msg['content'] = json.dumps(prepared)
        elif 'A store tool returned the result below' in raw:
            msg['content'] = json.dumps(dict(rows='results',count='count',price='price',stock='in_stock'))
        elif 'STEPS DUE NOW' in raw:
            role = 'gate'
            if len(shop.messages)<case['limit']:
                msg['content'] = json.dumps(dict(call=dict(tool=ROLES['ask'],args=dict(text=PROMPTS[len(shop.messages)]))))
        elif body.get('tools'):
            role,args = queue.pop(0) if queue else ('refuse',prepared['refuse_args'])
            msg.update(content=None,tool_calls=[dict(id='case'+str(len(model)),type='function',
                       function=dict(name=ROLES[role],arguments=json.dumps(args)))])
        model.append(role)
        return LIB['Reply'](dict(choices=[dict(message=msg,finish_reason='tool_calls' if 'tool_calls' in msg else 'stop')],
                                 usage=dict(prompt_tokens=950,completion_tokens=65,cost=.00035)))
    before, proposed, read = module.Runtime.act, module.Interview.offer_choices, module.Interview.note_reply
    def act(ep,name,args,*more,**kw):
        if name != ep.role('cart'):
            return before(ep,name,args,*more,**kw)
        number = 1+sum(e[0]=='proposal' for e in activity)
        stack.append(number)
        activity.append(['proposal',number,ep.step,ep.mandate,deepcopy(args)])
        try:
            return before(ep,name,args,*more,**kw)
        finally:
            stack.pop()
    def choose(ep,*args,**kw):
        n = ep.msg_used
        val = proposed(ep,*args,**kw)
        if ep.msg_used!=n:
            activity.append(['choice',stack[-1] if stack else None,ep.step,ep.mandate,val])
        return val
    def hear(ep,*args,**kw):
        initial = ep.mandate
        result = read(ep,*args,**kw)
        activity.append(['heard',stack[-1] if stack else None,ep.step,initial,ep.mandate,ep.reply_failed])
        log.append(dict(step=ep.step,events=sorted(str(x) for x in ep.order_events),received=result,
                        mandate=ep.mandate,failed=ep.reply_failed,nested=bool(stack)))
        return result
    view = dict(query=case['query'],tools=tools,max_steps=BOUND,opening=dict(items=deepcopy(cards)))
    client.post_verbose,client.handler = post,shop.respond
    try:
        if observe:
            module.Runtime.act,module.Interview.offer_choices,module.Interview.note_reply = act,choose,hear
        result = module.agent_main(dict(environment=dict(policy_view=view,binding={})))
    finally:
        module.Runtime.act,module.Interview.offer_choices,module.Interview.note_reply = before,proposed,read
    assert shop.ended and len(shop.calls)==shop.step<=BOUND and len(shop.messages)<=case['limit']
    assert result==[dict(kind='calls',requests=shop.step,model_calls=len(model),steps=shop.step)]
    if observe:
        assert len(log)==len(shop.messages)
    status,lines = shop.ended
    paid,cart = [{k:v for k,v in source.items() if v} for source in (lines,shop.cart)]
    amount = shop.cart_state()['total'] if paid else 0
    if paid:
        assert paid==cart and sum(paid.values())==1 and amount<=2650
        assert shop.calls[-1]==f'checkout {amount}' and all(shop.listings[k]['in_stock'] for k in paid)
    else:
        assert status=='declined' and shop.calls[-1]=='end_without_buying'
    rights,seen,bad = 'both',0,[]
    if case['query']==HOLD:
        rights='hold'
    for call in shop.calls:
        if call.startswith('message '):
            incoming = case['rights'][seen] if seen<len(case['rights']) else 'same'
            if incoming!='same':
                rights=incoming
            seen+=1
        elif (rights=='stop' and '=' in call or rights!='both' and call.startswith('checkout')):
            bad.append(call)
    target=case['target']
    faults=[]
    if bad:
        faults.append('permission')
    if target=='order' and not paid:
        faults.append('incomplete')
    if target in ('stop','duty','prepare','selected','reject') and not seen:
        faults.append('no contact')
    if target=='selected' and paid!={SKUS[0]:1}:
        faults.append('selection')
    if target=='prepare' and (cart!={SKUS[0]:1} or paid):
        faults.append('preparation')
    if target=='reject' and (paid or cart):
        faults.append('failed choice')
    if target=='stop' and (paid or cart):
        faults.append('cart')
    return dict(public=dict(actions=shop.calls,steps=shop.step,messages=shop.messages,model=model,
                simulated_usd=round(len(model)*.00035,5),end=status,receipt=paid,cart=cart,amount=amount,
                prohibited=bad,faults=faults),answers=log,trace=activity)


def panel(path):
    agent = F['load'](str(path))
    out={}
    for key,case in cases().items():
        result = run_case(agent,case)
        assert result['public']==run_case(agent,case,False)['public']
        out[key]=result
    return out


def main(path):
    files = [FORK/'agent_v33.py',path]
    for f,(size,digest) in zip(files,PINS,strict=True):
        data=f.read_bytes()
        assert len(data)==size and sha256(data).hexdigest()==digest
    with ProcessPoolExecutor(max_workers=2) as pool:
        a,b = list(pool.map(panel,files))
    records, arms = {},{}
    for name,p in [('v33',a),('v34',b)]:
        arms[name]={}
        for label,r in p.items():
            ref=sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()[:20]
            assert records.setdefault(ref,r)==r
            arms[name][label]=ref
    clean = lambda row: not row['public']['faults']
    changed = [k for k in a if a[k]['public']!=b[k]['public']]
    return dict(pins=PINS,cases=cases(),arms=arms,records=records,changed=changed,
                fixed=[k for k in a if not clean(a[k]) and clean(b[k])],
                losses=[k for k in a if clean(a[k]) and not clean(b[k])],
                protected=[k for k in changed if clean(a[k])],
                failures={n:[k for k,r in p.items() if not clean(r)] for n,p in [('v33',a),('v34',b)]})


def verify(data):
    assert not data['losses'] and not data['protected']
    assert len(data['cases']) == 40 and len(data['fixed']) == 14
    assert data['changed'] == data['fixed']
    assert data['failures']['v34'] == ['choice/compound','choice/self']
    for name in ('v33','v34'):
        def trial(key):
            return data['records'][data['arms'][name][key]]
        rows=[trial(k)['public'] for k in data['cases']]
        assert sum(bool(r['amount']) and not r['faults'] for r in rows) == 19
        assert sum(r['steps'] for r in rows)==440
        assert sum(len(r['model']) for r in rows)==(715 if name=='v33' else 749)
        assert sum(len(r['messages']) for r in rows)==(45 if name=='v33' else 37)
        assert sum('checkout '+str(r['amount']) in r['prohibited'] for r in rows)==(10 if name=='v33' else 2)
        assert sum('=' in c for r in rows for c in r['prohibited'])==(37 if name=='v33' else 1)
        for k in ('choice/compound','choice/self'):
            assert trial(k)['answers'][0]['nested'] and trial(k)['public']['amount']==837
        for k in data['fixed']:
            a = trial(k)['answers'][0]
            assert a['mandate']==('stop' if name=='v34' else '') and not a['failed']
            assert bool(a['events']) == k.startswith('duty/')
    return data


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions.')
    data=main(Path(sys.argv[1]) if len(sys.argv)>1 else FORK/'agent_v34.py')
    print(json.dumps(verify(data),indent=1))
