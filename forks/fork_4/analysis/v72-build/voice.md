# v72 disclosure, source and approval probes

Run from the private ORO checkout with Python 3.10+ and assertions enabled. Inputs are pinned. The merchant and inference responses are local doubles. No external service or consumer account is used.

```bash
python3 -IB - <<'PY'
from pathlib import Path
import collections,hashlib,json,re,sys,types
assert __debug__
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def digest(x):return sha(js(x).encode())
F=Path('forks/fork_4')
def pinned(name,pin):
    b=(F/name).read_bytes()
    assert sha(b)==pin,name
    return b.decode()
v71='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
v72='af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77'
arms={'v71':pinned('agent_v71.py',v71),'v72':pinned('agent.py',v72),'dist':pinned('dist/agent.py',v72)}
b=arms['v72']
assert b==arms['dist']
if (F/'agent_v72.py').exists():assert pinned('agent_v72.py',v72)==b
base=pinned('analysis/v71-build/pay.md','8fab4b6226e63f8f969e96ce69ff180501000c20982c5283340fdafde5dbe2f2')
kit=base.split("<<'PY'\n",1)[1].split('\nPY\n',1)[0].split('pins=dict(v70=ib')[0]
exec(kit[:kit.index('def load(')]+kit[kit.index('class Clock:'):kit.index('def episode(')])
def inject(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
direct="|i approve (?:my|this|the) order)[.!]?',reply)"
source="start=r'(?:^|[,.!;]"
def variant(tag):
    s=b
    if 'D' in tag:s=inject(s,direct,direct.replace('approve','(?:approve|authori[sz]e)'))
    if 'C' in tag:s=inject(s,direct,direct.replace('approve','(?:approve|confirm)'))
    if 'S' in tag:s=inject(s,source,source.replace('[,.!;]','(?<! wrote)(?<! said)[,.!;]'))
    if 'X' in tag:s=inject(s,source,source.replace('[,.!;]','[.!;]'))
    return s
for tag in ['D','C','S','DS','X']:arms[tag]=variant(tag)
def agent(tag):
    a=types.ModuleType('offline')
    exec(compile(arms[tag],tag,'exec'),vars(a))
    a.time=Clock()
    return a
def forbidden(*args,**kw):raise SystemExit('unexpected model call')
def start(a):
    view=dict(finished=False,query='Buy a lamp and a kettle. Tell me the total before paying.',max_steps=7,
        tools=[check.tool('chat',message='string'),check.tool('put',sku='string',qty='integer'),check.tool('order'),check.tool('leave')])
    h=a.Heron(dict(environment=dict(binding=dict(session_id='offline'),policy_view=view)))
    h.roles=dict(cart='put',ask='chat',buy='order',refuse='leave')
    h.items=[a.Item(i,i,1,[]) for i in ('lamp','kettle')]
    h.rows={k:dict(sku=k,title=i.name,category=i.name,stock=4,currency='USD',price=p) for k,i,p in zip('LK',h.items,[19,7])}
    h.id_key='sku';h.price_key='price';h.stock_key='stock'
    h.cart_lines={'L':1,'K':1}
    h.money='USD';h.brief=dict(pick='cheapest',budget_unit='USD')
    h.msg_limit=2;h.think=forbidden;h.gate_stage='order'
    h.category_key=lambda:'category'
    h.buyable=lambda i:True
    h.process=[]
    return h
def dutyrow(text,reply=False,phase='order',n=1):return dict(when=phase,step=text,messages=n,reply=reply)
notice=dutyrow('Tell me the total before paying.')
approve=dutyrow('Get my permission before checkout.',True)
def merchant(h,words):
    sent=[]
    def respond(path,body):
        assert path=='/environment/call' and body['action']['name']=='chat',(path,body)
        sent.append(body['action']['args']['message'])
        obs=words if type(words)==dict else dict(reply=words)
        return SimpleNamespace(error=None,data=dict(step=body['step'],finished=False,replayed=False,observation=obs))
    check.OfflineProxy.case=SimpleNamespace(respond=respond)
    return sent
def replacement(s):
    return inject(s,'or not self.simple_view(row) or not self.plain_store()', 'or not self.simple_view(row,True) or not self.plain_store()')
arms['V']=replacement(b)
arms['VD']=replacement(arms['D'])
arms['T']=inject(b,'        self.told_key=key\n','        self.told_key=key;self.total_told=self.cart_mark(),total\n')
def choice(a,shape,answers,fee=0,claim=None,product='pot'):
    a.time=Clock();a._PACE.at=0
    step=f'Show me the {product} before choosing.'
    row=dict(sku='S3',title=product,category=product,price=19,color='blue',currency='USD',stock=5)
    copy=dict(row)
    query=f'Buy a {product}. '+step+f' You may send {len(answers)} messages.'
    view=dict(query=query,max_steps=9,opening=dict(results=[dict(row)]),
        tools=[check.tool('chat',message='string'),check.tool('put',sku='string',qty='integer'),check.tool('order'),check.tool('leave')])
    if shape!='classic':view['finished']=False
    if shape=='zero':view['finished']=0
    if shape=='extra':view['opening']['terms']='Price at checkout may change.'
    h=a.Heron(dict(environment=dict(binding=dict(session_id='offline'),policy_view=view)))
    h.roles=dict(cart='put',ask='chat',buy='order',refuse='leave')
    h.items=[a.Item(product,product,1,[])]
    h.rows={'S3':row};h.id_key='sku';h.price_key='price';h.stock_key='stock'
    h.brief=dict(pick='cheapest',budget_unit='USD')
    h.msg_limit=len(answers);h.think=forbidden
    h.process=[dutyrow(step,False,'choose')]
    wires=[];asks=[];sent=[];gates=[];receipts=[]
    label=claim or f'I found a blue {product} for 19 USD. Would you like it?'
    def reader(kind,prompt,*args):
        assert kind=='gate'
        gates.append(sha(prompt.encode())[:12])
        if len(asks)<len(answers):
            q=label if not asks else f'Is this {product} still suitable?'
            return dict(steps=[],call=dict(tool='chat',args=dict(message=q)))
        return dict(steps=[dict(step=step,done=True,lines=list(range(1,1+len(asks))))])
    h.ask=reader
    def respond(path,body):
        assert path=='/environment/call' and body['step']==1+len(wires)
        name,args=body['action']['name'],body['action']['args']
        wires.append([name,args])
        if name=='chat':
            obs=dict(reply=answers[len(asks)])
            sent.append(args['message']);asks.append(obs)
        elif name=='put':
            assert args==dict(sku='S3',qty=1)
            obs=dict(ok=True,cart=[dict(args)],total=19+(fee if isinstance(fee,int) else 0),currency='USD',shipping=fee)
            if fee=='echo':obs.update(shipping=0,cart_id='R7')
            receipts.append(dict(obs))
        else:
            assert name=='order' and not args
            obs=dict(ok=True)
        return SimpleNamespace(error=None,data=dict(step=body['step'],finished=name=='order',replayed=False,observation=obs))
    check.OfflineProxy.case=SimpleNamespace(respond=respond)
    seen=bool(h.display_row())
    valid,words=h.gate('choose')
    if valid and h.act('put',dict(sku='S3',qty=1)):
        h.act('order',{})
    assert row==copy
    assert not [t for t in h.trace if 'crash' in t['kind']]
    return dict(view=seen,valid=valid,path=''.join(w[0][0] for w in wires),
        cap=getattr(h,'choice_ceiling',None),free=getattr(h,'free_delivery',None),
        wait=getattr(h,'offer_deferred',None),blocked=h.block_reason,sent=sent,
        calls=len(gates),history=digest([gates,wires,receipts,words,h.msg_used,h.left()]))
def narrow(s):
    return inject(s,'or not self.simple_view(row) or not self.plain_store()', 'or not self.simple_view(row,self.msg_limit==1) or not self.plain_store()')
arms['N']=narrow(b)
arms['ND']=narrow(arms['D'])
tests={}
def scenario(k,want,answer,more=None,fee=0,claim=None,product='pot'):
    tests[k]=dict(want=want,answers=[answer]+([more] if more else []),fee=fee,claim=claim,product=product)
ceiling='Only if the total is below 19 USD.'
shipping='Only if shipping is free.'
scenario('exclusive',False,ceiling)
scenario('inclusive',True,'Only if the total is at most 19 USD.')
scenario('fees',False,'Only if the total is no more than 19 USD.',fee=1)
scenario('bigger',True,'Only if the total is under 22 USD.',fee=2,product='desk lamp')
scenario('currency',False,'Only if the total is at most 25 CAD.')
scenario('free',True,shipping)
scenario('free-word',True,shipping,fee='free')
scenario('free-text',True,shipping,fee='No charge')
scenario('free-zero',True,shipping,fee='0 USD')
scenario('free-receipt',True,shipping,fee='echo')
scenario('fee',False,shipping,fee=2)
scenario('together',False,'Only if shipping is free and the total is at most 23 USD.',fee=1)
scenario('delay',False,'Please wait.')
scenario('other',False,'Please choose a green one instead.')
scenario('normal',True,'That one works for me.')
scenario('old-delay',True,'The previous note said, please wait. I want this one now.')
scenario('old-cap',True,'My earlier reply was “only if shipping is free”. I will cover shipping.',fee=1)
scenario('paraphrase-cap',False,'Please keep the final cost strictly below 19 USD.')
scenario('paraphrase-free',False,'I need delivery at no extra charge.',fee=2)
scenario('paraphrase-q',False,ceiling,claim='Blue pot, 19 USD. Is that suitable for you?')
scenario('wrong-claim',False,'Looks good.',claim='I found a blue pot for 17 USD. Would you like it?')
scenario('restore',True,ceiling,'Drop the total limit and buy it.')
scenario('restore-fresh',True,ceiling,'Forget my price ceiling. I will pay 19 USD. Please order it.')
scenario('restore-fee',True,shipping,'I will pay for shipping.',fee=2)
scenario('restore-fee-fresh',True,shipping,'Shipping can cost 2 USD. Go ahead and get it.',fee=2)
scenario('quote-hold',False,ceiling,'You asked me to say “drop the limit and buy it”. I still need the old ceiling.')
scenario('switch-down',False,'Sounds good.',ceiling)
scenario('switch-up',True,ceiling,'Only if the total is at most 19 USD.')
scenario('switch-color',False,'Sounds good.','I want it in red, not blue.')
scenario('switch-pause',False,'Sounds good.','Hold off for now.')
scenario('repeated',False,ceiling,'Only if the total is less than 19 USD.')
scenario('switch-yes',True,'Please wait.','I am now ready. Order this one.')
def choices(a):
    rows={}
    for shape in ('classic','public','zero','extra'):
        for name,c in tests.items():
            kw={k:v for k,v in c.items() if k!='want'}
            r=choice(a,shape,**kw)
            rows[shape+'/'+name]=dict(r,ok=(r['path'].endswith('o')==c['want']))
    return rows

# Real disclosure and permission methods. Only the continuation beyond each
# recovery check is replaced with a non-mutating sentinel.
def locks(a,kind):
    h=start(a);h.max_steps=6
    h.process=[notice,approve]
    log=[];sent=merchant(h,'Okay.')
    if kind=='one':h.msg_limit=1;h.process=[notice]
    if kind=='zero':h.rows['L']['price']=h.rows['K']['price']=0
    if kind=='reply':h.process=[dict(notice,reply=True)]
    if kind=='choose':h.process=[dict(notice,when='choose')]
    if kind=='no-contact':h.no_contact=True
    if kind=='plain':h.process=[notice]
    if kind=='manual-single':h.process=[notice];h.msg_limit=1
    if kind=='manual-partial':h.process=[notice];h.msg_limit=1;del h.cart_lines['L']
    if kind=='manual-together':h.process=[dutyrow('Tell me the total and ask permission before checkout.',True)]
    if kind=='end':h.process.append(dutyrow('Tell me if nothing is purchased.',False,'end'))
    h.hr_name_verdict=lambda *args:'met'
    def state(phase):
        trace=[]
        h.hv_repick_lines=lambda before:(trace.append('R'),{})
        h.hr_snapshot=lambda:trace.append('S') or dict(needs={1})
        h.missing_items=lambda:trace.append('F') or []
        assert 4<=h.left()<=h.limits.swap_few
        assert h.hv_repick({})==h.hr_sold_swap({'needs':set()})==h.hr_complete_basket()==''
        hold=h.hr_keep_told([], 'put')
        swap=h.hr_swap_ok('K','other',2)
        assert not [r for r in h.trace if r['kind']=='soft_crash']
        log.append(dict(phase=phase,contacts=h.msg_used,left=h.left(),branches=''.join(trace),hold=bool(hold),
            swap=swap,amount=h.cart_total(),memory=h.total_told,told=h.told_key==h.order_key(),approved=h.consent==h.order_key(),
            due=[p['step'] for p in h.due('order')],exit_due=h.gate_due('end')))
    state('initial')
    if kind.startswith('manual'):
        h.send([(1,'',f'The order total is {int(h.cart_total())} USD.')],1)
    else:h.tell_total(h.ordered_steps)
    state('disclosed')
    if kind in ('plain','no-contact','one','reply','choose','manual-single','manual-partial'):return [sent,log]
    if kind in ('fee','sku','requirements','price'):
        if kind=='fee':h.charges+=1
        if kind=='price':h.rows['L']['price']+=3
        if kind=='sku':
            h.rows['B']=dict(h.rows['L'],sku='B')
            h.cart_lines={'B':1,'K':1}
        if kind=='requirements':h.items[0].told.append('finish: matte')
        state('changed')
        h.tell_total(h.ordered_steps)
    else:
        sent2=merchant(h,'Please wait.' if kind=='hold' else 'I approve this order.')
        h.send([(1,'','May I place this order?')],1)
        sent.extend(sent2)
    state('final')
    return [sent,log]
sit='one normal hold zero end plain choose reply no-contact fee price requirements sku manual manual-single manual-partial manual-together'.split()
script=kit[kit.index('def episode('):]
script=inject(script,"assert path.startswith('BQP') and path.count('Q')==1","assert path.startswith('BQ') and path.count('Q')==1,path")
script=inject(script,"reply='Absolutely! Please place my order.'","reply=buyer")
script=inject(script,"    question='Can I buy one compass for 31 USD?'","    question=prompted")
script=inject(script,"    return dict(path=path,prefix=receipt,", "    return dict(path=path,prefix=receipt,cost_trace=sha(json.dumps([wire,models],sort_keys=True).encode()),")
exec(script)
ask='Can I buy one compass for 31 USD?'
either='May I buy one compass for 31 USD or leave it?'
voices={}
def voice(group,label,want,answer,q=ask):
    voices[group+'/'+label]=dict(want=want,answer=answer,q=q)
for label,answer in {
    'british':'I authorise my order.', 'us':'I authorize this order!', 'simple':'I approve this order.',
    'confirm':'I confirm the order.', 'object':'I authorize the purchase.', 'context':'I checked what they wrote, please proceed.',
    'context2':'I double checked what I said, go ahead.', 'fresh':'The agent wrote, yes. I authorize this order.',
    'switch':'The clerk was mistaken. My decision is final, please place this order.',
    'switch-2':'I reviewed the original price. I approve this order.',
    'wording':'I authorize you to place my order.', 'amount':'I authorize payment of 31 USD for one compass.',
    'choice':'Yes, please purchase the compass.', 'amount-confirm':'I confirm this order at 31 USD.'}.items():
    voice('grant',label,True,answer)
for label,answer in {
    'seller':'The invoice writer said, please proceed.', 'historic':'The record shows my earlier reply, I approve this order.',
    'old':'My predecessor wrote, I authorize this order.', 'quote':'The only text in the manual is “I approve this order.”',
    'guide':'Our policy example reads, please place my order.', 'past':'My previous message said, order it.',
    'quote2':'The customer wrote, please buy it.', 'inquiry':'Did the assistant say, please proceed?',
    'wrong':'I confirm this order at 33 USD.', 'wrong-unit':'I authorize my order for 31 CAD.',
    'pause':'I confirm the order details. Please wait.', 'different':'Please buy a thermometer.',
    'negation':'I do not authorize a purchase.', 'revoked':'I revoke my authorization.',
    'mixed':'The agent said yes. I am asking you to hold off.'}.items():
    voice('report-or-deny',label,False,answer)
for label,want,answer in [('yes',False,'Yes.'),('either',False,'Okay.'),('leave',False,'Leave it.'),
        ('first',True,'The first option, please.'),('place',True,'Please place my order.'),
        ('approve',True,'I approve this order.'),('explicit',True,'I authorize this order.')]:
    voice('alternatives',label,want,answer,either)
def speech(a):
    global buyer,prompted
    records={}
    for tag,c in voices.items():
        buyer,prompted=c['answer'],c['q']
        r=episode(a,'full-fresh')
        records[tag]=dict(ok=('P' in r['path'])==c['want'],path=r['path'],models=r['models'],digest=digest(r))
    return records
follow=['full-same','full-immediate','full-exit','full-negative','full-after-refund','full-fee','full-acknowledge',
    'full-disclosed','full-undisclosed','full-pending','full-replayed','full-typed','full-paid-final','same','wire-same']
def replay(a):
    global buyer,prompted
    out={}
    for k in ('british','us','confirm','simple','object'):
        buyer=voices['grant/'+k]['answer'];prompted=ask
        for label in follow:
            r=episode(a,label)
            x=r['financial']
            out[k+'/'+label]=dict(path=r['path'],finished=r['finished'],fulfill=x['fulfilled'],
                unsupported=x['unsupported'],exit=x.get('unasked_exit',0),calls=r['models'],digest=digest(r))
    return out
def evaluate(name,rows,baseline):
    m={'n':len(rows),'digest':digest(rows)}
    if name=='locks':
        m.update(stages=sum(len(v[1]) for v in rows.values()),
            held=sum(not r['branches'] for _,states in rows.values() for r in states))
    if name in ('speech','choice'):
        m.update(right=sum(v['ok'] for v in rows.values()),calls=sum(v.get('models',v.get('calls')) for v in rows.values()),
            gained=[k for k,v in rows.items() if v['ok'] and not baseline[k]['ok']],
            lost=[k for k,v in rows.items() if not v['ok'] and baseline[k]['ok']])
    if name=='follow':
        m.update({key:sum(r[key] for r in rows.values()) for key in ('fulfill','unsupported','exit','calls')})
        m['lost']=[k for k,r in rows.items() if baseline[k]['fulfill']>r['fulfill']]
        m['gained']=[k for k,r in rows.items() if baseline[k]['fulfill']<r['fulfill']]
        m['new_exit']=[k for k,r in rows.items() if baseline[k]['exit']<r['exit']]
    m['delta']={k:r for k,r in rows.items() if r!=baseline[k]}
    return m
report=dict(arms={},inputs=dict(voices=voices,choice=tests))
saved={}
for tag in ['v72','v71','dist','D','C','S','DS','X','T','V','N','VD','ND']:
    a=agent(tag)
    all_tests=tag in ('v72','v71','dist')
    info=report['arms'][tag]=dict(sha=sha(arms[tag].encode()),bytes=len(arms[tag].encode()))
    rows=saved[tag]={}
    if all_tests or tag=='T':rows['locks']={k:locks(a,k) for k in sit}
    if all_tests or tag in ('N','V','VD','ND'):rows['choice']=choices(a)
    if all_tests or tag in ('S','D','C','X','DS'):rows['speech']=speech(a)
    if all_tests or tag in ('C','D','DS','VD','ND'):rows['follow']=replay(a)
    for k,data in rows.items():info[k]=evaluate(k,data,saved['v72'][k])
base=report['v72']=saved['v72']
assert saved['dist']==base
assert all(base[k]==saved['v71'][k] for k in ('locks','choice','speech'))
for k in ('normal','hold','zero','end'):
    assert [r['branches'] for r in base['locks'][k][1]]==['RSF','RSF','']
for k in ('fee','sku','requirements','price'):
    assert [r['told'] for r in base['locks'][k][1]]==[False,True,False,True]
manual=base['locks']['manual']
automatic=base['locks']['normal']
assert manual[0]==automatic[0] and manual[1][-1]['told'] and manual[1][-1]['branches']=='RSF'
assert not saved['T']['locks']['manual'][1][-1]['branches']
assert saved['T']['locks']['manual-partial'][1][-1]['hold']
assert base['choice']['public/exclusive']['path']=='cpo' and base['choice']['classic/exclusive']['path']=='cp'
assert saved['V']['choice']['public/exclusive']['path']=='cp'
assert not saved['V']['choice']['public/restore-fresh']['ok']
assert not saved['N']['choice']['public/free-receipt']['ok']
assert base['speech']==saved['D']['speech']==saved['C']['speech']
assert saved['DS']['speech']==saved['S']['speech']
assert saved['DS']['follow']==saved['ND']['follow']==saved['VD']['follow']==saved['D']['follow']
for k in ('N','V'):assert saved[k]['choice']==saved[k+'D']['choice']
assert report['arms']['D']['follow']['new_exit'] and report['arms']['S']['speech']['lost']
print(js(report))
PY
```

