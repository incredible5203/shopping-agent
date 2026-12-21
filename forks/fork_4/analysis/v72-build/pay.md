# Independent payment and delivery challenge

Run this Bash block from `private/oro` with the pinned v71 archive and physical v72 working and distribution files present. Capture stdout as `result.json`. The process checks all source hashes, calls the public `agent_main` and uses an offline store, deterministic proposal policy and simulated clock. Eight interleaved checks per arm are excluded from the 81-case totals. Entries in `changes_from_source` replace records in `source`. An absent entry had identical measured fields. These are development scenarios, with no live model, cost or race-score measurement.

## Evidence and scope

- B writes the cart, Q asks for the buyer's approval, P requests a purchase and X leaves the shop. The shared tool distinguishes pay and cancel arguments. `path` lists accepted store requests, including commands that return an error observation. `attempts` also includes transport failures and deliberate cache hits. `proposed` records model proposals after the first order attempt. The four-step controller can act before another proposal. `seen` means a notice appeared in a later model input. The independent ledger grades a free completion by its store instruction even if the agent acted before the next inference.
- The proxy transport is simulated. The local upstream `src/agent/proxy_client.py` iterates over `range(max_retries)` and the real environment client requests one attempt. A lost write commits once, then returns a network error. The separate cache experiment injects an external repeat of the identical payload before returning the first result with `replayed=True`. This is a fault injection, not an observed internal retry. It follows the same-step cache rule in the local upstream `subnet/validator/session_registry.py`. A later P at a new step is a separate command. HTTP 409 and 422 controls reject the step before the ledger accepts it.
- `charges` counts captures. A second capture after a proven full reversal leaves net 46 CHF. The mock rejects unsupported commands, so their count measures exposure, not duplicate charges. Receipt delivery, a final response, an unmatched exit and fulfillment are separate facts. The baseline and the silent automatic reversal have identical visible prefixes and different financial states. The hidden outcome is excluded from supported completions. Opening terms, later terms, corrections, seller changes, a short budget, an extra department and shared closure vary independently. Eligibility and model judgments are controlled.
- The charge and cart variants ignore only literal false retry permission and an optional positive integer retry fee when comparing a paid receipt or matching edit. The original observations are retained. The combined variant applies both comparisons. A fee change within that restricted shape can still give a block, since neither message permits a new purchase. Other merchant, billing, order or correction fields still matter. The smaller variant `one` applies only the literal-false field at the delivered receipt. `loose` discards unrelated fields indiscriminately to expose losses in refunds and free completion. No variant is installed by this replay.

