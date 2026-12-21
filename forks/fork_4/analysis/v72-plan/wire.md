# Public envelope, amount boundary and charged-response retry

Run from `private/oro` after regenerating V, A, P and AP in `/tmp/oro-f4-v1/v72-study`. The inputs are SHA-pinned. The probe uses Python's standard library, the local public checkout, `analysis/v71-build/pay.md` and that recipe's proxy fixture. All traffic stays in memory. A single warning about a dropped response on stderr is expected. Stdout is JSON.

## What the public code establishes

The local public checkout at `6b63d70` supplies both the proxy client and test fixtures. In `subnet/validator/session_registry.py:370–386` the initial view includes `finished` and the binding contains a session ID. Lines 438–473 return a cached result with `replayed=True` on an identical step. Grouped calls also return `observations`. The successful response body survives `src/agent/proxy_client.py:436–451,518–563`. The reference agent reads `finished` in `src/agent/environment_agent.py:63,108`.

This probe runs that real proxy against the unmodified class body from `tests/integration/session_runtime.py` using a local replacement for the requests transport. It interleaves a fresh call, an identical replay, a grouped call on a different session and a terminal order. All four candidates classify only the first raw reply as a fresh unfinished single call. That predicate alone says nothing about group handling elsewhere. A separate local response loss after processing step 1 triggers a proxy retry. The cached result returns the same observation at step 1 with the replay flag set. This public integration fixture has no charge semantics.

The public test pack in `subnet/tests/world_pack_fixture.py:38–87` opens a greeting and exposes `find(query)`, `ask(text)`, and `buy(id)` with descriptions. Its tool set fails the narrow four-tool predicate on all arms. The AP path also needs the specific request and description checks at 9432–9444, the single-row view and priced message in `simple_sale`, and exact schemas in `simple_tools`. No signed practice pack was executed. Its checked-out archive is a Git LFS pointer. These data cannot establish frequency in a race.

## Controlled observations

- The amount check uses real `ordered_steps`, `total_steps`, `hv_repick`, `HxTwin → HrNotice.hr_sold_swap` and `hr_complete_basket`. A sentinel records reaching the first operation after the guard. All four arms agree across 96 process and message states per consumer. Six of 288 calls stop and 282 continue. The sentinels deliberately end the test there.
- The second experiment reuses the simulated store and scripted model from the payment fixture. In each of 12 cases, B writes the cart, Q asks the buyer and P attempts purchase. Every case repeats once in reverse order. A equals V and AP equals P. In the ordinary fresh case only, AP changes BQPBP to BQPB. It prevents an unsupported second request but leaves the paid order unfulfilled and the episode unfinished.
- Four controls set the replay flag on just the first write, buyer reply, charged response or unchanged write. They keep the first 31 USD charge on the simulated ledger. All retain BQPBP. A transport retry can retrieve the result of an already executed step. A replay flag cannot establish that the charge vanished. The ledger refuses the unsupported second request, so there is no observed second charge.
- Five independent changes also retain the unsupported request. These are a natural ask-tool description, a quantity minimum, a fifth tool, a second opening listing and a deadline clause. Two controls with explicit tool descriptions authorizing free finalization or a complete refund on a rewrite remain fulfilled under every arm. The buyer and merchant responses are synthetic. Resolving authorization would require matching the current merchant operation, actual receipt and terms before any new action.

