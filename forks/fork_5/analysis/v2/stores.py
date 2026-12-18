"""Independent store, focused reader paths and clock-edge cases. No network access."""
import json
from types import SimpleNamespace
from variants2 import p

def system(body):
    text=body['messages'][0]['content']
    if isinstance(text,list):
        return ''.join(b.get('text','') for b in text)
    return text

def market(a,mode):
    question=p.question(3)
    view=question['environment']['policy_view']
    view.update(query='Buy one bowl. '+p.DUTY+' You may contact me once. Spend at most 11 EUR.',
                tools=[p.tool('reserve',sku='string',units='integer'),p.tool('write',message='string'),
                       p.tool('submit'),p.tool('exit')],
                opening={'results':[dict(sku='B-71',title='Bowl',category='bowls',price=11,currency='EUR',stock=3)]})
    brief=p.brief()
    brief.update(roles={'cart':'reserve','buy':'submit','refuse':'exit','ask':'write'},
                 items=[dict(name='bowl',shelf='bowls',musts=[],quantity=1)],budget=11,budget_unit='EUR')
    if mode=='short':
        view['tools'][1]['function']['parameters']['properties']['message']['maxLength']=14
    actions=[]
    def route(path,body):
        if path=='/environment/call':
            assert body['step']==len(actions)+1 and 'actions' not in body
            action=body['action']
            name=action['name']
            actions.append(action)
            obs={'ok':True}
            if name=='reserve':
                assert action['args']==dict(sku='B-71',units=1)
                obs.update(cart=[action['args']],amount_due=11,currency='EUR')
                if mode=='over':
                    obs.update(amount_due=12,shipping=1)
                if mode=='partial':
                    obs.update(partial=True)
                if mode=='surcharge':
                    del obs['amount_due']
                    obs.update(subtotal=11,shipping=1)
            elif name=='write':
                obs={'reply':{'conditional':'Yes, if delivery is free.','refuse':'No, cancel.','unrelated':'Blue is my favorite color.'}.get(mode,'Yes, I approve.')}
                if mode=='undelivered':
                    obs.update(sent=False)
                if mode=='empty':
                    obs={}
            else:
                assert name in ('exit','submit')
            return p.result(dict(step=body['step'],finished=name in ('exit','submit'),observation=obs))
        assert path=='/inference/chat/completions'
        text=system(body)
        if body.get('tools'):
            if actions:
                return p.reply({})
            fn=dict(name='reserve',arguments=json.dumps(dict(sku='B-71',units=1)))
            return p.reply(dict(tool_calls=[dict(id='r',type='function',function=fn)]))
        if text.startswith(a.BRIEF):
            return p.reply(brief)
        if text.startswith(a.FORBID):
            return p.reply(dict(forbidden=[]))
        if 'STEPS DUE NOW:' in text:
            if not any(t['name']=='write' for t in actions):
                msg='Do you approve the order at '+('10' if mode=='wrong' else '11')+' EUR?'
                return p.reply(dict(call=dict(tool='write',args=dict(message=msg))))
            return p.reply(dict(call=None,steps=[dict(done=True,step=p.DUTY,lines=[1])]))
        return p.reply({})
    p.Proxy.target=route
    trace=a.agent_main(question)
    assert not [t for t in trace if t.get('kind')=='crash'],trace[-4:]
    names=[t['name'] for t in actions]
    assert names and names[0]=='reserve' and names.count('write')<=1,(mode,actions)
    assert ('submit' in names)==(mode=='approved'),(mode,actions,trace[-8:])
    if mode=='short':
        assert 'write' not in names
    if mode in ('empty','conditional','undelivered','approved','refuse','unrelated'):
        assert 'write' in names,(mode,names)
    return dict(actions=actions,steps=len(actions),terminal=names[-1] in ('submit','exit'))

def complete(a):
    single={mode:market(a,mode) for mode in ('approved','conditional','refuse','undelivered','empty','wrong',
                                              'short','over','surcharge','partial','unrelated')}
    multiple={mode:mixed(a,mode) for mode in ('valid','swapped','alias','currency','interrupted','stock','conflict','missing')}
    return dict(single=single,multiple=multiple)

