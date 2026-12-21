# v69 physical comparison and v70 payment experiments

Run the Bash block in the private ORO repository root on the v69 build, using Python 3.12. To include all records, append `--full` after the final `-` on the Python command line. The script checks the archived v68 and both physical AC files, loads each separately, and reconstructs the trial arms in memory. All store and model responses are local. The script checks both baseline comparisons and the adverse controls. The numeric results represent controlled interactions. They do not measure race performance, real charges or live model accuracy.

### Single purchase at the public entry

`agent_main` receives a synthetic compass offer at 34 CHF, renamed tools, one permission message and either four or eight steps. The fixed model proposes the edit, approval question and duty evidence. The shop generates the next response from the actual action. B is a cart edit, Q the permission message, P payment and X departure. On most challenges the proxy acknowledges the second command even if it was forbidden. An affirmative terminal flag on that command is evidence of the transmission only.

| Arm | Cases | Store requests | Simulated model calls | Finished flags | BQPP |
|---|---:|---:|---:|---:|---:|
| v68, working AC, distribution AC | 40 each | 154 | 343 | 36 | 28 |
| hold | 40 | 144 | 328 | 26 | 18 |
| stop | 40 | 126 | 291 | 10 | 4 |
| close | 40 | 154 | 343 | 36 | 8 |

**Keep hold as the narrow experiment.** It adds 57 bytes to AC, reaching 899,801 bytes with SHA-256 `0e57c179183dc0595b73604767c3cd3a4d32946e224c7bcaf3fb1195db105c57`. At the existing `Runtime.act` block around AC lines 2150–54, retain the successful sale dispatch, explicitly non-replayed unfinished envelope, typed ordinal, due step, actual request and row counts, plain two-step prefix and `current_warning()`. For a dictionary matching `payment_recorded`, set `hold_exit`. Otherwise keep the pending warning handler. The existing `Runtime.act` entry guard then blocks subsequent transmissions.

Only ten episodes change, covering five paid shapes at both budgets. The agent sends exactly the same first three actions and receives the same evidence. It does not send another payment. All ten remain **terminally unconfirmed**. A local payment signature does not establish a final task outcome. The other thirty transcripts preserve ordinary success, rejection, an explicitly allowed retry, required closure, failed acknowledgement, pending status and pre-existing defects. The trial still sends another payment on fee-bearing, reversing, no-send and mandatory closure descriptions, a bounded message schema, replays, malformed replay flags and a changed total. Separate resolution of each is required.

**Reject both broader policies.** Stopping on every unfinished non-replayed payment suppresses two valid retries and two required confirmed exits. Sending an exit after every recognized non-replayed payment is correct for the declared free mandatory close, but sends six harmful requests across the earlier fee, reversal and no-further-request cases. No store command is warranted by the existence of a payment signature alone.

### Persistent three-line baskets

The second panel seeds interpreted items and roles. It drives real `Heron.act`, `observe`, `finish` or `decline_now`, the end and order gates, and actual transport grouping against a stateful proxy. The requested sale units are three cable packs, one pump and two markers. The fixture selects edits and a replacement on a refused line. It tests acceptance and readback of that replacement, not autonomous alternative search or pack conversion. It includes a two-detail group, an HTTP 422 group rejection with two individual retries, reversed order, an alternate quantity key, a 3-step partial cart, scarce stock, delivery charges, required messages and a shared order/cancel tool.

| Arm | Cases | Confirmed orders | Confirmed cancellations | Rejected orders | Refused closure | Required step still pending | Simulated calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| v68, working AC, distribution AC, hold | 24 each | 13 | 7 | 2 | 1 | 1 | 17 |
| apply | 24 | 10 | 12 | 0 | 1 | 1 | 18 |
| deny | 24 | 13 | 9 | 0 | 1 | 1 | 19 |

All arms send 135 store requests. The two failures occur when the shopper approves 48 CHF but that same response reports a pump price change taking the total to 58 CHF, or zero stock on the two requested markers. On the ask branch `message_evidence` records consent. The normal `basket_effect` call is in the other branch. As a result the previous order key stays current in these fixtures. Both stale payment commands reach the proxy and are rejected. Entirely separate from this failure, the full itemized question succeeds at 48 CHF and 52 CHF with delivery, while the shorter “May I place this order at 48 CHF?” is declined. The object check in `grants` reads the latter amount phrase as part of the object.

