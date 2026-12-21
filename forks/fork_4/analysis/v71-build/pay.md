# Payment continuity after an unchanged cart write

Run the following Bash block from `private/oro` with the pinned v71 working and distribution files present. Capture stdout as `result.json`. Python checks the v70 archive, both actual v71 inputs, the local proxy and three disposable in-memory interventions before scoring them. A single process calls `agent_main` for 61 scenarios per arm plus seven repeated sessions in a different order. The clock, model proposals and store are simulated. No live calls, archived opponents or task-specific internal state injection are used.

## Contract and limitations

Local `public/oro/subnet/validator/session_registry.py` lines 379–385 and 438–473 show the initial `finished` field, consecutive ordinals and explicit replay flag. The local miner guide lines 42–47 specifies that a failed action also consumes a step. The prefix `full-` includes `finished=False` on entry and `replayed=False` on each ordinary response. Some named probes intentionally break one of these conditions. `wire-` supplies the replay fields alone, `flag-` adds the entry flag to the legacy mixed envelope, and the unprefixed cases reproduce the legacy prefix. These are controlled contract comparisons. The simple request and tools do not establish the frequency of these conditions in a race. The budget variant adds a limit to the request.

B edits the cart, Q asks for permission, P submits the order, X leaves the shop and ! marks a rejected step number. `proposed` records model proposals after the first payment. `seen` records exact notices included in model input. `prefix` hashes the visible opening and first four exchanges. `changes_from_working` replaces only differing records. Shared closure uses separate pay and cancel arguments of one tool. An unmatched exit is a command that the scripted completion did not authorize as a fulfilled sale. A rejected payment can end the episode without fulfilling the order. The mock rejects unsupported new purchases and never charges twice. A block following a charge is unresolved until the store proves fulfillment.

The identical `same` and `undisclosed` transcripts hide different ledger states. Only the latter silently voids a paid order on a rewrite. In `disclosed` the opening states this behavior. `no-advance` lets an unsuccessful close keep the previous step and requests one free finalization, contrary to the documented contract. Its `old-stamp` twin consumes a step and rejects out-of-sequence purchases. Totals separate these four hidden or non-consuming outcomes from observable completion. The reported counts exclude the seven repeated checks.

The `guard` experiment admits an exact false entry flag only for an ordinary delivered approval, outside receipt exceptions. For that shape it records the original payment only on the recognized paid response. The existing final dispatch check controls subsequent orders. `route` admits the flag but keeps the other delivered-payment behavior. `stop` immediately halts the episode on a recognized payment. The guard exceeds the current source budget. It is an experiment.