def readers(a):
    # Drive a known branch after normal startup. The payloads and receipts still use the real lane.
    question=p.question(30)
    view=question['environment']['policy_view']
    view['query']='Buy one cup. Do not contact me.'
    view['tools'] += [p.tool('detail',sku='string'),p.tool('find',q='string',cursor='integer')]
    brief=p.brief()
    brief.update(process=[],messages=0)
    brief['roles'].update(open='detail',search='find')
    wire=[]
    state={}
    def route(path,body):
        if path=='/inference/chat/completions':
            text=system(body)
            if text.startswith(a.BRIEF):
                return p.reply(brief)
            if text.startswith(a.FORBID):
                return p.reply(dict(forbidden=[]))
            return p.reply({})
        assert path=='/environment/call' and 'actions' not in body
        assert body['step']==len(wire)+1
        act=body['action']
        wire.append(act)
        name,args=act['name'],act['args']
        if name=='detail':
            seen=dict(p.ROW,sku=args['sku'],material='stoneware',finish='matte')
        elif name=='find':
            seen=dict(results=[],next=args['cursor']+1)
        elif name=='put':
            seen=dict(ok=False,applied=False,cart=[dict(sku=p.ARTICLE,units=1)],amount_due=8)
        else:
            assert name=='leave'
            seen={'ok':True}
        return p.result(dict(step=body['step'],finished=name=='leave',observation=seen))
    def drive(q):
        q.id_key,q.price_key,q.stock_key,q.units_key='sku','price','stock','units'
        ids=[p.ARTICLE,'C-982','C-983','C-984']
        q.rows={i:dict(p.ROW,sku=i) for i in ids}
        q.seen_order=ids[:]
        q.open_for_facts(1,'detail',[],'sku',ids[:2],[])
        q.read_line_facts(ids[2:],'detail','sku')
        opened=[]
        q.open_each('detail','sku',['C-985','C-986'],lambda i:not opened,lambda i,seen:opened.append(i))
        assert opened==['C-985']
        q.single_moves(1,'find',dict(cursor=0),'q',q.step+2,['ceramic','matte'])
        q.next_page=lambda tool,args,seen:dict(args,cursor=seen['next'])
        state['pages']=q.read_on('find',dict(q='look',cursor=0),dict(next=1),lambda n:n<2)
        assert state['pages']==(2,True)
        state['depth']=q.read_set(SimpleNamespace(next=dict(q='finish',cursor=1),tool='find'),2)
        assert state['depth']==2
        q.cart_lines={p.ARTICLE:1}
        q.cart_at=q.step
        q.cart_touched=True
        q.cart_uncertain=False
        args=dict(sku=p.ARTICLE,units=2)
        q.note_cart('put',args,q.act('put',args)['observation'])
        state['old_units_retained']=not q.cart_uncertain and q.cart_lines=={p.ARTICLE:1}
        assert state['old_units_retained']
        q.act('leave',{})
        return ''
    p.Proxy.target=route
    old=a.Loom.__dict__.get('first_moves')
    a.Loom.first_moves=drive
    try:
        log=a.agent_main(question)
    finally:
        if old is None:
            del a.Loom.first_moves
        else:
            a.Loom.first_moves=old
    assert not [t for t in log if t.get('kind')=='crash'],log[-5:]
    assert wire[-1]['name']=='leave' and state['old_units_retained']
    assert [w['args']['sku'] for w in wire if w['name']=='detail']==['C-981','C-982','C-983','C-984','C-985'],wire
    assert [w['args']['cursor'] for w in wire if w['name']=='find']==[0,0,1,2,1,2],wire
    return dict(injected='first_moves and next_page',state=state,wire=wire)