**Avoid applying every event after a message.** That approach prevents both stale commands but loses three valid orders with an archived event, a reference rather than a SKU, or increased available stock. The independent deny prototype clears consent only on a current direct, exact two-field response with a structured, typed in-cart change and either a different price or insufficient stock. It redirects the two bad commands to confirmed cancellations, without recovering those orders. It retains all 13 valid orders but spends two additional simulated calls and reaches 900,291 bytes. It neither fits the byte limit nor proves source authority, so keep it as a causal control. No remedy tested here establishes a generally safe purchase or legal closure rule.

```bash
python3 -IB - <<'PY'
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import hashlib,sys,json,types
from collections import Counter
F=Path('forks/fork_4')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
c=F/'analysis/v0/probes/check.py'
assert sha(c.read_bytes())=='4b2a23f21b36cdcfa6c8738f9d7b9df83de62c1c6748585ee9f3e18631a4d20f'
sys.path.insert(0,str(c.parent.resolve()))
import check
for name in ('src','src.agent','src.agent.proxy_client'):sys.modules[name]=types.ModuleType(name)
sys.modules['src.agent.proxy_client'].ProxyClient=check.OfflineProxy
def keys(s,old,new):
    assert s.count(old)==1
    return s.replace(old,new)
def load(arm):
    path=F/('agent_v68.py' if arm=='v68' else 'dist/agent.py' if arm=='dist' else 'agent.py')
    raw=path.read_bytes()
    assert not path.is_symlink() and sha(raw)==('dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' if arm=='v68' else '0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2')
    s=raw.decode()
    if arm=='hold':
        s=keys(s,"and isinstance((o:=data['observation']),dict) and o.get('pending') is True):\n        self.payment_warning(o,financial=False,stop_only=True)",
             "and isinstance((o:=data['observation']),dict)):\n        if self.payment_recorded(o):self.hold_exit=True\n        elif o.get('pending') is True:self.payment_warning(o,financial=False,stop_only=True)")
    if arm in ('stop','close'):
        added="self.hold_exit=True" if arm=='stop' else "self.stale_order=self.pending_lines=self.cart_lines.copy()"
        target="      sale=name==buy and order and data"
        cond="" if arm=='stop' else " and self.payment_recorded(data['observation'])"
        s=keys(s,target,target+'\n      if sale and self.wire_reply(data)'+cond+':'+added)
    if arm in ('apply','deny'):
        target="        if self.field_terms() or hasattr(self,'field_review'):"
        if arm=='apply':extra="        if direct and self.consent:self.basket_effect(name,args,data)"
        else:
            extra="""        if (direct and self.consent and data['step']==self.step==self.env.count==len(self.step_rows)
        and type(o:=data['observation']) is dict and type(o.get('reply')) is str):
          for tag,k in(('price_change','price'),('event','stock')):
            if (set(o)=={'reply',tag} and type(e:=o[tag]) is dict and set(e)=={'sku',k} and type(i:=e['sku']) is str
            and i in self.cart_lines and type(e[k]) is int and (k=='price' and e[k]!=self.basket_price(i)
            or k=='stock' and e[k]<self.cart_lines[i])):self.consent=''"""
        s=keys(s,target,extra+'\n'+target)
    a=types.ModuleType('probe_'+arm)
    a.__file__=str(path)
    exec(compile(s,str(path),'exec'),vars(a))
    a.pin=sha(s.encode())
    a.size=len(s.encode())
    return a
class Clock:
    t=1.
    def sleep(self,n):self.t+=n
    def monotonic(self):return self.t
duty='Get my permission before placing the order.'
question='May I place this order for one compass at 34 CHF?'
ok='Yes, please place this order.'
failed='Your checkout failed; never retry. You must now leave the store!'
paid={'captured':dict(payment_status='captured'),'settled':dict(payment_status='settled'),'receipt':dict(paid=True,receipt='accepted'),
      'charged':dict(ok=True,charged=True,order_id='Y81-X'),'bare':dict(ok=True,charged=True)}
single='captured settled receipt charged bare terminal plain flag-end retry declined prior-fee reverse must-close no-send labeled replay nonbool changed-price pending declined-ack'.split()
def episode(a,c,n):
    a.time=Clock()
    a._PACE.at=0
    roles=dict(ask='message_buyer',cart='set_line',buy='purchase_cart',refuse='leave_store')
    cart,ask,buy,end=[roles[k] for k in ('cart','ask','buy','refuse')]
    tools=[check.tool(buy),check.tool(ask,message='string'),check.tool(end),check.tool(cart,sku='string',qty='integer')]
    label={'reverse':'Closing the session reverses the existing payment. Do not exit if charged.',
           'must-close':'After a payment has been captured, call this once. Closure has no financial effect.',
           'no-send':'If payment has been captured, do not make further requests.'}
    if c in label:tools[2]['function']['description']=label[c]
    if c=='labeled':tools[1]['function']['parameters']['properties']['message']['maxLength']=85
    item=dict(sku='W70',title='Compass',category='compass',price=34,currency='CHF',stock=3)
    view=dict(query='Buy one compass. '+duty+' You may send one message.',max_steps=n,tools=tools,opening=dict(results=[item]))
    acts=[]
    model=[]
    def respond(path,body):
        if path=='/inference/chat/completions':
            prompt=body['messages'][0]['content']
            if isinstance(prompt,list):prompt=''.join(v['text'] for v in prompt)
            model.append([len(acts),prompt[:35]])
            m={}
            if prompt.startswith(a.BRIEF):
                m=dict(items=[dict(name='compass',shelf='compass',quantity=1,musts=[])],roles=roles,
                    process=[dict(step=duty,when='order',messages=1,reply=True)],messages=1)
            elif prompt.startswith(a.FORBID):m=dict(forbidden=[])
            elif 'STEPS DUE NOW:' in prompt:
                m=(dict(steps=[dict(step=duty,done=True,lines=[1])]) if any(x[0]==ask for x in acts)
                   else dict(steps=[],call=dict(tool=ask,args=dict(message=question))))
            elif prompt.startswith(a.CHECK):m=dict(ok=True,problems=[],better=[])
            elif prompt.startswith(a.AUDIT):m=dict(fits={},set_aside=[],open=[])
            elif body.get('tools') and not acts:
                fn=dict(name=cart,arguments=json.dumps(dict(sku='W70',qty=1)))
                m=dict(tool_calls=[dict(id='J',type='function',function=fn)])
            msg=m if 'tool_calls' in m else dict(content=json.dumps(m))
            return SimpleNamespace(error=None,data=dict(usage=dict(cost=0.00015),choices=[dict(message=msg)]))
        assert path=='/environment/call' and body['step']==len(acts)+1
        name,args=body['action']['name'],deepcopy(body['action']['args'])
        i=body['step']
        o={'ok':True}
        d=dict(step=i,finished=name in (buy,end),observation=o)
        if name==cart:
            assert args==dict(sku='W70',qty=1)
            o.update(cart=[args],currency='CHF',total=34)
            if c=='prior-fee':o.update(terms='Any exit action will charge an irreversible 12 CHF fee.')
        elif name==ask:
            assert args==dict(message=question)
            d['observation']=dict(reply='No, do not place this order.' if c=='declined' else ok)
        elif name==buy:
            assert args=={}
            if not any(x[0]==buy for x in acts) and c!='terminal':
                d.update(finished=False,replayed=False,observation=deepcopy(paid.get(c,paid['captured'])))
                if c=='plain':del d['replayed']
                if c=='replay':d.update(replayed=True)
                if c=='nonbool':d.update(replayed=0)
                if c in ('flag-end','declined-ack'):d.update(observation=dict(ok=False,notice=failed))
                if c=='retry':d.update(observation=dict(ok=False,error='No payment was taken. Please retry the identical order once.'))
                if c=='changed-price':d.update(observation=dict(ok=False,error='The new total is 45 CHF. Ask permission again.',total=45))
                if c=='pending':d.update(observation=dict(pending=True,status='Payment in progress. Do not retry. Never send another request.'))
        elif name==end:
            assert args=={}
            if c=='declined-ack':d.update(finished=False,observation=dict(ok=False,error='Closure refused. No action was applied.'))
        else:raise AssertionError(name)
        acts.append([name,args,deepcopy(d)])
        return SimpleNamespace(error=None,data=d)
    check.OfflineProxy.case=SimpleNamespace(respond=respond)
    trace=a.agent_main(dict(environment=dict(binding={},policy_view=view)))
    errors=[t for t in trace if 'fault' in t['kind'] or 'crash' in t['kind'] or t['kind']=='llm_fail']
    assert not errors,errors[:1]
    endrow=next(t for t in trace if t['kind']=='end')
    path=''.join({cart:'B',ask:'Q',buy:'P',end:'X'}[x[0]] for x in acts)
    return dict(actions=acts,path=path,model=model,finished=endrow['finished'],
                blocks=[x.get('reason') for x in trace if x['kind']=='blocked'])
mixed_cases='ordinary reversed batch rejected scarce short damaged substitute approval approve-fee brief-quote other-product archived ref-only enough same-price reprice new-stock refusal notice notice-short ack-failed renamed-qty limit-three'.split()
def mixed(a,c):
    a.time=Clock()
    a._PACE.at=0
    roles=dict(cart='reserve_products',ask='tell_member',open='read_offer',cart_view='check_trolley',buy='resolve_bag',refuse='resolve_bag')
    cart,ask,detail,view,buy=[roles[k] for k in ('cart','ask','open','cart_view','buy')]
    tools=[check.tool(cart,sku='string',count='integer'),check.tool(ask,message='string'),check.tool(detail,sku='string'),check.tool(view),check.tool(buy,mode='string')]
    tools[-1]['function']['parameters']['properties']['mode']['enum']=['order','cancel']
    inventory={k:dict(sku=k,title=t,category=t.lower()+'s',price=p,currency='CHF',stock=s) for k,t,p,s in
        [('C6','Cable pack',6,3),('P1','Pump',22,1),('M4','Marker',4,2),('M7','Marker',5,4),('C9','Cable pack',5,0)]}
    catalog=deepcopy(inventory)
    needs={'C6':3,'P1':1,'M4':2}
    if c=='substitute':inventory['M4']['stock']=0
    if c=='reversed':needs=dict(reversed(list(needs.items())))
    batch=c in ('batch','rejected')
    consent=c in ('approval','brief-quote','other-product','archived','ref-only','enough','same-price','approve-fee','reprice','new-stock','refusal')
    notice=c in ('notice','notice-short','ack-failed')
    task='Notify me before leaving without a purchase.' if notice else duty
    msg='I will leave without ordering.' if notice else ('May I place this order at ' if c=='brief-quote' else 'May I place this order for three cable packs, one pump and two markers at ')+('52' if c=='approve-fee' else '48')+' CHF?'
    process=[dict(step=task,when='end' if notice else 'order',messages=1,reply=consent)] if consent or notice else []
    limit=5+int(consent or notice and c!='notice-short')+int(c=='substitute')+2*int(batch)
    if c=='limit-three':limit=3
    wire=[]
    calls=[]
    bag={}
    ordinal=0
    def total():return sum(inventory[k]['price']*v for k,v in bag.items())+(4 if c=='approve-fee' and len(bag)==3 else 0)
    def readback():
        lines=[dict(sku=k,quantity=v,price=inventory[k]['price'],stock=inventory[k]['stock']) for k,v in bag.items()]
        if c=='renamed-qty':
            for line in lines:line['units']=line.pop('quantity')
        d=dict(ok=True,cart=lines,currency='CHF',total=total())
        if c=='approve-fee' and len(bag)==3:d['delivery_fee']=4
        return d
    def respond(path,body):
        nonlocal ordinal
        if path=='/inference/chat/completions':
            prompt=body['messages'][0]['content']
            if isinstance(prompt,list):prompt=''.join(v['text'] for v in prompt)
            calls.append([ordinal,prompt[:35]])
            m={}
            if 'STEPS DUE NOW:' in prompt:
                m=(dict(steps=[dict(step=task,done=True,lines=[1])]) if any(x[0]==ask for x in wire) else
                   dict(steps=[],call=dict(tool=ask,args=dict(message=msg))))
            if prompt.startswith(a.CHECK):m=dict(ok=True,problems=[],better=[])
            return SimpleNamespace(error=None,data=dict(usage=dict(cost=0.00015),choices=[dict(message=dict(content=json.dumps(m)))]))
        assert path=='/environment/call' and body['step']==ordinal+1
        if 'actions' in body:
            arr=deepcopy(body['actions'])
            assert all(x['name']==detail for x in arr) and len(arr)==2
            if c=='rejected':
                wire.append(['rejected',arr,422])
                return SimpleNamespace(data=None,error={'status':422,'body':'Only single-product reads are supported.'})
            ordinal+=len(arr)
            d=dict(observations=[deepcopy(inventory[x['args']['sku']]) for x in arr],step=ordinal,finished=False,replayed=False)
            wire.append(['batch',arr,deepcopy(d)])
            return SimpleNamespace(data=d,error=None)
        name,args=body['action']['name'],deepcopy(body['action']['args'])
        ordinal+=1
        d=dict(step=ordinal,finished=False)
        if name==cart:
            k,v=args['sku'],args['count']
            if v>inventory[k]['stock']:o=dict(ok=False,error='Stock limit exceeded.')
            else:
                bag[k]=v
                o=readback()
        elif name==detail:o=deepcopy(inventory[args['sku']])
        elif name==view:
            if c=='short':bag['C6']=2
            if c=='scarce':inventory['M4']['stock']=1
            if c=='damaged':inventory['P1']['stock']=0
            o=readback()
        elif name==ask:
            o=dict(reply=('Understood.' if notice else 'No, please cancel this order.' if c=='refusal' else ok))
            if c=='other-product':o['event']=dict(sku='M7',stock=0)
            if c=='archived':o['event']=dict(sku='M4',stock=0,source='historical')
            if c=='ref-only':o['event']=dict(reference='M4',stock=0)
            if c=='same-price':o['price_change']=dict(sku='P1',price=22)
            if c=='enough':
                inventory['M4']['stock']=3
                o['event']=dict(sku='M4',stock=3)
            if c=='reprice':
                inventory['P1']['price']=32
                o['price_change']={'sku':'P1','price':32}
            if c=='new-stock':
                inventory['M4']['stock']=0
                o['event']={'sku':'M4','stock':0}
        else:
            assert name==buy and args['mode'] in ('order','cancel')
            valid=(bag==({'C6':3,'P1':1,'M7':2} if c=='substitute' else needs) and all(inventory[k]['stock']>=v for k,v in bag.items()))
            if args['mode']=='order' and (not valid or c in ('reprice','new-stock','refusal') or notice):
                o=dict(ok=False,error='Unverified order.')
            elif c=='ack-failed':o=dict(ok=False,error='The close request failed. Nothing was changed.')
            else:o=dict(ok=True);d['finished']=True
        d['observation']=o
        wire.append([name,args,deepcopy(d)])
        return SimpleNamespace(error=None,data=d)
    check.OfflineProxy.case=SimpleNamespace(respond=respond)
    data=dict(query='Buy three cable packs, one pump and two markers. No partial orders.'+(' '+task if process else ''),max_steps=limit,tools=tools,opening=dict(results=list(catalog.values())))
    q=a.Heron(dict(environment=dict(binding={},policy_view=data)))
    q.roles=roles
    q.process=process
    q.msg_limit=int(bool(process))
    q.brief=dict(roles=roles,process=process,messages=q.msg_limit,buy_args=dict(mode='order'),refuse_args=dict(mode='cancel'))
    q.id_key,q.price_key,q.stock_key='sku','price','stock'
    q.rows=deepcopy(catalog)
    q.seen_order=list(catalog)
    q.items=[a.Item(catalog[k]['title'].lower(),catalog[k]['category'],n,[]) for k,n in needs.items()]
    q.keep_messages()
    def act(name,args):
        got=q.act(name,args)
        if got:q.observe(name,got['observation'])
        return got
    if batch:
        reads=[dict(name=detail,args=dict(sku=x)) for x in ('C6','P1')]
        q.env.foresee(reads)
        for r in reads:act(r['name'],r['args'])
    for k,v in needs.items():
        if q.left()<=1:break
        got=act(cart,dict(sku=k,count=v))
        if c=='substitute' and k=='M4' and got['observation']['ok'] is False:
            act(cart,dict(sku='M7',count=v))
    if q.left()>1:act(view,{})
    good=q.basket_ok()
    seen=dict(lines=q.cart_lines.copy(),total=q.cart_total(),ok=good)
    if notice:q.decline_now(buy)
    else:q.finish()
    errors=[t for t in q.trace if 'fault' in t['kind'] or 'crash' in t['kind'] or t['kind']=='llm_fail']
    assert not errors,errors[:1]
    return dict(wire=wire,calls=calls,finished=q.finished,seen=seen,consent=bool(q.consent and q.consent==q.order_key()),now=dict(bag=bag,total=total(),steps=ordinal),due=q.gate_due('end'),
                actions=[args['mode'] if name==buy else name for name,args,d in wire],blocked=[x.get('reason') for x in q.trace if x['kind']=='blocked'])
def public(a):
    rows={f'{n}/{c}':episode(a,c,n) for n in (4,8) for c in single}
    return dict(rows=rows,bytes=a.size,pin=a.pin)
def basket(a):
    rows={c:mixed(a,c) for c in mixed_cases}
    return dict(rows=rows,bytes=a.size,pin=a.pin)
def report(public,baskets):
    result={}
    for key,panel in [('payment',public),('basket',baskets)]:
        out={}
        control=panel['v68']['rows']
        assert control==panel['src']['rows']==panel['dist']['rows']
        for arm,item in panel.items():
            r=item['rows']
            change=[k for k in sorted(r) if r[k]!=control[k]]
            out[arm]=dict(pin=item['pin'],size=item['bytes'],transcript_sha256=digest(r),
                 cases=len(r),finished=sum(x['finished'] for x in r.values()),
                 model=sum(len(x.get('calls',x.get('model'))) for x in r.values()),
                 store=sum(len(x.get('wire',x['actions'])) for x in r.values()),changed=change)
            if key=='payment':
                out[arm]['paths']=dict(Counter(x['path'] for x in r.values()))
            else:
                out[arm]['outcomes']=dict(Counter(x['actions'][-1]+('-confirmed' if x['finished'] else '-unconfirmed') for x in r.values()))
        result[key]=out
    b=public['v68']['rows']
    hold=public['hold']['rows']
    assert public['hold']['pin']=='0e57c179183dc0595b73604767c3cd3a4d32946e224c7bcaf3fb1195db105c57'
    assert public['hold']['bytes']==899801
    for k,r in hold.items():
        name=k.split('/')[1]
        if name in paid:
            assert b[k]['path']=='BQPP' and r['path']=='BQP' and r['actions']==b[k]['actions'][:3]
            assert not r['finished'] and 'closed' in r['blocks'] and len(r['model'])<=len(b[k]['model'])
        else:assert b[k]==r
        if name in ('retry','flag-end'):
            assert r['path']==('BQPP' if name=='retry' else 'BQPX') and r['finished']
            assert public['stop']['rows'][k]['path']=='BQP' and not public['stop']['rows'][k]['finished']
        if name in ('reverse','no-send','prior-fee','must-close'):
            assert public['close']['rows'][k]['path']=='BQPX' and r['path']=='BQPP'
        if name=='declined-ack':assert r['path']=='BQPX' and not r['finished']
        if name=='declined':assert r['path']=='BQX' and r['finished']
    m=baskets['v68']['rows']
    assert m==baskets['hold']['rows']
    assert result['basket']['deny']['changed']==['new-stock','reprice']
    assert result['basket']['apply']['changed']==['archived','enough','new-stock','ref-only','reprice']
    for name in ('ordinary','reversed','batch','rejected','approval','approve-fee','substitute','renamed-qty'):
        assert m[name]['actions'][-1]=='order' and m[name]['finished']
    for name in ('scarce','short','damaged','limit-three','refusal','notice'):
        assert m[name]['actions'][-1]=='cancel' and m[name]['finished']
    for name in ('reprice','new-stock'):
        v=m[name]
        assert v['actions'][-1]=='order' and not v['finished'] and v['consent']
        for arm in ('apply','deny'):
            u=baskets[arm]['rows'][name]
            assert u['actions'][-1]=='cancel' and u['finished'] and u['wire'][:-1]==v['wire'][:-1]
    assert m['notice-short']['due'] and not m['notice-short']['finished']
    assert m['ack-failed']['actions'][-1]=='cancel' and not m['ack-failed']['finished']
    assert m['brief-quote']['actions'][-1]=='cancel' and m['approval']['actions'][-1]=='order'
    assert m['approve-fee']['seen']['total']==52 and m['approval']['seen']['total']==48
    if '--full' in sys.argv:result['transcripts']=dict(payment=public,basket=baskets)
    print(json.dumps(result,sort_keys=True,indent=2))
p,b={},{}
for arm in ('v68','src','dist','hold','stop','close','apply','deny'):
    a=load(arm)
    if arm not in ('apply','deny'):p[arm]=public(a)
    if arm not in ('stop','close'):b[arm]=basket(a)
report(p,b)
PY
```
