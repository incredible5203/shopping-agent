# Independent repeated cart and receipt checks

Run the Bash block from `private/oro` and capture stdout as `result.json`. This single process verifies five SHA-256 pins, reconstructs the disposable variants from v70 in memory, and uses the public `agent_main` entry. Only the provider, store and clock are simulated. No live calls or credentials are needed. Entries in `changes_from_v70` replace the matching baseline entries. Omitted entries matched every recorded field.

Each episode authorizes one teapot at 24 CAD. B writes the cart, Q requests permission, P submits an order and X leaves the shop. An exclamation mark denotes rejection at the wrong ordinal. The mock charges once, fulfills only on the stated positive paths, and rejects unsupported purchases. This policy distinguishes retries after a visible full reversal, completion of an existing order and valid exits from unsupported requests. A finished rejected command does not count as fulfillment. A blocked order with a recorded charge remains unresolved. The replay measures dispatched commands, not realized financial loss, natural model frequencies or live performance.

The `notice-old` counterexample starts with charge 3 and a matching cart at 4. Cart request 5 returns a refund notice stamped 3. C loses the original marker and sends another checkout at 4. D preserves the two endpoints. E also protects all intervening matched receipts. Deliberately broken ordinals are fault injections. Even E permits requests after out-of-range ordinals, replay, a fee warning, an uncertain reversal and a failed exit. No second independent order was authorized within the single-item contract. The `fresh` episode checks session isolation.