def mixed(a,mode,baseline=False):
    question=p.question(5)
    view=question['environment']['policy_view']
    view.update(query='Buy one plate and two spoons for at most 14 GBP. Do not contact me.',
                opening={'results':[dict(sku='PLT-1',title='Plate',category='plates',price=6,currency='GBP',stock=3),
                                    dict(sku='SPN-2',title='Spoon',category='spoons',price=4,currency='GBP',stock=3)]})
    if mode=='conflict':
        view['opening']['results'][1].update(shelf='plates')
    if mode=='missing':
        del view['opening']['results'][1]['category']
    brief=p.brief()
    brief.update(process=[],messages=0,budget=14,budget_unit='GBP',
                 items=[dict(name='plate',shelf='plates',quantity=1,musts=[]),
                        dict(name='spoon',shelf='spoons',quantity=2,musts=[])])
    actions=[]
    lines=[dict(sku='PLT-1',units=1),dict(sku='SPN-2',units=2)]
    def route(path,body):
        if path=='/environment/call':
            assert body['step']==len(actions)+1 and 'actions' not in body
            action=body['action']
            name=action['name']
            actions.append(action)
            obs={'ok':True}
            if name=='put':
                assert action['args']==lines[len(actions)-1]
                obs.update(cart=lines[:len(actions)],currency='GBP',amount_due=6 if len(actions)==1 else 14)
                if len(actions)==2:
                    if mode=='swapped':
                        obs.update(cart=[dict(lines[0],units=2),dict(lines[1],units=1)])
                    if mode=='currency':
                        obs.update(currency='USD')
                    if mode=='alias':
                        obs.update(cart=[dict(lines[0],other='SPN-2'),lines[1]])
                    if mode=='interrupted':
                        obs.update(partial=True)
                    if mode=='stock':
                        obs.update(updated=dict(view['opening']['results'][1],stock=1))
            else:
                assert name in ('pay','leave')
            return p.result(dict(step=body['step'],finished=name in ('pay','leave'),observation=obs))
        assert path=='/inference/chat/completions'
        text=system(body)
        if body.get('tools'):
            if len(actions)>=2:
                return p.reply({})
            fn=dict(name='put',arguments=json.dumps(lines[len(actions)]))
            return p.reply(dict(tool_calls=[dict(id='put',type='function',function=fn)]))
        if text.startswith(a.BRIEF):
            return p.reply(brief)
        if text.startswith(a.FORBID):
            return p.reply(dict(forbidden=[]))
        return p.reply({})
    p.Proxy.target=route
    trace=a.agent_main(question)
    assert not [t for t in trace if t.get('kind')=='crash'],trace[-4:]
    names=[t['name'] for t in actions]
    vetoes=[t['why'] for t in trace if t.get('kind')=='veto']
    assert names[:2]==['put','put'] and ('pay' in names)==(mode=='valid' and not baseline),(mode,actions,vetoes)
    if mode=='stock':
        assert 'insufficient stock' in vetoes,vetoes
    if mode=='swapped' and not baseline:
        assert 'quantity assigned to wrong item' in vetoes,vetoes
    return dict(actions=actions,vetoes=vetoes)

def additional(a):
    rows={}
    for case,expected in [('expired',0),('near',1),('exact',1),('enough',2),('both-lost',2),('lost-write',4),
                          ('bad-replay',1),('boolean-step',1),('already-paid',1),('conflicting',1),('late-decline',2)]:
        q=p.initial(a,remaining=12)
        q.process.clear()
        q.env.deadline={'expired':0,'near':95,'exact':96,'enough':97}.get(case,200)
        q.env.binding={'shop':{'scope':9}}
        sent=[]
        def route(path,body):
            assert path=='/environment/call'
            sent.append(json.dumps(body,sort_keys=True))
            data=dict(step=body['step'],finished=True,observation={'ok':True})
            if case=='boolean-step':
                return p.result(dict(data,step=True))
            if case=='bad-replay':
                return p.result(dict(data,replayed='yes'))
            if case in ('already-paid','conflicting'):
                return p.result(dict(data,finished=False,observation={'accepted':False,'status':'paid' if case=='already-paid' else 'processing'}))
            if case=='enough' and len(sent)==2:
                return p.result(dict(data,replayed=True))
            if case=='lost-write':
                return p.result(error={'status':503})
            raise ConnectionError('response lost')
        p.Proxy.target=route
        name='put' if case=='lost-write' else 'leave' if case=='late-decline' else 'pay'
        args=dict(sku=p.ARTICLE,units=2) if name=='put' else {}
        q.act(name,args)
        assert q.act('leave',{}) is None and q.act('pay',{}) is None
        assert q.env.count==len(sent)==expected and len(set(sent))<=1,(case,sent)
        if not q.finished:
            assert q.start_request('loop',a.LIGHT,[],512,None) is None and not q.calls
            assert q.broke or q.purchase_pending
        assert q.finished==(case=='enough') and q.step==int(case in ('enough','already-paid','conflicting'))
        if case=='lost-write':
            assert q.cart_uncertain and q.cart_seen_at==-1
        rows[case]=dict(attempts=len(sent),confirmed=q.step,finished=q.finished,pending=q.purchase_pending,blocked=q.broke)
    return rows