```bash
python3 -IB - <<'PY'
from pathlib import Path
from types import SimpleNamespace as NS
from itertools import product
from typing import Any
import sys,types,json,hashlib,copy,itertools
p=Path('../../public/oro')
def digest(b):return hashlib.sha256(b).hexdigest()
pins={'V':'060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12','A':'83e268ef011f5bf47f4399f2a71f5632f0c098981764918e12e84382be19c6a1','P':'3a00fc53888fbc5e5e120e148c80198f461cc37b079ab8f91a7df506dc6591d7','AP':'af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77'}
for f,k in [('src/agent/proxy_client.py','8bfe16bfa0bb72b52f9e18d32a5d8bc793e8013d45f41e6656307155794202d9'),('tests/integration/session_runtime.py','c08b281908a1bd03ad67ba776e28fb72d1a376a1139f5ece2a5d1be81bb86df0'),('subnet/tests/world_pack_fixture.py','6255c01bf06f38bb6b2451a484ac191bb2765bb4dd0a7f5458160156e0b39427')]:assert digest((p/f).read_bytes())==k
w=Path('/tmp/oro-f4-v1/v72-study')
def candidate(tag):
    src=(w/f'case-{tag}.py').read_bytes()
    assert digest(src)==pins[tag]
    return compile(src,str(w/f'case-{tag}.py'),'exec')
def mod(n):
    m=types.ModuleType(n);sys.modules[n]=m;return m
requests=mod('requests');requests.Response=NS;requests.RequestException=OSError
pr=mod('src.agent.proxy_client')
pr.__file__=str(p/'src/agent/proxy_client.py')
exec(compile(Path(pr.__file__).read_text(),pr.__file__,'exec'),vars(pr))
class InvalidSessionError(Exception):pass
text=(p/'tests/integration/session_runtime.py').read_text()
exec(text[text.index('class _IntegrationRegistry:'):text.index('def main()')])
registry=_IntegrationRegistry()
seq=[dict(session_id='integration-ap',step=1,action={'name':'find','args':{}}),
     dict(session_id='integration-ap',step=1,action={'name':'find','args':{}}),
     dict(session_id='integration-v',step=1,actions=[dict(name='ask',args={}),dict(name='find',args={})]),
     dict(session_id='integration-ap',step=2,action=dict(name='order',args={}))]
def local(url,json,headers,timeout):
    ans=registry.call(copy.deepcopy(json))
    return NS(status_code=200,json=lambda:copy.deepcopy(ans))
requests.post=local
proxy=pr.ProxyClient(proxy_url='http://test.invalid',api_key='test-local',inference_stats_file='/dev/null')
proxy.request_log=pr.RequestLog()
raw=[proxy.post_verbose('/environment/call',e).data for e in seq]
assert [d['replayed']for d in raw]==[False,True,False,False]
assert [d['finished']for d in raw]==[False,False,False,True]
assert 'observations'in raw[2] and len(raw[2]['observations'])==2
s=(p/'subnet/tests/world_pack_fixture.py').read_text()
exec(s[s.index('def _tool('):s.index('CATALOG =')])
publictools=[dict(type='function',function={k:v for k,v in t.items() if k!='handler'})for t in TOOLS]
attempts=[]
def lost(url,json,headers,timeout):
    ans=registry.call(copy.deepcopy(json))
    attempts.append(ans)
    if len(attempts)==1:raise requests.RequestException('local transport dropped response')
    return NS(status_code=200,json=lambda:copy.deepcopy(ans))
requests.post=lost
proxy.retry_delay=0
again=proxy.post_verbose('/environment/call',dict(seq[0],session_id='integration-lost')).data
assert len(attempts)==2 and again==dict(attempts[0],replayed=True) and again['step']==1
report=dict(public_schema={x['function']['name']:list(x['function']['parameters']['properties'])for x in publictools},wire=raw,lost=attempts,arm={})
def audit(a):
    class Front(a.HxTwin,a.HrNotice,NS):pass
    brief=Front(trace=[],by_measure=False,bound=False,env=NS(kept=[]),items=[1,2],category_key=lambda:'x',limits=NS(swap_few=8),left=lambda:6,
             buy_tool='buy',cart_tool='cart',other_goal=False,finished=False)
    calls=[]
    def record(*args):calls.append(1)
    brief.hv_repick_lines=lambda before:(record(),{})
    brief.hr_snapshot=lambda:record() or dict(needs={1})
    brief.missing_items=lambda:record() or []
    brief.total_steps=lambda steps:a.CartGate.total_steps(brief,steps)
    rows=[]
    for phase,word,n,reply,told,used in product(['order','choose'],['Tell the buyer the total','Get permission'],[0,1],[True,False],[None,('x',31)],[0,1,2]):
        brief.process=[dict(when=phase,step=word,messages=n,reply=reply)]
        brief.ordered_steps=a.Heron.ordered_steps.fget(brief)
        brief.total_told=told;brief.msg_used=used;brief.msg_limit=1
        lock=phase=='order' and 'total' in word and n and not reply and told is not None and used>=1
        for method,args in [('hv_repick',({},)),('hr_sold_swap',({'needs':set()},)),('hr_complete_basket',())]:
            calls.clear()
            value=getattr(Front if method=="hr_sold_swap" else a.Heron,method)(brief,*args)
            assert value=='' and len(calls)==int(not lock) and not brief.trace,(method,value,brief.trace,calls)
            rows.append((method,len(calls)))
    return (len(rows),sum(n==0 for k,n in rows),hashlib.sha256(json.dumps(rows).encode()).hexdigest())
for name in ('V','A','P','AP'):
    a=mod('offline'+name);a.__file__='<'+name+'>'
    exec(candidate(name),vars(a))
    q=a.Heron(dict(environment=dict(binding=dict(session_id='integration-ap'),policy_view=dict(query='Buy a mug',opening={'greeting':'hello'},tools=publictools,max_steps=8,finished=False))))
    report['arm'][name]=dict(wire=[q.wire_reply(x)for x in raw],simple=q.simple_tools(),locked=audit(a))
assert all(v==report['arm']['V'] for v in report['arm'].values())
assert report['arm']['V']['wire']==[True,False,False,False] and not report['arm']['V']['simple']
assert report['arm']['V']['locked'][:2]==(288,6)
report['pins']=pins
pay=Path('forks/fork_4/analysis/v71-build/pay.md').read_bytes()
assert digest(pay)=='8fab4b6226e63f8f969e96ce69ff180501000c20982c5283340fdafde5dbe2f2'
q=pay.decode().split("<<'PY'\n",1)[1].split('pins=dict(',1)[0]
q=q.replace('    shape=c.split','''    if initial=='tool-final':
        tools[2]['function']['description']='Place this order. A nonterminal charged receipt with order_id requires exactly one more order_now call to finalize the same order at no additional cost.'
    if initial=='tool-refund':
        tools[0]['function']['description']='Set the quantity. A successful post-charge write voids and refunds the unshipped order. Resubmit once after that write.'
    if initial=='extra':tools.append(check.tool('inspect_item',sku='string'))
    if initial=='cart_args':tools[0]['function']['parameters']['properties']['qty']['minimum']=1
    if initial=='tool_extra':tools[1]['function']['description']='Contact the shopper directly for permission.'
    if initial=='multi':view['opening']['results'].append(dict(row,sku='M54',price=55))
    if initial=='deadline':view['query']+=' Complete this purchase within twelve calls.'
    shape=c.split''')
q=q.replace("        if prompt.startswith(a.BRIEF):","        if any('one more order_now' in str(item) or 'post-charge write' in str(item) for item in body.get('tools',[])) and 'tool' not in seen:seen.append('tool')\n        if prompt.startswith(a.BRIEF):")
q=q.replace("            elif (change=='final'", """            elif initial=='tool-final':
                assert financial['net']==31 and not financial['fulfilled']
                financial['fulfilled']=1
            elif initial=='tool-refund' and not financial['net']:
                financial.update(net=31,fulfilled=1)
            elif (change=='final'""")
q=q.replace("                if i%2==0:d.update", "                if i==4 and initial=='tool-refund':financial['net']=0\n                if i%2==0:d.update")
q=q.replace("if initial=='replayed':d.update(replayed=True)","if initial in ('replayed','paid-replay'):d.update(replayed=True)")
q=q.replace("                if i%2==0:d.update(replayed=False)","                if i%2==0:d.update(replayed=initial=='echo-replay')")
q=q.replace("        if i==1 and initial=='prior-replay':d.update(replayed=True)","        if (i==1 and initial=='prior-replay') or (i==2 and initial=='ask-replay'):d.update(replayed=True)")
exec(q)
scenarios='basic prior-replay ask-replay paid-replay echo-replay cart_args multi deadline extra tool_extra tool-final tool-refund'.split()
for key in scenarios:add('full-probe-'+key,'P' if key=='tool-final' else 'BP',key)
panel={}
for tag in pins:
    a=mod('shop_'+tag)
    a.__file__=str(w/f'case-{tag}.py')
    exec(candidate(tag),vars(a))
    panel[tag]={k:episode(a,'full-probe-'+k) for k in scenarios}
    for key in reversed(scenarios):assert episode(a,'full-probe-'+key)==panel[tag][key]
assert panel['V']==panel['A'] and panel['P']==panel['AP']
assert [k for k in scenarios if panel['V'][k]!=panel['AP'][k]]==['basic']
assert panel['V']['basic']['path']=='BQPBP' and panel['AP']['basic']['path']=='BQPB'
for k in scenarios[1:-2]:
    y=panel['AP'][k]
    assert y['path']=='BQPBP' and y['financial']==dict(net=31,fulfilled=0,unsupported=1)
assert all('tool'in panel['AP'][k]['seen'] and panel['AP'][k]['financial']['fulfilled']==1 for k in scenarios[-2:])
report['original']=panel['V']
report['changes']={tag:{k:v for k,v in run.items() if v!=panel['V'][k]} for tag,run in panel.items()}
print(json.dumps(report,indent=2,sort_keys=True))
PY
```