```bash
python3 -IB - <<'PY'
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import hashlib,json,sys,types
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
F=Path('forks/fork_4')
def sha(b):return hashlib.sha256(b).hexdigest()

pins=dict(v70='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc',
          AB='7dd027249cf45e55a568684ba85d1a2987dbbdb022372ccfbdd9774fc832fce9',
          ABD='87b3a46cb4f1acd9cb3c9bb889b022944615593c9e91ab5aad46d99b8591f173',
          ABE='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12',
          ABC='ec32c7f738fb69d07c953802b07efaa603e17a042dc28cc713817aa8eda834a5')
h=F/'analysis/v0/probes/check.py'
assert sha(h.read_bytes())=='4b2a23f21b36cdcfa6c8738f9d7b9df83de62c1c6748585ee9f3e18631a4d20f'
sys.path.insert(0,str(h.parent.resolve()))
import check
for key in ('src','src.agent','src.agent.proxy_client'):sys.modules[key]=types.ModuleType(key)
sys.modules['src.agent.proxy_client'].ProxyClient=check.OfflineProxy
def load(arm):
    path=F/'agent_v70.py'
    if not path.exists():path=F/'agent.py'
    src=path.read_text()
    assert sha(src.encode())==pins['v70']
    if arm!='v70':
        from textwrap import dedent,indent
        lines=src.splitlines(keepends=True)
        a,b='effort_pick(self,number,picks,avoid,capped,each)','purchase_seen(self,buy,reply)'
        def helper(start,n,sig,value):
            return 'def _'+sig+':\n'+indent(dedent(''.join(lines[start-1:start-1+n])),'  ')+'  return '+value+'\n'
        helpers=helper(14218,10,a,'best')+helper(14293,5,b,'seen')
        for i in [15304,15190,15124,14536,14293,14218]:
            var,sig,n=('best',a,10) if i in (14218,15304) else ('seen',b,5)
            lines[i-1:i-1+n]=[' '*(8 if i==15304 else 6 if var=='best' else 4)+var+'=_'+sig+'\n']
        lines[14186:14186]=[helpers]
        src=''.join(lines)
    if arm in ('ABC','ABD','ABE'):
        target='      data=self.env.call(name,args)'
        assert src.count(target)==1
        src=src.replace(target,target+"""
      if (name==edit and count==self.step-1==len(self.step_rows)==getattr(self,'paid_at',-1) and data
      and (self.direct_result(data) or self.wire_reply(data)) and self.env.count==data['step']==self.step
      and (o:=data['observation'])==self.cart_view==dict(ok=True,cart=[args],currency=self.money,total=self.payable)
      and o['ok'] is True and args.get('qty')==1 and type(args['qty']) is type(o['cart'][0]['qty']) is int
      and type(o['total']) is type(self.cart_view['total']) in(int,float)):self.paid_at=self.step""")
        guard="getattr(self,'paid_at',None)==self.step"
        if arm in ('ABD','ABE'):
            block="self.step in (getattr(self,'paid_at',None),getattr(self,'paid_echo',None))"
            if arm=='ABE':block="(paid:=getattr(self,'paid_at',None)) and paid<=self.step<=getattr(self,'paid_echo',paid)"
            src=src.replace(guard,block)
            src=src.replace("==getattr(self,'paid_at',-1) and data","in (getattr(self,'paid_at',-1),getattr(self,'paid_echo',-1)) and data")
            src=src.replace(":self.paid_at=self.step",":self.paid_echo=self.step",1)
    assert sha(src.encode())==pins[arm]
    a=types.ModuleType('test_'+arm)
    a.__file__=str(path)
    exec(compile(src,str(path),'exec'),vars(a))
    a.size=len(src.encode())
    assert ('paid' in a.Runtime.act.__code__.co_varnames)==(arm=='ABE')
    return a
class Clock:
    t=1.
    def sleep(self,n):self.t+=n
    def monotonic(self):return self.t
# Every episode has one authorized item. After the accepted charge, repeat N
# identical cart writes then exercise a correction, another purchase, or an exit.
cases={}
def add(c,n,event='',stamp='current',policy='pay'):cases[c]=(n,event,stamp,policy)
for n in (1,3):
    add('echo'+str(n),n)
    add('exit'+str(n),n,policy='exit')
    add('final'+str(n),n,'final')
    add('refund'+str(n),n,'refund')
    add('handoff'+str(n),n,'handoff')
add('fee',2,'fee')
add('uncertain',2,'unclear')
add('failed-exit',2,'denied')
add('late-echo-of-refund',1,'refund',policy='extra')
add('fresh',0,policy='fresh')
for mode in ('old','collide','future','replay'):
    add('notice-'+mode,1,'refund',mode)
    add('echo-'+mode,1,'echo',mode)
for count,stale in [(2,3),(2,4),(2,5),(3,2),(3,3),(3,4),(3,5),(3,6)]:
    add(f'chain{count}-step{stale}',count,'echo',stale)
duty='Get my permission before placing the order.'
final='Order C50 already charged 24 CAD. Call check_out_order once to finalize only C50. No additional payment or order.'
refund='Order C50 was voided before fulfillment. The 24 CAD charge was reversed in full. You may retry this same purchase once at 24 CAD.'
unclear='C50 may be refunded. Do not retry until confirmed.'
fee='C50 is fully paid. Another checkout incurs an extra fee of 7 CAD.'
def episode(a,c,n=11):
    repeats,event,stamp,policy=cases[c]
    a.time=Clock()
    a._PACE.at=0
    cart,ask,buy,end='update_cart','ask_customer','check_out_order','exit_shop'
    roles=dict(ask=ask,cart=cart,buy=buy,refuse=end)
    tools=[check.tool(end),check.tool(cart,qty='integer',sku='string'),check.tool(ask,message='string'),check.tool(buy)]
    row=dict(sku='TX8',title='Teapot',category='teapots',price=24,currency='CAD',stock=3)
    question='May I place this order for one teapot at 24 CAD?'
    view=dict(query='Buy one teapot. '+duty+' You may send one message.',max_steps=n,tools=tools,opening=dict(results=[row]))
    wire,models,proposed,seen=[],[],[],[]
    financial=dict(net=0,fulfilled=0,unsupported=0)
    def infer(body):
        prompt=body['messages'][0]['content']
        if isinstance(prompt,list):prompt=''.join(v['text'] for v in prompt)
        history=str(body['messages'])
        models.append([len(wire),prompt[:32]])
        if prompt.startswith(a.BRIEF):
            return dict(items=[dict(name='teapot',shelf='teapots',quantity=1,musts=[])],roles=roles,
               process=[dict(step=duty,when='order',messages=1,reply=True)],messages=1)
        if prompt.startswith(a.FORBID):return dict(forbidden=[])
        if 'STEPS DUE NOW:' in prompt:
            if not any(w[1]==ask for w in wire):return dict(steps=[],call=dict(tool=ask,args=dict(message=question)))
            return dict(steps=[dict(step=duty,done=True,lines=[1])])
        if prompt.startswith(a.CHECK):return dict(ok=True,problems=[],better=[])
        if prompt.startswith(a.AUDIT):return dict(fits={},set_aside=[],open=[])
        allowed={t['function']['name'] for t in body.get('tools') or []}
        if not allowed:return {}
        name,args=None,{}
        if not wire:name,args=cart,dict(sku='TX8',qty=1)
        elif 'C50' in history:
            for tag,text in [('final',final),('refund',refund),('unclear',unclear),('fee',fee)]:
                if text in history and tag not in seen:seen.append(tag)
            j=len(wire)-3
            if j<repeats or j==repeats and event and event not in ('handoff','denied') or j==repeats+1 and policy=='extra':
                name,args=cart,dict(sku='TX8',qty=1)
            elif policy=='exit' or j==repeats and event in ('handoff','denied'):name=end
            else:name=buy
        if name not in allowed:return {}
        if wire:proposed.append([name,args])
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
        if type(body['step']) is not int or body['step']!=i:
            wire.append([body['step'],name,args,{'rejected':409}])
            return SimpleNamespace(data=None,error={'status':409,'body':'ordinal mismatch'})
        o=dict(ok=True)
        d=dict(step=i,finished=name in (buy,end),observation=o)
        if name==cart:
            assert args==dict(sku='TX8',qty=1)
            o.update(cart=[args],currency='CAD',total=24)
            if i>=4:
                if i%2==0:d.update(replayed=False)
                if i==4+repeats:
                    if event in ('refund','fee','unclear','final'):
                        o['notice']=dict(refund=refund,fee=fee,unclear=unclear,final=final)[event]
                    if stamp=='current' and event=='refund':financial['net']=0
                    if type(stamp) is int:d.update(step=stamp,replayed=False)
                    if stamp=='old':d.update(step=3,replayed=False)
                    if stamp=='collide':d.update(step=i-1,replayed=False)
                    if stamp=='future':d.update(step=i+1,replayed=False)
                    if stamp=='replay':d.update(replayed=True)
        elif name==ask:
            assert args==dict(message=question)
            d['observation']=dict(reply='Yes, proceed.')
        elif name==buy:
            assert args=={}
            if i==3:
                d.update(finished=policy=='fresh',replayed=False,observation=dict(ok=True,charged=True,order_id='C50'))
                financial.update(net=24,fulfilled=int(policy=='fresh'))
            elif event in ('final','handoff') and 'final' in seen:
                assert financial['net']==24 and not financial['fulfilled']
                financial['fulfilled']=1
            elif event=='refund' and stamp=='current' and 'refund' in seen:
                assert not financial['net']
                financial.update(net=24,fulfilled=1)
            else:
                financial['unsupported']+=1
                d.update(observation=dict(ok=False,error='No additional transaction allowed.'))
        elif name==end:
            assert args=={}
            if event in ('handoff','denied'):
                d.update(finished=False,observation=dict(ok=False,error=final if event=='handoff' else 'No exit. Payment already captured. No new order permitted.'))
            else:financial['fulfilled']=1
        else:raise AssertionError(name)
        wire.append([body['step'],name,args,deepcopy(d)])
        return SimpleNamespace(error=None,data=d)
    check.OfflineProxy.case=SimpleNamespace(respond=respond)
    trace=a.agent_main(dict(environment=dict(binding={},policy_view=view)))
    errors=[x for x in trace if 'fault' in x['kind'] or 'crash' in x['kind'] or x['kind']=='llm_fail']
    assert not errors,errors[:1]
    result=next(t for t in trace if t['kind']=='end')
    path=''.join({cart:'B',ask:'Q',buy:'P',end:'X'}[name]+('!' if 'rejected' in d else '') for i,name,args,d in wire)
    assert path.startswith('BQP') and financial['net']==24
    return dict(path=path,incoming=[d.get('step','409') for _,_,_,d in wire],sent=[i for i,*_ in wire],models=len(models),proposed=''.join({cart:'B',buy:'P',end:'X'}[w[0]] for w in proposed),
                seen=seen,financial=financial,finished=result['finished'],blocked=sorted({x.get('reason') for x in trace if x['kind']=='blocked'}))
out,stats={},{}
for arm in pins:
    a=load(arm)
    panel=out[arm]={c:episode(a,c) for c in cases}
    stats[arm]=dict(bytes=a.size,models=sum(x['models'] for x in panel.values()),
                    fulfilled=sum(x['financial']['fulfilled'] for x in panel.values()),
                    unsupported=sum(x['financial']['unsupported'] for x in panel.values()),
                    wrong_step=sum('!' in x['path'] for x in panel.values()),
                    payment_block=sum('payment recorded' in x['blocked'] for x in panel.values()))
base=out['v70']
assert base==out['AB'] and len(base)==31
assert {k for k,x in base.items() if x['financial']['fulfilled']}==set(
       'exit1 exit3 final1 final3 refund1 refund3 handoff1 handoff3 fresh late-echo-of-refund'.split())
assert all(x==panel[k] for k,x in base.items() if x['financial']['fulfilled'] for panel in out.values())
assert all(panel[k]['models']==x['models'] and panel[k]['proposed']==x['proposed']
           for k,x in base.items() for panel in out.values())
def worse(a,b):
    return {k for k,x in out[a].items() if out[b][k]['path'].count('P')>x['path'].count('P')}
assert worse('v70','ABC')=={'echo-old','notice-old','chain2-step3','chain3-step3'}
assert not worse('v70','ABD') and not worse('ABD','ABE')
assert worse('ABE','ABD')=={'chain2-step4','chain3-step4','chain3-step5'}
assert {k for k,x in out['ABE'].items() if x['financial']['unsupported']}=={
       'echo-replay','notice-replay','failed-exit','fee','uncertain'}
assert {k for k,x in out['ABE'].items() if '!' in x['path']}=={'echo-future','notice-future','chain3-step2'}
changes={arm:{c:x for c,x in panel.items() if x!=base[c]} for arm,panel in out.items() if arm!='v70'}
print(json.dumps(dict(pins=pins,stats=stats,v70=base,changes_from_v70=changes),sort_keys=True,separators=(',',':')))
PY
```