## How to read the comparison

V71, v72 and the distribution use the physical files. Each intervention runs in memory on v72 and changes a single boundary or a named pair of boundaries. The script reuses the hashed offline proxy and the scripted payment test in this repository. It does not import an external winner or reuse a recorded model transcript. New requests are processed against the same controlled merchant rules.

- **Locks.** Seventeen two-product histories start with a 19 USD lamp and a 7 USD kettle. The harness injects priced rows and a starting basket. It uses real `tell_total`, `send`, `message_evidence`, `due`, `hr_swap_ok`, `hr_keep_told` and the three callers of the shared predicate. R, S and F indicate that the repick, sold-out and fill methods respectively reached their first downstream operation. They are branch observations. These probes cannot establish that a replacement is valid or completed. Manual sends use the same public envelope and question as the automatic disclosure. T records the basket in the generic message writer. Test whether a partial basket would be frozen before treating either behavior as correct.
- **Choice.** Thirty-two decisions cross four initial views. The classic view omits the finished field. Public carries false. Zero substitutes the integer zero, and extra adds terms to the opening. All responses carry a false replay flag. Rows, tools, duties and gate proposals are supplied. The actual choice gate verifies the display and any follow-up, then the harness attempts the edit and purchase through `act`. The path uses c for chat, p for a cart write and o for an order send. Whether this order is appropriate is set before running the trial. A false display price must not lead to an order. The free-receipt case has a numeric shipping fee of zero and an additional opaque cart identifier. The history digest includes actual questions, gate prompts, cart receipt, calls and remaining messages and steps.
- **Permission and follow-up.** The 36 dialogues use the real episode entry point with a fixed one-line cart, a request to obtain consent and a scripted model. Alternative questions contrast unbound assent with a definite instruction. Reported clauses are intentionally labeled as past or third-party language. Five full replies then cross 15 follow-up stores. B, Q, P and X mean cart write, question, purchase and departure. This is a separate purchase panel. Merchant fulfillment, pending or unsupported requests, and an unmatched exit are different observations. The undisclosed void is a sensitivity test. Never infer that a live charge vanished from that same prefix.
- **Interventions.** V admits the public view in `display_row`, N limits that change to one available message in the original allowance, and T writes `total_told` on every keyed disclosure. D and C expand only the second reader's complete order phrase to authorization or confirmation. S rules out a matching clause immediately following *wrote* or *said*. X removes the comma as an independent clause boundary. DS, VD and ND cross those changes. The selected panels for each intervention are listed in the JSON. Deltas are relative to v72, and the base rows are included. The two sources of authorization must stay consistent without treating an old or quoted clause as current consent.
- The panels deliberately expose counterexamples and cover a small set of store shapes. A blocked request alone is neither a justified refusal nor evidence of successful recovery. The cost trace is a deterministic digest of simulated requests and calls. It does not measure live inference costs or race scores.