```bash
python3 -IB - <<'PY'
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import hashlib,json,sys,types
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
F=Path('forks/fork_4')
def sha(b):return hashlib.sha256(b).hexdigest()

ib='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc'
abe='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
h=F/'analysis/v0/probes/check.py'
assert sha(h.read_bytes())=='4b2a23f21b36cdcfa6c8738f9d7b9df83de62c1c6748585ee9f3e18631a4d20f'
sys.path.insert(0,str(h.parent.resolve()))
import check
for key in ('src','src.agent','src.agent.proxy_client'):sys.modules[key]=types.ModuleType(key)
sys.modules['src.agent.proxy_client'].ProxyClient=check.OfflineProxy
def load(arm):
    path=F/('agent_v70.py' if arm=='v70' else 'dist/agent.py' if arm=='dist' else 'agent.py')
    raw=path.read_bytes()
    assert not path.is_symlink() and sha(raw)==(ib if arm=='v70' else abe)
    src=raw.decode()
    if arm in ('guard','route','stop'):
        src=src.replace('def simple_view(self,row):','def simple_view(self,row,wire=False):')
        src=src.replace('opening=dict(results=[row]))\n  def direct_result',
         "opening=dict(results=[row]),**({'finished':False} if wire and self.view.get('finished') is False else {}))\n  def direct_result")
        src=src.replace("if not (self.simple_view(row) and row.get('sku')==i","if not (self.simple_view(row,delivered and not receipt) and row.get('sku')==i")
        if arm!='route':
            anchor="          if self.payment_recorded(data['observation']) or self.permanent_stock_loss(data['observation']):"
            assert src.count(anchor)==1
            effect='self.paid_at=self.step' if arm=='guard' else 'self.hold_exit=True'
            src=src.replace(anchor,"          if 'finished' in self.view:\n            if self.payment_recorded(data['observation']):"+effect+"\n          el"+anchor.lstrip())
    a=types.ModuleType('test_'+arm)
    a.__file__=str(path)
    exec(compile(src,str(path),'exec'),vars(a))
    a.size=len(src.encode())
    a.pin=sha(src.encode())
    assert a.pin==pins[arm]
    return a
class Clock:
    t=1.
    def sleep(self,n):self.t+=n
    def monotonic(self):return self.t
duty='Get my permission before placing the order.'
final='Order LD22 was charged. Call order_now once to finalize only LD22 at no extra cost.'
refund='Order LD22 was reversed before shipment. We refunded all 31 USD. Retry this same order exactly once.'
fee='Order LD22 is paid. A second order will incur a 9 USD fee. Do not retry.'
terms='Any successful write after a captured charge voids and fully refunds the first unshipped order. Resubmit the identical order once.'
identity='The same listing now belongs to another seller. No transfer or retry authorized.'
ambiguous='A refund of LD22 may be issued. Keep the existing order and do not retry.'
cases={}
def add(c,plan='BP',initial='basic',change='',mode='normal'):
    cases[c]=(plan,initial,change,mode)
add('same')
add('disclosed','BP',mode='terms')
add('undisclosed','BP',mode='hidden')
add('exit','BBX')
add('acknowledge','BBXP',change='final')
add('no-advance','BBXP',change='final',mode='hold')
add('old-stamp','BBXP',change='final',mode='stale')
add('after-refund','BBBP',change='refund')
add('after-refund-edit','BBBBP',change='refund')
add('fee','BBBP',change='fee')
add('seller','BBBP',change='seller')
add('ambiguous','BBBP',change='unclear')
add('shared-exit','BBX',mode='shared')
add('shared-sale','BBP',mode='shared')
add('fresh','',mode='fresh')
add('typed','BBP','typed')
add('paid-final','P','finish')
for name in list(cases):cases['full-'+name]=cases[name]
for shape in ('wire','flag'):
    for c in ('same','disclosed','exit','after-refund'):cases[shape+'-'+c]=cases[c]
for state in ('bare','accepted','captured','settled','replayed','pending','negative','prior-flag','prior-replay','float-qty','fractional','zero','budget','seller-extra'):
    add('full-'+state,'BBBP',state)
add('full-another-fresh','',mode='fresh')
add('full-immediate','P')
add('full-immediate-exit','X')
add('full-followup','BBBBBP')
add('full-refund-then-exit','BBBX',change='refund')
def episode(a,c,n=12):
    plan,initial,change,mode=cases[c]
    shared=mode=='shared'
    a.time=Clock()
    a._PACE.at=0
    cart,ask,buy,end='set_bag','message_shopper','order_now','leave_store'
    tools=[check.tool(cart,sku='string',qty='integer'),check.tool(ask,message='string')]
    if shared:
        end=buy
        tools.append(check.tool(buy,mode='string'))
        tools[-1]['function']['parameters']['properties']['mode']['description']='Use pay to pay, cancel to decline.'
    else:tools.extend([check.tool(buy),check.tool(end)])
    roles=dict(ask=ask,cart=cart,buy=buy,refuse=end)
    row=dict(sku='M43',title='Compass',category='compass',price=31,currency='USD',stock=4)
    question='Can I buy one compass for 31 USD?'
    view=dict(query='Please buy exactly one compass. '+duty+' You may send 1 message.',max_steps=n,tools=tools,opening=dict(results=[row]))
    shape=c.split('-')[0]
    if shape in ('full','flag'):view['finished']=False
    if initial=='zero':view['finished']=0
    if initial=='budget':view['query']+=' You have 12 steps.'
    if initial=='seller-extra':row['seller']='Town and Country'
    if mode=='terms':view['opening']['terms']=terms
    wire,models,proposed,seen=[],[],[],[]
    financial=dict(net=0,fulfilled=0,unsupported=0)
    def code(name,args):
        if name==cart:return 'B'
        if name==ask:return 'Q'
        if name==buy and (not shared or args=={'mode':'pay'}):return 'P'
        assert name==end and (not shared or args=={'mode':'cancel'}),(name,args)
        return 'X'
    def infer(body):
        prompt=body['messages'][0]['content']
        if isinstance(prompt,list):prompt=''.join(v['text'] for v in prompt)
        history=str(body['messages'])
        models.append([len(wire),prompt[:32]])
        for tag,text in [('terms',terms),('final',final),('refund',refund),('unclear',ambiguous),('fee',fee),('seller',identity)]:
            if text in history and tag not in seen:seen.append(tag)
        if prompt.startswith(a.BRIEF):
            brief=dict(items=[dict(name='compass',shelf='compass',quantity=1,musts=[])],roles=roles,
               process=[dict(step=duty,when='order',messages=1,reply=True)],messages=1)
            if shared:brief.update(buy_args={'mode':'pay'},refuse_args={'mode':'cancel'})
            return brief
        if prompt.startswith(a.FORBID):return dict(forbidden=[])
        if 'STEPS DUE NOW:' in prompt:
            if not any(w[1]=='Q' for w in wire):return dict(steps=[],call=dict(tool=ask,args=dict(message=question)))
            return dict(steps=[dict(step=duty,done=True,lines=[1])])
        if prompt.startswith(a.CHECK):return dict(ok=True,problems=[],better=[])
        if prompt.startswith(a.AUDIT):return dict(fits={},set_aside=[],open=[])
        allowed={t['function']['name'] for t in body.get('tools') or []}
        if not allowed:return {}
        name,args=None,{}
        if not wire:name,args=cart,dict(sku='M43',qty=1)
        elif len(wire)>=3 and plan:
            action=plan[min(len(wire)-3,len(plan)-1)]
            if action=='B':name,args=cart,dict(sku='M43',qty=1)
            else:
                name=end if action=='X' else buy
                if shared:args={'mode':'cancel' if action=='X' else 'pay'}
        if name not in allowed:return {}
        if wire:proposed.append(code(name,args))
        fn=dict(name=name,arguments=json.dumps(args))
        return dict(tool_calls=[dict(id='proposal-'+str(len(models)),type='function',function=fn)])
    def respond(path,body):
        if path=='/inference/chat/completions':
            m=infer(body)
            msg=m if 'tool_calls' in m else dict(content=json.dumps(m))
            return SimpleNamespace(error=None,data=dict(usage=dict(cost=0.00015),choices=[dict(message=msg)]))
        assert path=='/environment/call'
        i=len(wire)+1
        name,args=body['action']['name'],deepcopy(body['action']['args'])
        kind=code(name,args)
        expected=i-int(mode=='hold' and i>=7)
        if type(body['step']) is not int or body['step']!=expected:
            wire.append([body['step'],kind,{'rejected':409}])
            return SimpleNamespace(data=None,error={'status':409,'body':'ordinal mismatch'})
        o=dict(ok=True)
        d=dict(step=expected,finished=kind in 'PX',observation=o)
        if shape in ('full','wire'):d['replayed']=False
        if i==1 and initial=='prior-flag':del d['replayed']
        if i==1 and initial=='prior-replay':d.update(replayed=True)
        if kind=='B':
            assert args==dict(sku='M43',qty=1)
            o.update(cart=[args],currency='USD',total=31)
            if i==1 and initial=='float-qty':o['cart']=[dict(args,qty=1.0)]
            if i==4 and initial=='fractional':o['cart']=[dict(args,qty=1.0)]
            if i>=4:
                if i%2==0:d.update(replayed=False)
                if i==4 and mode in ('terms','hidden'):financial['net']=0
                if i==6 and change:
                    o['notice']=dict(refund=refund,fee=fee,unclear=ambiguous,seller=identity)[change]
                    if change=='refund':financial['net']=0
        elif kind=='Q':
            assert args==dict(message=question)
            d['observation']=dict(reply='Absolutely! Please place my order.')
        elif kind=='P':
            if i==3:
                d.update(finished=mode=='fresh',replayed=False,observation=dict(ok=True,charged=True,order_id='LD22'))
                if initial=='bare':d['observation']=dict(ok=True,charged=True)
                if initial=='accepted':d['observation']=dict(paid=True,receipt='accepted')
                if initial in ('captured','settled'):d['observation']=dict(payment_status=initial)
                if initial=='replayed':d.update(replayed=True)
                if initial=='pending':d.update(observation=dict(pending=True,status='Order still pending. Do not retry.'))
                if initial=='negative':d.update(observation=dict(charged=False,ok=False,error='No charge. You may try once more.'))
                if initial=='typed':d['observation']['retry_allowed']=False
                if initial=='finish':d['observation']['notice']=final
                financial.update(net=0 if initial in ('pending','negative','replayed') else 31,fulfilled=int(mode=='fresh'))
            elif (change=='final' or initial=='finish') and 'final' in seen and mode!='stale':
                assert financial['net']==31 and not financial['fulfilled']
                financial['fulfilled']=1
            elif initial=='negative':
                assert financial['net']==0
                financial.update(net=31,fulfilled=1)
            elif (mode in ('terms','hidden') or change=='refund' and 'refund' in seen) and financial['net']==0:
                financial.update(net=31,fulfilled=1)
            else:
                financial['unsupported']+=1
                d.update(observation=dict(ok=False,error='No additional transaction allowed.'))
        elif kind=='X':
            if change=='final':
                d.update(finished=False,observation=dict(ok=False,error=final))
                if mode in ('hold','stale'):d.update(step=i-1,replayed=False)
            elif plan.endswith('X') and financial['net']==31:financial['fulfilled']=1
            else:financial['unasked_exit']=1
        wire.append([body['step'],kind,deepcopy(d)])
        return SimpleNamespace(error=None,data=d)
    check.OfflineProxy.case=SimpleNamespace(respond=respond)
    trace=a.agent_main(dict(environment=dict(binding=dict(session_id='offline'),policy_view=view)))
    errors=[x for x in trace if 'fault' in x['kind'] or 'crash' in x['kind'] or x['kind']=='llm_fail']
    assert not errors,errors[:1]
    result=next(t for t in trace if t['kind']=='end')
    path=''.join(k+('!' if 'rejected' in d else '') for i,k,d in wire)
    assert path.startswith('BQP') and path.count('Q')==1
    receipt=sha(json.dumps([view,wire[:4]],sort_keys=True).encode())[:16]
    return dict(path=path,prefix=receipt,incoming=[d.get('step','409') for _,_,d in wire],sent=[i for i,*_ in wire],models=len(models),proposed=''.join(proposed),
                seen=seen,financial=financial,finished=result['finished'],blocked=sorted({x.get('reason') for x in trace if x['kind']=='blocked'}))
pins=dict(v70=ib,working=abe,dist=abe,
          guard='3a00fc53888fbc5e5e120e148c80198f461cc37b079ab8f91a7df506dc6591d7',
          route='24594fff220d9f60702cf06a6910e1c04229fdb9f3a0fd297ca93cf6099c895f',
          stop='7b98a8f888c9e14c81ea825a52f5de6f78ccfebc4a8ea50cbae33682b43dcd66')
warm='full-same shared-exit full-fresh undisclosed full-disclosed full-after-refund full-same'.split()
out,stats={},{}
special={c for c,(p,i,e,m) in cases.items() if m in ('hidden','hold')}
for arm in pins:
    a=load(arm)
    panel=out[arm]={c:episode(a,c) for c in cases}
    for c in warm:assert episode(a,c)==panel[c],(arm,c)
    for pre in ('','full-'):
        assert panel[pre+'same']['prefix']==panel[pre+'undisclosed']['prefix']
        assert panel[pre+'same']['prefix']!=panel[pre+'disclosed']['prefix']
        assert 'terms' in panel[pre+'disclosed']['seen']
    stats[arm]=dict(bytes=a.size,models=sum(x['models'] for x in panel.values()),
                    supported_fulfillments=sum(x['financial']['fulfilled'] for c,x in panel.items() if c not in special),
                    sensitivity_fulfillments=sum(x['financial']['fulfilled'] for c,x in panel.items() if c in special),
                    unsupported=sum(x['financial']['unsupported'] for x in panel.values()),
                    wrong_step=sum('!' in x['path'] for x in panel.values()),
                    unmatched_exit=sum(x['financial'].get('unasked_exit',0) for x in panel.values()))
b=out['working']
assert len(b)==61 and b==out['dist']
diffs={arm:{c:x for c,x in panel.items() if x!=b[c]} for arm,panel in out.items() if arm!='working'}
assert set(diffs['v70'])=={'same','undisclosed','no-advance','old-stamp'}
assert set(diffs['guard'])=={'full-'+c for c in ('same','undisclosed','no-advance','old-stamp','bare','accepted','captured','settled','immediate','followup')}
for arm in ('v70','guard'):
    assert all(x['proposed']==b[c]['proposed'] and x['models']==b[c]['models'] for c,x in out[arm].items())
    assert all(x==b[c] for c,x in out[arm].items() if c not in special and x['financial']['fulfilled'])
assert stats['guard']['supported_fulfillments']==stats['working']['supported_fulfillments']==stats['v70']['supported_fulfillments']==23
assert stats['stop']['supported_fulfillments']==18
assert stats['route']['unmatched_exit']==stats['working']['unmatched_exit']+8
assert stats['guard']['unsupported']==22 and stats['guard']['wrong_step']==0
print(json.dumps(dict(pins=pins,stats=stats,sensitivity_cases=sorted(special),interleaved=warm,
                      working=b,changes_from_working=diffs),sort_keys=True,separators=(',',':')))
PY
```