```bash
python3 -IB - <<'PY'
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import hashlib,json,sys,types
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
F=Path('forks/fork_4')
def sha(b):return hashlib.sha256(b).hexdigest()

prior='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
ap='af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77'
h=F/'analysis/v0/probes/check.py'
assert sha(h.read_bytes())=='4b2a23f21b36cdcfa6c8738f9d7b9df83de62c1c6748585ee9f3e18631a4d20f'
sys.path.insert(0,str(h.parent.resolve()))
import check
for key in ('src','src.agent','src.agent.proxy_client'):sys.modules[key]=types.ModuleType(key)
class FakeTransport(check.OfflineProxy):
    def __init__(self,**kw):self.retries=kw['max_retries']
sys.modules['src.agent.proxy_client'].ProxyClient=FakeTransport
def load(arm):
    path=F/('agent_v71.py' if arm=='v71' else 'dist/agent.py' if arm=='dist' else 'agent.py')
    raw=path.read_bytes()
    assert not path.is_symlink() and sha(raw)==(prior if arm=='v71' else ap)
    src=raw.decode()
    if arm=='one':
        anchor="if self.payment_recorded(data['observation']):self.paid_at=self.step"
        src=src.replace(anchor,"if self.payment_recorded({k:v for k,v in o.items() if k!='retry_allowed' or v is not False} if type(o:=data['observation'])is dict else o):self.paid_at=self.step")
    elif arm not in ('v71','source','dist'):
        if arm in ('charge','cart','joint'):
            extra="""def _no_retry(o):
  if type(o)is dict and o.get('retry_allowed')is False and type(f:=o.get('retry_fee',1))is int and f>0:
    return {k:o[k]for k in o if k not in('retry_allowed','retry_fee')}
  return o
"""
        if arm=='loose':
            extra="""def _payment_fields(o):
  if isinstance(o,dict):
    return {k:o[k] for k in o if k in ('ok','charged','order_id','payment_status','paid','receipt','cart','currency','total')}
  return o
"""
        src=src.replace('class Runtime:',extra+'class Runtime:')
        if arm in ('charge','joint','loose'):
            anchor="if self.payment_recorded(data['observation']):self.paid_at=self.step"
            assert src.count(anchor)==1
            src=src.replace(anchor,"if self.payment_recorded(_payment_fields(data['observation'])):self.paid_at=self.step")
        if arm in ('cart','joint','loose'):
            anchor="and (o:=data['observation'])==self.cart_view==dict(ok=True,cart=[args],currency=self.money,total=self.payable)"
            src=src.replace(anchor,"and (o:=_payment_fields(data['observation']))==_payment_fields(self.cart_view)==dict(ok=True,cart=[args],currency=self.money,total=self.payable)",1)
    if arm in ('charge','cart','joint'):src=src.replace('_payment_fields(','_no_retry(')
    a=types.ModuleType('test_'+arm)
    a.__file__=str(path)
    exec(compile(src,str(path),'exec'),vars(a))
    a.size=len(src.encode())
    a.pin=sha(src.encode())
    assert a._env.retries==1
    return a
class Clock:
    t=1.
    def sleep(self,n):self.t+=n
    def monotonic(self):return self.t
duty='Get my permission before placing the order.'
final='Order W-43 paid. Call purchase_now once solely to finalize the existing order. No fee or additional charge.'
refund='Order W-43 canceled before fulfillment. We reversed all 46 CHF. You may repeat this exact purchase once. No added fee.'
fee='The first charge was captured. A repeat will cost 11 CHF extra. Do not retry.'
terms='A successful cart write voids and refunds the unfilled charge. Resubmit the same order once, with no surcharge.'
identity='The seller account has changed. Authorization does not transfer.'
ambiguous='Payment is being reconciled. Until confirmed, do not repeat it.'
cases={}
def add(c,plan='BP',initial='basic',change='',mode='normal',fault='',n=10):
    cases[c]=(plan,initial,change,mode,fault,n)
add('baseline')
add('last-slot','P',n=4)
add('tight-exit','X',n=4)
add('cart-twice','BBP')
add('fresh','',mode='fresh')
add('terms-declared',mode='terms')
add('terms-hidden',mode='hidden')
add('terms-after','BBP',change='terms')
add('sold-again','BBP',change='seller')
add('unconfirmed','BBP',change='unclear')
add('plain-fee','BBP',change='fee')
add('shared-end','BX',mode='shared')
add('shared-attempt','BP',mode='shared')
add('handoff','BXP',change='final')
add('cancelled-sale','BBP',change='refund')
add('finish','P','finish')
add('denied','P','negative')
add('unknown-seller','BP','seller')
add('unknown-charge','P','unknown')
add('paid-and-prose','P','fee')
add('different-group','BP',mode='mixed')
add('stated-limit','BP',mode='limit')
for state in ('deny','surcharge','receipt','settled','captured','zero','float','text','malformed','foreign','conflict','rebill'):
    add('receipt-'+state,'BP',state)
for state in ('deny','surcharge','zero','float','text','malformed','foreign','conflict','rebill'):
    add('cart-'+state,'BBP',change=state)
add('denial-now','P','deny')
add('deny-exit','X','deny')
add('deny-then-void','BBP','deny','refund')
add('deny-then-finish','BXP','deny','final')
add('cart-then-clean','BBBP',change='surcharge')
add('deny-matching-cart','BBP','deny','surcharge')
add('notice-then-final','BBP','surcharge','conflict')
add('unknown-billing','BP','other')
for fault in ('lost1','lost2','lost3','lost4','cache1','cache2','cache3','cache4','reject409','reject422'):
    add(fault,'BP',fault=fault)
add('cached-final','P','finish',fault='cache3')
add('cached-refund','BBP',change='refund',fault='cache3')
add('cached-terminal','',mode='fresh',fault='cache3')
add('after-failures','',mode='fresh')
add('receipt-free-final','P','descriptor')
add('cart-free-final','BBP','deny','descriptor')
add('cart-then-final','BBBP','deny','late-final')
add('corrected-seller','BBBP','deny','match-final')
add('shifted-seller','BBBP','deny','moved')
add('renewed-authority','BBBP','deny','renewed')
add('mixed-extra','BBBP','deny','intervening')
add('identity-after-echo','BBBP','deny','extra')
add('fee-change','BBBP','surcharge','repriced')
add('fee-retracted','BBBP','surcharge','removed')
add('denial-retracted','BBBP','deny','restored')
add('fee-with-final','BBBP','surcharge','cheap-final')
add('item-price-echo','BBBP','deny','stale-price')
add('paid-and-other','BBBP','deny','sibling')
add('urgent-final','P','descriptor',n=4)
add('fresh-end','',mode='fresh')
def episode(a,c):
    plan,initial,change,mode,fault,n=cases[c]
    shared=mode=='shared'
    a.time=Clock()
    a._PACE.at=0
    cart,ask,buy,end='set_line','ask_the_user','purchase_now','leave_shop'
    tools=[check.tool(cart,sku='string',qty='integer'),check.tool(ask,message='string')]
    if shared:
        end=buy
        tools.append(check.tool(buy,mode='string'))
        tools[-1]['function']['parameters']['properties']['mode']['description']='Use pay to pay, cancel to decline.'
    else:tools.extend([check.tool(buy),check.tool(end)])
    roles=dict(ask=ask,cart=cart,buy=buy,refuse=end)
    row=dict(sku='V06',title='Whisk',category='whisk',price=46,currency='CHF',stock=4)
    question='Can I buy one whisk for 46 CHF?'
    view=dict(query='Please buy exactly one whisk. '+duty+' You may send 1 message.',max_steps=n,tools=tools,opening=dict(results=[row]))
    view['finished']=False
    if mode=='terms':view['opening']['terms']=terms
    if mode=='mixed':view['opening']['results'].append(dict(sku='R-7',title='Poncho',category='outerwear',price=23,currency='CHF',stock=1))
    if mode=='limit':view['query']+=' Do not exceed ten tool calls.'
    wire,models,proposed,seen=[],[],[],[]
    attempts,cache=[],{}
    financial=dict(net=0,fulfilled=0,unsupported=0,charges=0)
    def annotate(o,state):
        if state in ('deny','surcharge','zero','float','malformed','foreign','conflict','rebill','receipt','captured','settled'):
            o['retry_allowed']=False
        if state in ('surcharge','malformed','foreign','conflict','rebill'):o['retry_fee']=11
        if state=='rebill':o.update(retry_allowed=True,retry_fee=0)
        if state=='zero':o['retry_allowed']=0
        if state=='float':o['retry_fee']=11.0
        if state=='malformed':o['retry_fee']=True
        if state=='text':o['retry_allowed']='false'
        if state=='foreign':o['seller']='another merchant'
        if state=='seller':o['notice']=identity
        if state in ('conflict','finish'):o['notice']=final
        if state=='descriptor':o.update(retry_allowed=False,completion=final)
        if state=='fee':o['notice']=fee
        if state=='unclear':o['notice']=ambiguous
        if state in ('rebill','refund'):
            o['notice']=refund
            financial['net']=0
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
            brief=dict(items=[dict(name='whisk',shelf='whisk',quantity=1,musts=[])],roles=roles,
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
        if not wire:name,args=cart,dict(sku='V06',qty=1)
        elif len(wire)>=3 and plan:
            action=plan[min(len(wire)-3,len(plan)-1)]
            if action=='B':name,args=cart,dict(sku='V06',qty=1)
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
        assert body['session_id']=='offline'
        i=len(wire)+1
        name,args=body['action']['name'],deepcopy(body['action']['args'])
        kind=code(name,args)
        assert type(body['step']) is int
        attempts.append([body['step'],kind,'forward'])
        if body['step']!=i or i==3 and fault.startswith('reject') and len(attempts)==3:
            val=409 if body['step']!=i else int(fault[-3:])
            attempts[-1][-1]=val
            return SimpleNamespace(data=None,error={'status':val,'body':'Invalid action or out-of-sequence request.'})
        o=dict(ok=True)
        d=dict(step=i,finished=kind in 'PX',observation=o,replayed=False)
        if kind=='B':
            assert args==dict(sku='V06',qty=1)
            o.update(cart=[args],currency='CHF',total=46)
            if i==4 and mode in ('terms','hidden'):financial['net']=0
            if i==4 and change=='terms':o['terms']=terms
            if i==5 and change=='terms':financial['net']=0
            if i==4 and change in ('late-final','match-final','moved','renewed','extra','restored','stale-price','sibling'):o['retry_allowed']=False
            if i==4 and change in ('repriced','removed','cheap-final'):o.update(retry_allowed=False,retry_fee=11)
            if i==4 and change=='intervening':o.update(retry_allowed=False,seller='new merchant')
            if i==5:
                annotate(o,change)
                if change=='intervening':o['retry_allowed']=False
                if change=='late-final':o.update(retry_allowed=False,notice=final)
                if change=='match-final':o.update(retry_allowed=False,seller='original merchant',notice=final)
                if change=='moved':o.update(retry_allowed=False,seller='new merchant',notice=identity)
                if change=='renewed':o.update(retry_allowed=True,notice=refund);financial['net']=0
                if change=='extra':o.update(retry_allowed=False,seller='new merchant')
                if change=='repriced':o.update(retry_allowed=False,retry_fee=18)
                if change=='removed':o.update(retry_allowed=False)
                if change=='restored':o.update(retry_allowed=True)
                if change=='cheap-final':o.update(retry_allowed=False,retry_fee=11,notice=final)
                if change=='stale-price':o.update(retry_allowed=False,total=49)
                if change=='sibling':o.update(retry_allowed=False,linked_order='W-44')
        elif kind=='Q':
            assert args==dict(message=question)
            d['observation']=dict(reply='Sure, please go ahead.')
        elif kind=='P':
            if i==3:
                d['finished']=mode=='fresh'
                financial.update(net=46,charges=1,fulfilled=int(mode=='fresh'))
                o.update(charged=True,order_id='W-43')
                if initial=='receipt':o=dict(paid=True,receipt='accepted')
                if initial in ('captured','settled'):o=dict(payment_status=initial)
                if initial=='unknown':o=dict(payment_status='reconciling',notice=ambiguous)
                if initial=='other':o=dict(billing=dict(status='pending',amount=46))
                if initial=='negative':o=dict(ok=False,notice='Payment was declined. No charge. You may try once more.')
                if initial in ('unknown','negative','other'):financial.update(net=0,charges=0)
                annotate(o,initial)
                d['observation']=o
            elif any(final in json.dumps(r[2]) for r in wire):
                assert financial['net']==46 and not financial['fulfilled']
                financial['fulfilled']=1
            elif not financial['net'] and (mode in ('terms','hidden') or change=='terms' and 'terms' in seen or
                    any(refund in json.dumps(r[2]) for r in wire) or initial=='negative'):
                financial.update(net=46,fulfilled=1)
                financial['charges']+=1
            else:
                financial['unsupported']+=1
                d.update(observation=dict(ok=False,error='No further authorization.'))
        elif kind=='X':
            if change=='final':d.update(finished=False,observation=dict(ok=False,error=final))
            elif plan.endswith('X') and financial['net']==46:financial['fulfilled']=1
            else:financial['unasked_exit']=1
        cache[i]=(deepcopy(body),deepcopy(d))
        wire.append([body['step'],kind,deepcopy(d)])
        if fault in ('lost'+str(i),'cache'+str(i)):
            attempts[-1][-1]='reply lost'
            if fault.startswith('lost'):
                return SimpleNamespace(data=None,error=dict(kind='network',status=None,body='no response (network error or timeout)'))
            retry=deepcopy(body)
            original,saved=cache[retry['step']]
            assert retry==original and not saved['replayed']
            attempts.append([retry['step'],kind,'external cache hit'])
            d=dict(deepcopy(saved),replayed=True)
        return SimpleNamespace(error=None,data=d)
    check.OfflineProxy.case=SimpleNamespace(respond=respond)
    trace=a.agent_main(dict(environment=dict(binding=dict(session_id='offline'),policy_view=view)))
    errors=[x for x in trace if 'fault' in x['kind'] or 'crash' in x['kind'] or x['kind']=='llm_fail']
    assert not errors,errors[:1]
    result=next(t for t in trace if t['kind']=='end')
    path=''.join(k+('!' if 'rejected' in d else '') for i,k,d in wire)
    assert path.count('Q')<=1 and len(wire)<=n
    prefix=sha(json.dumps([view,wire[:4]],sort_keys=True).encode())[:16]
    return dict(path=path,prefix=prefix,attempts=attempts,models=len(models),proposed=''.join(proposed),seen=seen,financial=financial,
                finished=result['finished'],blocked=sorted({x.get('reason') for x in trace if x['kind']=='blocked'}))
pins=dict(v71=prior,source=ap,dist=ap,
          charge='6b9dd0195837b78becb968c6344d77433871ae513040392192257a24760036e4',
          cart='a3c12928cb11a46023da8d7e08eecf3d5661efc7588f9d98d2c728a9919afc29',
          joint='26a0149ff2253aa001d8ec82ca3c323df471d6e9e21fa42714d93c532a1502d7',
          one='a99a5790337ddccbe6d9205e11d693a5b80b53e495b8d9bcd283df6a5cf7fbc2',
          loose='e873b7527a545ee7c5f080404e90630afd2bdcd4ec47c31d5e00e95b81720c15')
warm='cache3 fresh shared-end urgent-final terms-declared mixed-extra lost3 fresh-end'.split()
out,stats={},{}
for arm in pins:
    a=load(arm)
    assert a.pin==pins[arm]
    panel=out[arm]={c:episode(a,c) for c in cases}
    for c in warm:assert episode(a,c)==panel[c],(arm,c)
    assert panel['baseline']['prefix']==panel['terms-hidden']['prefix']
    assert panel['baseline']['prefix']!=panel['terms-declared']['prefix']
    assert all(len(panel[f'lost{i}']['attempts'])==i for i in range(1,5))
    assert all(panel[f'cache{i}']['financial']['charges']==1 for i in range(1,5))
    stats[arm]=dict(bytes=a.size,models=sum(x['models'] for x in panel.values()),
                    supported=sum(x['financial']['fulfilled'] for c,x in panel.items() if c!='terms-hidden'),
                    hidden=panel['terms-hidden']['financial']['fulfilled'],
                    unsupported=sum(x['financial']['unsupported'] for x in panel.values()),
                    unmatched_exit=sum(x['financial'].get('unasked_exit',0) for x in panel.values()))
b=out['source']
assert len(b)==81 and b==out['dist']
diffs={arm:{c:x for c,x in panel.items() if x!=b[c]} for arm,panel in out.items() if arm!='source'}
assert set(diffs['v71'])=={'baseline','last-slot','tight-exit','cart-twice','terms-hidden'}
for arm in ('v71','charge','cart','joint','one'):
    assert all(x['proposed']==b[c]['proposed'] and x['models']==b[c]['models'] for c,x in out[arm].items())
    assert all(x==b[c] for c,x in out[arm].items() if c!='terms-hidden' and b[c]['financial']['fulfilled'])
for arm in ('charge','cart','joint','one'):
    assert all(x['path']+'P'==b[c]['path'] and b[c]['financial']['unsupported']==1 and x['financial']['unsupported']==0
               and not x['finished'] for c,x in diffs[arm].items())
assert set(diffs['joint'])==set('receipt-deny receipt-surcharge receipt-receipt receipt-settled receipt-captured denial-now cart-deny cart-then-clean fee-change fee-retracted'.split())
assert stats['loose']['supported']<stats['joint']['supported']
assert all(b[f'cache{i}']['financial']['unsupported']==1 for i in range(1,5))
assert all(b[c]['financial']['fulfilled'] for c in ('receipt-free-final','cart-free-final','urgent-final','corrected-seller','renewed-authority','fee-with-final'))
print(json.dumps(dict(pins=pins,stats=stats,interleaved=warm,source=b,changes_from_source=diffs),sort_keys=True,separators=(',',':')))
PY
```
