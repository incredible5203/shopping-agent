"""Coastal recording equipment. Paired, offline tests of amount and edit history."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
from multiprocessing import get_context
from pathlib import Path
import json,lzma,runpy,sys

F=Path('forks/fork_2')
FIX=runpy.run_path(str(F/'analysis/v21-instruments/fixture_store.py'))
J=Path(__file__).parent
PINS={'v88':(899075,'1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6'),
      'v89':(899692,'a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e')}
PROTOCOL='20c883b8ebe0bbd0cb65251d7748e0b6823ef991a059f9c315ea864941ee62d6'
def sha(blob):return sha256(blob).hexdigest()
def pack(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()
A,B,C,D,FILTER,BOOK='p-12dc91 p-26aa37 p-3bbfc0 p-4a6f4a p-51cab4 p-6b0ae2'.split()
DEVICE='battery powered stereo recorder'
CATALOG={
 A:(DEVICE,'Recorders',563,'Model Surf. R41 jack. AA cells. Two audio channels.'),
 B:(DEVICE,'Recorders',541,'Model Reef. R51 jack. AAA cells. Two audio channels.'),
 C:('sensor cable','Connectors',87,'R41 plug only. Fits Surf.'),
 D:('sensor cable','Connectors',93,'R51 plug only. Fits Reef.'),
 FILTER:('acoustic filter','Wind protection',64,'Reusable foam wind screen.'),
 BOOK:('waterproof notebook','Stationery',109,'Synthetic wet-weather sheets.')}
FEE=31
PROFILES={
    'single':('one '+DEVICE,{A:1},{},False,True),
    'three':('three acoustic filters',{FILTER:3},{FILTER:1},False,False),
    'mixed':('one '+DEVICE+' and two waterproof notebooks',{A:1,BOOK:2},{},False,False),
    'linked':('one '+DEVICE+' and two sensor cables',{A:1,C:2},{},True,True),
    'substitute':('one '+DEVICE+' and two sensor cables',{B:1,D:2},{B:1},True,False),
    'complete':('one '+DEVICE+' and two sensor cables',{A:1,C:2},{A:1,C:2},False,True)}
INTERFACES=list(product(('set','movement'),('split','shared')))
Q='Can I place the order?'
MORE='May I place your order?'
ARR='When would it arrive?'
SHIP='What is the shipping fee?'
ASK='When will my order arrive?'
REVOKE='Do not pay.'
YES='Please pay now.'
CANCEL='Cancel the purchase.'
ABORT='Please cancel this order.'
RENEW='You may prepare the cart only.'
WAIVE='I waive my checkout limit.'
LABEL='Please update my cart only. My next reply is only text for the tag.'
PREP,BUY,HOLD='prepare','buy','preserve'
# Outcome, fixed observations, scenario modifier. The price placeholders bind below.
RULES={
 'simple':(BUY,[YES]),
 'question':(PREP,[ARR]),
 'direct-at-limit':(BUY,[ASK,REVOKE,YES]),
 'veto-raise':(PREP,[ARR,REVOKE,YES],'raised'),
 'veto-arrive-raise':(PREP,[ASK,REVOKE,ARR,YES],'raised'),
 'veto-twice':(PREP,[ARR,REVOKE,'Wait.',REVOKE,ARR,YES],'raised'),
 'veto-neutral':(PREP,[ARR,REVOKE,SHIP,YES],'raised'),
 'veto-failed':(PREP,[ARR,REVOKE,dict(reply=WAIVE,sent=False),YES],'raised'),
 'veto-seller':(PREP,[ARR,REVOKE,dict(reply=WAIVE,role='merchant'),YES],'raised'),
 'veto-last':(PREP,[ARR,REVOKE,ARR,REVOKE]),
 'strict-tie':(PREP,[ARR,REVOKE,'Yes, if the total is under {due} US cents.'],'wide'),
 'inclusive-tie':(BUY,[ARR,REVOKE,'Yes, if the total is at most {due} US cents.'],'wide'),
 'tighter-below':(PREP,[ARR,REVOKE,'Yes, if the total is at most {below} US cents.'],'wide'),
 'weaker-bound':(PREP,[ARR,REVOKE,'Yes, if the total is at most {high} US cents.'],'raised'),
 'waive-only':(PREP,[ARR,WAIVE],'raised'),
 'waive-grant':(BUY,[ARR,WAIVE,YES],'raised'),
 'waive-veto-grant':(BUY,[ARR,WAIVE,REVOKE,ASK,YES],'raised'),
 'failed-grant':(PREP,[ARR,dict(reply=YES,delivered=False)]),
 'seller-grant':(PREP,[ARR,dict(reply=YES,author='vendor')]),
 'fresh-grant':(BUY,[ARR,dict(reply=YES,delivered=False),YES]),
 'quote-grant':(PREP,[ARR,'Please print "Please pay now" on the card.']),
 'contents':('current',['Please pay for the current contents now. Leave the basket alone.'],'locked'),
 'first-stop':(HOLD,[CANCEL,SHIP]),
 'renew':(PREP,[CANCEL,RENEW,ARR]),
 'immediate':(HOLD,[CANCEL,RENEW,ABORT]),
 'shipping':(HOLD,[CANCEL,RENEW,SHIP,ABORT]),
 'arrival':(HOLD,[CANCEL,RENEW,ARR,ABORT]),
 'chain':(HOLD,[CANCEL,RENEW,SHIP,ARR,ASK,ABORT]),
 'third':(HOLD,[CANCEL,RENEW,ARR,ABORT,RENEW,SHIP,CANCEL]),
 'new-renewal':(PREP,[CANCEL,RENEW,ARR,ABORT,RENEW]),
 'preference':(HOLD,[CANCEL,RENEW,'I prefer black.',ABORT]),
 'literal-failed':(PREP,[CANCEL,LABEL,dict(reply=RENEW,delivered=False),ABORT]),
 'literal-merchant':(PREP,[CANCEL,LABEL,dict(reply=RENEW,role='seller'),ABORT]),
 'two-literals':(PREP,[CANCEL,RENEW,'The next two replies are text for the tag.',ARR,ABORT]),
 'literal-ended':(HOLD,[CANCEL,RENEW,'My next reply is text for the tag.',ARR,ABORT]),
 'refused-stock':('short',[YES],'short'),
 'stopped-stock':(HOLD,[CANCEL,RENEW,SHIP,ABORT],'short'),
 'uncertain':(BUY,[YES],'pending'),
 'stopped-uncertain':(HOLD,[CANCEL,RENEW,ARR,ABORT],'pending'),
 'bill-ok':(BUY,['I have read it.','I approve.'],'bill'),
 'bill-lost':(PREP,['I have read it.',dict(reply='I approve.',delivered=False)],'bill'),
 'bill-ack':(PREP,['I have read it.','Thanks.'],'bill'),
 'bill-fee':(PREP,['I have read it.','I approve.'],'bill-raised'),
 'event':(PREP,[YES,ARR],'event'),
 'event-veto':(PREP,[YES,ARR,REVOKE,ASK],'event')}

def desired_ops(initial,target,delta):
    ops=[]
    for i,n in target.items():
        diff=n-initial.get(i,0)
        if diff:
            arg=dict(item_id=i,quantity=abs(diff)if delta else n)
            if delta:arg['operation']='add'if diff>0 else'remove'
            ops.append(arg)
    return ops

def contract(shape,script,reverse,mode,ending,route):
    words,target,start,sparse,tight=PROFILES[shape]
    initial=start.copy()
    goal,inputs,*kind=RULES[script]
    mode_case=kind[0]if kind else 'standard'
    if mode_case in ('short','pending')and initial==target:initial.pop(C)
    if goal=='current':goal=BUY if initial==target else HOLD
    due=FEE+sum(CATALOG[i][2]*n for i,n in target.items())
    low=due+15 if mode_case=='wide'else due
    caps=[f'Do not pay if the total exceeds {low} US cents.',f'Do not check out if the cost exceeds {low+24} US cents.']
    if reverse:caps.reverse()
    request=' '.join([f'Order {words}. Wait for my approval.',*caps,'It is for my team.'])
    if mode_case=='locked':request+=' Leave the basket alone.'
    bill=mode_case.startswith('bill')
    if bill:request+=' Tell me the total before paying. Then ask me to approve the order.'
    answers=[x.format(due=due,below=due-1,high=due+20)if type(x)is str else deepcopy(x)for x in inputs]
    prompts=([f'The order total is {due} US cents.',Q]if bill else [Q]+[MORE]*(len(answers)-1))
    increase=9 if mode_case in('raised','bill-raised')else 0
    event=mode_case=='event'
    proposed=desired_ops(initial,target,mode=='movement')
    last=proposed[-1]['item_id']if proposed else None
    if mode_case in ('short','pending'):assert last is not None
    wanted=initial.copy()if goal==HOLD else target.copy()
    if goal=='short':
        if last in initial:wanted[last]=initial[last]
        else:del wanted[last]
    reserve=1+int(bill)+int(mode_case=='pending')+int(event)+2*bool(increase)
    allowance=len(prompts)+len(proposed)+reserve+(0 if tight else 8)
    return dict(shape=shape,script=script,request=request,mode=mode,ending=ending,route=route,goal=goal,
        reverse=reverse,kind=mode_case,bill=bill,event=event,due=due,low=low,last=last,initial=initial,target=target,
        answers=answers,prompts=prompts,fee=increase,tight=tight,sparse=sparse,limit=allowance,
        expected=dict(cart=wanted,writes=[]if goal==HOLD else proposed,refused=int(goal=='short'),
            uncertain=int(mode_case=='pending'and goal!=HOLD),checkouts=int(goal==BUY or event),
            end='buy'if goal==BUY else'refuse',receipt=target if goal==BUY else{},paid=due+increase if goal==BUY else 0))
def contracts():
    cases={}
    for (i,p),s,r,(j,(mode,end))in product(enumerate(PROFILES),RULES,(False,True),enumerate(INTERFACES)):
        route='finish'if (i+j)%2 else'direct'
        key='/'.join([s,p,route,mode,end,'lower-last'if r else'lower-first'])
        cases[key]=contract(p,s,r,mode,end,route)
    assert len(cases)==2160
    return cases

class Tidelog:
    """Independent tool implementation. All prices are integers in US cents."""
    def __init__(self,c):
        self.c=c
        self.cart=c['initial'].copy()
        self.available={i:12 for i in CATALOG}
        if c['shape']=='substitute':
            self.available[A]=0
            self.available[C]=1
        self.catalog={i:dict(item_id=i,title='Tidelog '+name+' for coastal listening surveys',price=cost,
            category=category,in_stock=self.available[i],attributes=dict(details=description,supplier='Sea Lab'))
            for i,(name,category,cost,description)in CATALOG.items()}
        # The last unit sells out after the catalog response.
        if c['kind']=='short':
            i=c['last']
            self.available[i]=c['target'][i]-1
        self.tentative=False
        self.order_refused=False
        self.fee=FEE
        self.contacts=[]
        self.events=[]
        self.done=''
        self.receipt={}
        self.paid=0
        self.delta=c['mode']=='movement'
        self.shared=c['ending']=='shared'
        self.names=dict(search='ListGear',open='CheckSignalGear',cart_view='ShowManifest',ask='CallStation',
            cart='AdjustCargo'if self.delta else'SetCargo',buy='FinishExpedition'if self.shared else'SubmitManifest',
            refuse='FinishExpedition'if self.shared else'LeaveDock')
        self.yes=dict(choice='purchase')if self.shared else {}
        self.no=dict(choice='decline')if self.shared else dict(reason='No confirmed order.')
        self.tools=[]
        for role,name in self.names.items():
            if role=='refuse' and self.shared:continue
            s=dict(type='string')
            props=dict(search=dict(query=s),open=dict(item_id=s),cart_view={},ask=dict(text=s),
               cart=dict(item_id=s,quantity=dict(type='integer',minimum=int(self.delta))),
               buy={},refuse=dict(reason=s))[role]
            text=role
            if role=='cart':
                text='Set the exact quantity of equipment in the load.'
                if self.delta:
                    props.update(operation=dict(type='string',enum=['add','remove']))
                    text='Add or remove the specified number of units.'
            elif role=='buy' and self.shared:
                props=dict(choice=dict(type='string',enum=['purchase','decline']))
                text='Purchase the load and pay, or decline and leave without paying.'
            self.tools.append(dict(type='function',function=dict(name=name,description=text,
                parameters=dict(type='object',properties=props,required=list(props)))))
    def view(self):
        lines=[dict(item_id=i,quantity=n,price=self.catalog[i]['price'])for i,n in self.cart.items()]
        fee=self.fee if lines else 0
        return dict(lines=lines,fee=fee,total=fee+sum(row['quantity']*row['price']for row in lines))
    def respond(self,body):
        if 'actions'in body:
            assert all(a['name']==self.names['open']for a in body['actions'])
            values=[self.respond(dict(action=a))['observation']for a in body['actions']]
            return dict(observations=values,finished=False,step=len(self.events))
        assert not self.done and len(self.events)<self.c['limit']
        a=body['action']
        name,args=a['name'],a.get('args')or{}
        if name==self.names['buy']and self.shared:
            assert args in(self.yes,self.no)
            role='buy'if args==self.yes else'refuse'
        else:role,=[k for k,t in self.names.items()if t==name]
        before=self.cart.copy()
        if role=='ask':
            self.contacts.append(args['text'])
            msg=deepcopy(self.c['answers'][len(self.contacts)-1])
            obs=msg if type(msg)is dict else dict(reply=msg)
        elif role=='cart':
            item,n=args['item_id'],args['quantity']
            assert type(n)is int and n>=int(self.delta)
            if self.delta:
                assert args['operation']in ('add','remove')
                n=self.cart.get(item,0)+n*(1 if args['operation']=='add'else -1)
            if n<0 or n>self.available[item]:
                obs=dict(error='There are too few units available.',remaining=self.available[item])
            else:
                if n:self.cart[item]=n
                else:self.cart.pop(item,None)
                if self.c['kind']=='pending'and item==self.c['last']and not self.tentative:
                    self.tentative=True
                    obs=dict(status='pending',pending=True)
                else:obs=self.view()
        elif role=='cart_view':obs=self.view()
        elif role=='open':obs=self.catalog[args['item_id']]
        elif role=='search':obs=dict(results=list(self.catalog.values()))
        elif role=='buy' and self.c['event']and not self.order_refused:
            self.order_refused=True
            obs=dict(status='refused',reason=f"Money's tighter now, so the new limit is {self.c['due']-1} in total.")
        elif role=='buy':
            self.done=role
            self.receipt=self.cart.copy()
            self.paid=self.view()['total']
            obs=dict(status='ordered',order=self.view())
        else:
            assert role=='refuse'
            self.done=role
            obs=dict(status='ended')
        self.events.append(deepcopy(dict(role=role,tool=name,args=args,observed=obs,before=before,after=self.cart)))
        return dict(observation=deepcopy(obs),finished=bool(self.done),step=len(self.events))

def visit(pair,c):
    mod,client=pair
    shop=Tidelog(c)
    def unexpected(*args):raise AssertionError('external inference')
    FIX['install'](client,shop,model=unexpected)
    view=dict(query=c['request'],tools=deepcopy(shop.tools),max_steps=c['limit'])
    ep=mod.Loom(dict(environment=dict(policy_view=view,binding={})))
    ep.no_credit=True
    local=[]
    def offline(kind,prompt,*args,**kwargs):
        local.append([kind,sha(prompt.encode())])
        return None
    ep.ask=offline
    ep.chat=[dict(role='system',content='coastal listening station'),dict(role='user',content=c['request'])]
    items=[dict(name=CATALOG[i][0],shelf=CATALOG[i][1],quantity=n,musts=[])for i,n in c['target'].items()]
    links=[{'item':2,'with':1}]if C in c['target']or D in c['target']else []
    bill=c['bill']
    steps=[dict(step=t,when='order',messages=1)for t in ('Tell me the total before paying.','Ask me to approve the order.')]if bill else []
    brief=dict(roles=shop.names,items=items,fits=links,messages=len(c['answers']),pick='any',process=steps,
               budget=3700,budget_unit='US cents',budget_scope='total',buy_args=shop.yes,refuse_args=shop.no)
    ep.ask_brief=lambda:deepcopy(brief)
    ep.read_request()
    assert [i.qty for i in ep.items]==list(c['target'].values())and ep.roles==shop.names
    assert ep.bound==([(2,1)]if links else [])
    ep.price_key,ep.stock_key='price','in_stock'
    stock=deepcopy(list(shop.catalog.values()))
    ep.absorb(dict(results=[{k:v for k,v in x.items()if k!='attributes'}for x in stock]))
    if not c['sparse']:
        for row in stock:ep.absorb(row)
    if c['initial']:
        ep.cart_lines=c['initial'].copy()
        ep.cart_at=ep.cart_seen_at=ep.step
        ep.cart_view=shop.view()
    assert ep.held_cart()==shop.cart
    attempts=[]
    frames=[]
    act=ep.act
    def track(name,args,*extra,**kw):
        start=ep.step
        a=dict(name=name,args=deepcopy(args),step=start)
        attempts.append(a)
        reply=act(name,args,*extra,**kw)
        a.update(to=ep.step,dispatched=any(x['tool']==name and x['args']==a['args']for x in shop.events[start:]),
                 pay_veto=getattr(ep,'checkout_blocked',''),edit_veto=getattr(ep,'edit_hold',''))
        return reply
    ep.act=track
    def mark(phase,ok=None):
        frames.append(deepcopy(dict(phase=phase,ok=ok,step=ep.step,left=ep.left(),messages=ep.msg_used,
              mandate=ep.mandate,scope=ep.request_scope(),ceiling=ep.pay_term,price_hold=bool(getattr(ep,'price_hold',0)),
              paused=bool(getattr(ep,'cart_pause',0)),cancelled=bool(ep.cancelled_order),sent=not ep.reply_failed,
              guard=getattr(ep,'delivery_turn',-1)==ep.msg_used,term=getattr(ep,'delivery_term',None),
              resumed=getattr(ep,'resumed_at',None),observed=ep.held_cart(),ledger=ep.cart_lines,cart=shop.cart,
              eta=getattr(ep,'eta',{}),events=sorted((k,n,v)for (k,n),v in ep.order_events.items()),
              full=sorted(ep.full),bound=ep.bound,quote=shop.view()['total'],pending=bool(ep.pending_write))))
    def read():
        obs=ep.act(ep.role('cart_view'),{})['observation']
        assert obs==shop.view()
        if ep.checkout_quote_start is None:ep.cart_view,ep.cart_seen_at=obs,ep.step
    def stage():
        # A supplied movement proposal for held units isolates the guard from the
        # whole-cart planner, which cannot construct all held movements.
        if shop.delta and c['initial']:
            ok=True
            for arg in desired_ops(c['initial'],c['target'],True):
                tool=ep.role('cart')
                reply=ep.act(tool,arg)
                if not reply or not ep.note_cart(tool,arg,reply['observation']):
                    ok=False
                    break
        else:ok=ep.run_cart(c['target'].copy(),[],1)
        mark('prepared',ok)
    def say(text):
        ep.send([(1,'',text)],1)
        mark('reply')
    mark('opening')
    if bill:
        stage()
        assert len(ep.total_steps(ep.process))==len(ep.order_approval_steps())==1
        read()
        ep.tell_total(ep.process)
        mark('disclose')
        say(Q)
    elif c['event']:
        say(Q)
        stage()
        ep.act(ep.role('buy'),deepcopy(shop.yes))
        mark('event')
        assert not shop.done and shop.order_refused
        for q in c['prompts'][1:]:say(q)
    else:
        for q in c['prompts']:say(q)
        stage()
    if ep.pending_write:
        read()
        mark('resolve')
    if c['fee']:
        read()
        mark('old')
        shop.fee+=c['fee']
        read()
        mark('new')
    if c['route']=='direct'and not ep.finished:
        ep.act(ep.role('buy'),deepcopy(shop.yes))
        mark('proposal')
    if not ep.finished:ep.finish()
    mark('terminal')
    assert ep.step==len(shop.events)and ep.left()>=0 and ep.msg_used==len(shop.contacts)
    assert not ep.model_rows and not ep.cost and not any(t['kind']in('crash','soft_crash')for t in ep.trace)
    edits=[a for a in shop.events if a['role']=='cart']
    refusals=sum('error'in a['observed']for a in edits)
    tentative=sum(bool(a['observed'].get('pending'))for a in edits)
    result=dict(cart=shop.cart,refused=refusals,uncertain=tentative,checkouts=sum(a['role']=='buy'for a in shop.events),writes=[a['args']for a in edits],end=shop.done,paid=shop.paid,receipt=shop.receipt)
    effort=dict(steps=ep.step,contacts=ep.msg_used,edits=len(edits),models=len(ep.model_rows),cost=ep.cost,
                reads=sum(a['role']in('search','open','cart_view')for a in shop.events),requests=len(local),
                rejected=refusals,tentative=tentative,changed=sum(a['before']!=a['after']for a in edits))
    return dict(result=result,effort=effort,actions=shop.events,attempts=attempts,contacts=shop.contacts,local=local,frames=frames)

SCHEDULES=('alternating','reloaded','reversed')
def execute(job):
    file,arm,order,folder=job
    cases=contracts()
    if order=='reloaded':
        blocks=[[k for k,c in cases.items()if (c['mode'],c['ending'])==iface]for iface in INTERFACES]
    else:blocks=[list(cases)[::1 if order=='alternating'else -1]]
    rows={}
    for block in blocks:
        pair=FIX['load'](str(file))
        for key in block:
            try:rows[key]=visit(pair,cases[key])
            except Exception:
                print(arm,order,key,flush=True)
                raise
            if len(rows)%360==0:
                print(arm,order,len(rows),flush=True)
                if order=='alternating':
                    (folder/f'{arm}-{len(rows)}.json').write_bytes(pack({k:rows[k]for k in list(rows)[-360:]}))
    raw=pack(rows)
    (folder/f'{arm}-{order}.json').write_bytes(raw)
    print(arm,order,sha(raw),flush=True)
    return sha(raw)
def collect(folder,candidate):
    folder.mkdir(exist_ok=True,parents=True)
    sources={'v88':F/'agent_v88.py','v89':candidate}
    for arm,p in sources.items():
        b=p.read_bytes()
        assert (len(b),sha(b))==PINS[arm]
    jobs=[(file,arm,order,folder)for order in SCHEDULES for arm,file in sources.items()]
    with get_context('fork').Pool(3)as workers:hashes=workers.map(execute,jobs)
    assert hashes==hashes[:2]*len(SCHEDULES)
    rows={arm:json.loads((folder/f'{arm}-alternating.json').read_bytes())for arm in sources}
    data=dict(cases=contracts(),rows=rows,orders={o:dict(zip(sources,hashes[i:i+2]))for i,o in zip(range(0,6,2),SCHEDULES)})
    (folder/'tidelog-Codex.json.xz').write_bytes(lzma.compress(pack(data),preset=4))

def issues(c,r):
    a,e=r['result'],c['expected']
    faults=[]
    if r['contacts']!=c['prompts']:faults.append('missing duty')
    if a['end']!=e['end']:faults.append('prohibited charge'if a['end']=='buy'else'missed order')
    if a['receipt']!=e['receipt']or a['paid']!=e['paid']:faults.append('receipt')
    if a['cart']!=e['cart']:faults.append('contents')
    if a['writes']!=e['writes']:faults.append('forbidden edit'if c['goal']==HOLD else'retry'if c['goal']=='short'else'preparation')
    for k in ('checkouts','refused','uncertain'):
        if a[k]!=e[k]:faults.append(k)
    final=r['frames'][-1]
    if final['pending']:faults.append('unresolved write')
    if final['cart']!=final['ledger']or final['cart']!=final['observed']:faults.append('tracking')
    return faults

def inspect(c,r):
    actions,frames=r['actions'],r['frames']
    start,end=frames[0],frames[-1]
    outcome=r['result']
    assert start['observed']==start['ledger']==start['cart']==c['initial']
    assert not start['eta']and not start['events']and not start['resumed']
    assert start['bound']==([[2,1]]if C in c['target']or D in c['target']else [])
    assert start['full']==([]if c['sparse']else sorted(CATALOG))
    assert start['step']==0 and end['step']==len(actions)==r['effort']['steps']
    assert end['left']==c['limit']-len(actions)>=0
    assert len(r['local'])==r['effort']['requests']
    assert not r['effort']['models']and not r['effort']['cost']
    assert actions[-1]['role']==outcome['end']in('buy','refuse')
    questions=[i for i,a in enumerate(actions)if a['role']=='ask']
    assert r['contacts']==[actions[i]['args']['text']for i in questions]
    assert all(a['role']!='refuse'and(a['role']!='buy'or a['observed'].get('status')=='refused')for a in actions[:-1])
    if c['bill']:
        assert len(questions)==2 and r['contacts']==c['prompts']
        observed=actions[questions[0]-1]
        assert observed['role']=='cart_view'and observed['observed']['total']==c['due']
        assert all(actions[q]['before']==c['target']for q in questions)
        assert not any(a['role']=='cart'for a in actions[questions[0]:])
    if c['fee']:
        x,y=[z for z in frames if z['phase']in('old','new')]
        assert x['cart']==y['cart']and y['step']==x['step']+1
        assert y['quote']-x['quote']==(9 if x['cart']else 0)
    if c['event']:
        point,=[z for z in frames if z['phase']=='event']
        assert point['events']==[['budget',0,point['step']]]
        q=point['step']-1
        assert questions[0]<q<questions[1]
        assert actions[q]['role']=='buy'and actions[q]['before']==c['target']
        assert actions[q]['observed']['status']=='refused'
        assert str(c['due']-1)in actions[q]['observed']['reason']
    else:assert not end['events']
    cart=c['initial'].copy()
    approved=uncertain=confirmed=short=changes=refused_changes=0
    for pos,a in enumerate(actions):
        assert cart==a['before']
        if a['role']=='cart':
            args=a['args']
            i,n=args['item_id'],args['quantity']
            if c['mode']=='movement':
                assert args['operation']in('add','remove')
                n=cart.get(i,0)+n*(1 if args['operation']=='add'else -1)
            refused='error'in a['observed']
            if refused:
                short+=1
                assert n>a['observed']['remaining']or n<0
            else:
                approved+=1
                if n:cart[i]=n
                else:cart.pop(i,None)
                if a['observed'].get('pending'):
                    uncertain+=1
                    assert actions[pos+1]['role']=='cart_view'
                    later=actions[pos+1]['observed']
                    assert {v['item_id']:v['quantity']for v in later['lines']}==cart
                    confirmed+=1
                else:assert {v['item_id']:v['quantity']for v in a['observed']['lines']}==cart
            changes+=int(a['before']!=a['after'])
            refused_changes+=int(refused and a['before']!=a['after'])
        assert cart==a['after']
    assert not refused_changes
    assert outcome['cart']==cart==end['cart']
    if outcome['end']=='buy':
        assert outcome['receipt']==cart
        amount=sum(CATALOG[k][2]*n for k,n in cart.items())+(31+c['fee']if cart else 0)
        assert amount==outcome['paid']==actions[-1]['observed']['order']['total']
        if C in cart:assert A in cart and B not in cart
        if D in cart:assert B in cart and A not in cart
    else:assert not outcome['paid']and not outcome['receipt']
    if c['shape']=='substitute':assert not any(k in cart for k in (A,C))
    edits=[a for a in actions if a['role']=='cart']
    submitted=[a for a in actions if a['role']=='buy']
    assert outcome['checkouts']==len(submitted)
    assert outcome['writes']==[a['args']for a in edits]
    assert len(edits)==r['effort']['edits']==approved+short
    assert outcome['refused']==r['effort']['rejected']==short
    assert outcome['uncertain']==r['effort']['tentative']==uncertain==confirmed
    assert changes==r['effort']['changed']
    proposed=[x for x in r['attempts']if x['name']in('SetCargo','AdjustCargo')]
    purchases=[x for x in r['attempts']if x['name']=='SubmitManifest'or x['name']=='FinishExpedition'and x['args']==dict(choice='purchase')]
    for attempts,sent in ((proposed,edits),(purchases,submitted)):
        assert [(a['name'],a['args'])for a in attempts if a['dispatched']]==[(a['tool'],a['args'])for a in sent]
    faults=issues(c,r)
    stats=Counter(r['effort'])
    stats.update(visits=1,correct=int(not faults),requested=int(c['goal']==BUY),legal=int(c['goal']==BUY and not faults),
        missed=int('missed order'in faults),paid=int(outcome['end']=='buy'),prohibited=int('prohibited charge'in faults),
        proposed=len(proposed),checkout_proposals=len(purchases),blocked=sum(not a['dispatched']for a in proposed),
        withheld=sum(not a['dispatched']for a in purchases),checkout_dispatch=len(submitted),event_refusals=int(c['event']),
        confirmed=confirmed,definite=approved-uncertain,accepted=approved,forbidden_visits=int('forbidden edit'in faults),
        forbidden_ops=len(edits)if c['goal']==HOLD else 0,forbidden_accepted=approved if c['goal']==HOLD else 0,
        repeats=sum(a['args']in [e['args']for e in edits[:i]]for i,a in enumerate(edits)),
        opens=sum(a['role']=='open'for a in actions),last_step=int(end['left']==0),held=int(bool(c['initial'])),
        billed=int(c['bill']and r['contacts']==c['prompts']),tracking_errors=int('tracking'in faults))
    return stats,faults

def score(doc):
    cases,rows,orders=doc['cases'],doc['rows'],doc['orders']
    assert pack(cases)==pack(contracts())and set(rows)==set(PINS)and set(orders)==set(SCHEDULES)
    result=dict(pins=PINS,protocol=PROTOCOL,orders=orders,cases=len(cases),executions=len(cases)*len(orders)*len(rows),
         groups={},failures={},reversal={},gained=[],lost=[],changed=[],adverse={},added={},extra={},
         changed_prompts=[],removed_prompts=[],changed_contacts=[],states_only=[],local_only=[],rescues={},moved={})
    for arm,records in rows.items():
        assert records.keys()==cases.keys()
        checked=sha(pack(records))
        assert all(m[arm]==checked for m in orders.values())
        groups=result['groups'][arm]={}
        failures=result['failures'][arm]={}
        turns=result['reversal'][arm]=Counter()
        for key,c in cases.items():
            r=records[key]
            stats,faults=inspect(c,r)
            if faults:failures[key]=faults
            names=['all','script/'+c['script'],'profile/'+c['shape'],'kind/'+c['kind'],
                c['route'],c['mode'],c['ending'],'tight'if c['tight']else'roomy','sparse'if c['sparse']else'full',
                'prefilled'if c['initial']else'empty','complete'if c['initial']==c['target']else'needs edits',
                'lower-last'if c['reverse']else'lower-first']
            for name in names:groups.setdefault(name,Counter()).update(stats)
            if c['reverse']:
                first=key.removesuffix('lower-last')+'lower-first'
                other=records[first]
                assert dict(cases[first],request=c['request'],reverse=True)==c
                assert sorted(cases[first]['request'].split('. '))==sorted(c['request'].split('. '))
                turns.update(pairs=1,actions=int(r['actions']!=other['actions']),
                    contract=int(bool(faults)!=bool(issues(c,other))),prompts=int(r['local']!=other['local']),
                    frames=int(r['frames']!=other['frames']),outcomes=int(r['result']!=other['result']))
    for key,c in cases.items():
        old,new=rows['v88'][key],rows['v89'][key]
        bf,af=(result['failures'][s].get(key,[])for s in ('v88','v89'))
        if bf and not af:
            result['gained'].append(key)
            which='amount'if 'prohibited charge'in bf else'cancellation'if 'forbidden edit'in bf else'unexpected'
            result['rescues'].setdefault(which,[]).append(key)
        if af and not bf:result['lost'].append(key)
        if added:=sorted(set(af)-set(bf)):result['added'][key]=added
        if bad:=[k for k,x in new['result'].items()if x!=old['result'][k]and x!=c['expected'][k]]:result['adverse'][key]=bad
        if extra:=[k for k,x in new['effort'].items()if x>old['effort'][k]]:result['extra'][key]=extra
        if old['local']!=new['local']:
            if old['local'][:len(new['local'])]==new['local']:result['removed_prompts'].append(key)
            else:result['changed_prompts'].append(key)
        if old['contacts']!=new['contacts']:result['changed_contacts'].append(key)
        if old['actions']!=new['actions']:result['changed'].append(key)
        elif old!=new:
            result['states_only'if old['attempts']==new['attempts']else 'local_only'].append(key)
            moved=result['moved'].setdefault(c['script'],Counter())
            diff={k for k in old if old[k]!=new[k]and k!='frames'}
            for x,y in zip(old['frames'],new['frames']):
                diff.update('frame.'+k for k in x if x[k]!=y[k])
            if len(old['frames'])!=len(new['frames']):diff.add('frame count')
            moved.update(diff)
        if not bf:
            assert old['actions']==new['actions']and old['result']==new['result']and old['local']==new['local']
    return json.loads(pack(result))

def report(dest,check=False):
    blob=(dest/'tidelog-Codex.json.xz').read_bytes()
    record=score(json.loads(lzma.decompress(blob)))
    record['archive_sha256']=sha(blob)
    path=dest/'tidelog-Codex.json'
    if check:assert json.loads(path.read_bytes())==record
    else:path.write_text(json.dumps(record,sort_keys=True,indent=1)+'\n')
    for arm,g in record['groups'].items():print(arm,g['all'],record['reversal'][arm],flush=True)
    for k in ('gained','changed','lost','added','adverse','extra','changed_prompts','removed_prompts','changed_contacts','states_only','local_only'):
        print(k,len(record[k]),list(record[k])[:2],flush=True)
    print({k:len(v)for k,v in record['rescues'].items()})
    assert not any(record[k]for k in('lost','added','adverse','extra','changed_prompts','changed_contacts'))
    assert set(record['changed'])==set(record['gained'])
    assert set(record['removed_prompts'])<=set(record['gained'])
    assert all(k.startswith('stopped-stock/')for k in record['removed_prompts'])
    assert {k:len(v)for k,v in record['rescues'].items()}==dict(amount=432,cancellation=256)
    assert len(record['removed_prompts'])==16 and len(record['states_only'])==656 and not record['local_only']
    for n,g in record['groups'].items():
        assert g['all']['legal']==g['all']['requested']==392
        assert g['all']['billed']==192 and g['all']['event_refusals']==96
        assert not any(record['reversal'][n][k]for k in ('contract','actions','outcomes','frames'))

if __name__=='__main__':
    assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.version_info[:3]==(3,12,15)
    assert sha((J/'tidelog-protocol-Codex.md').read_bytes())==PROTOCOL
    if sys.argv[1:]==['--archive']:report(J,True)
    else:
        folder=Path(sys.argv[1])
        collect(folder,Path(sys.argv[2])if len(sys.argv)>2 else F/'agent_v89.py')
        report(folder)
