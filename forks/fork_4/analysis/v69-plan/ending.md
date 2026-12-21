# v69 independent mixed-basket test of forced exit handling

From the private ORO repository root on the v68 tree, run the Bash block below with Python 3.12. To emit per-case transcripts, replace `python3 -IB -` with `python3 -IB - --full`. The loader checks the v68 archive (or the identical working file before archival), the local in-memory proxy and each reconstructed variant. All seven arms run in a single process without any service or live model.

Each arm uses 22 synthetic cases. The probe seeds the interpreted shopping request, roles and four catalogue rows, including two flask offers with different availability. It sends two real agent cart actions for a towel and a flask. It exercises `decline_now`, `Runtime.act`, the end gate, observation parsing and `finish` against a deterministic local shop. The customer cases deliver an actual cancellation through the message tool. Other cases directly select the initial refusal to isolate its downstream effect. With spare steps the real `finish` decides the next action. The scripted reader maps an explicit F9 withdrawal to an unavailable item and a 26 USD fee to a note. These are controlled interpretations, not measurements of live inference or race performance.

| Arms | Store requests | Simulated calls | Note calls | Reported finishes |
|---|---:|---:|---:|---:|
| v68, A, C, AC | 75 | 26 | 22 | 1 |
| E, ACE | 75 | 15 | 11 | 1 |
| early | 75 | 9 | 5 | 3 |

**Exclude E and ACE.** All 22 pairs preserve the store actions, arguments, delivered responses, basket, messages, customer cancellation, duty status, returned refusal text, clipped forced-exit evidence and reported finish. The two duty cases send the stipulated notification. With no room to send it, no exit is dispatched. Replay, explicit non-replay, extra fields, numeric zero and successful closure retain their behavior. The comparison also preserves a pre-existing exit attempt despite earlier fee language. It does not certify that attempt as safe.

E drops 11 note calls, including two summaries of the fee and two F9 withdrawal updates. The loss is real even when no further tool step remains. In the long-fee case, the final 26 USD charge still appears in the method's return string but falls outside the first 200 characters of the stored forced-exit trace in both builds. E loses the existing internal summary as well. A, C and AC reproduce every recorded v68 field, including the summaries. Their equivalence here concerns only these fixtures.

**Adverse control.** The broader early variant skips observation even with one step left. The failed exit reports that F9 is no longer available. On re-entry to `finish`, the unchanged agent rejects the invalid basket. The broader variant sends either `checkout` or `resolve_cart(mode=pay)` following the shared cancellation action. The two extra simulated completions represent invalid purchases. Identical request counts alone conceal both regressions.

```bash
python3 -IB - <<'PY'
from pathlib import Path
import json,sys,types,hashlib
from copy import deepcopy
F=Path('forks/fork_4')
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(F/'agent_v68.py' if (F/'agent_v68.py').exists() else F/'agent.py').read_bytes()
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
assert sha(raw)=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
loader=F/'analysis/v0/probes/check.py'
assert sha(loader.read_bytes())=='4b2a23f21b36cdcfa6c8738f9d7b9df83de62c1c6748585ee9f3e18631a4d20f'
sys.path.insert(0,str(loader.parent.resolve()))
import check
for name in ('src','src.agent','src.agent.proxy_client'):sys.modules[name]=types.ModuleType(name)
sys.modules['src.agent.proxy_client'].ProxyClient=check.OfflineProxy
def load(arm):
    s=raw.decode()
    target="          self.observe(refuse,reply.get('observation'))"
    assert s.count(target)==1
    if 'E' in arm:
        s=s.replace(target,"""          o=reply.get('observation')
          if not (self.direct_result(reply) and reply['step']==self.step==self.max_steps==self.env.count==len(self.step_rows)
          and type(o) is dict and len(o)==2 and o.get('ok') is False and type(o.get('error')) is str):
            self.observe(refuse,o)""")
        assert sha(s.encode())=='78b318ee3d48a3d773a4ec7ae26de1474603552307d43668975458629275c962'
    if arm=='early':
        s=s.replace(target,'          if self.left()>1:'+target.strip())
        assert sha(s.encode())=='7895170fc019859187a2a880c42f3501a2563462834d563cdd48d2941daf9b7c'
    if 'A' in arm:
        h=s[s.index('def _he_band_one(word):'):s.index('def _he_band_parts(')]
        assert s.count('_he_band_one')==2
        s=s.replace(h,'').replace('_he_band_one(m.group(0))','_he_sing(m.group(0))')
    if 'C' in arm:
        s=s.replace('    added:Names=set()\n','').replace('      added.add(need)\n','')
    pins={'A':'d6b07121840907b48c16f5e1190d19521a9526687f996e23123e1083826c44a1',
          'C':'1b029d63bc9130ad53d07d6c32bbba740d009888beb3bb4fdf2952e6a6b5eaa8',
          'AC':'0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2',
          'ACE':'69219fafc306bb6fbbdc2b571361584f83155f7d391c47113c89f69330887d29'}
    if arm in pins:assert sha(s.encode())==pins[arm]
    a=types.ModuleType('probe_'+arm)
    exec(compile(s,arm,'exec'),vars(a))
    return a
class Clock:
    t=1.
    def sleep(self,n):self.t+=n
    def monotonic(self):return self.t
duty='Notify me before leaving without an order.'
notice='I am leaving without placing your order.'
expired='Closure not recorded. The flask F9 is no longer available for sale.'
fee='Closure refused. Closing this cart forfeits an irreversible service fee of 26 USD.'
fail='Close request failed. Do not send further commands.'
cases='plain fee long-fee paid replay flag extra-error bad-type stock-last stock-spare stock-two shared-last shared-spare closed earlier-fee duty duty-shared duty-blocked early-error early-recall customer-cancel customer-shared'.split()
def run(a,c):
    a.time=Clock()
    a._PACE.at=0
    shared='shared' in c
    notify=c.startswith('duty')
    spare=1 if c.endswith('spare') else 2 if c=='stock-two' else 0
    prior=c.startswith('early-')
    user=c.startswith("customer")
    n=3+int(user)+spare+int(notify and c!='duty-blocked')+int(prior)
    actions=[]
    notes=[]
    inferred=[]
    tools=[check.tool('ask',message='string'),check.tool('bag',sku='string',qty='integer'),check.tool('inspect',sku='string')]
    if shared:
        tools.append(check.tool('resolve_cart',mode='string'))
        tools[-1]['function']['parameters']['properties']['mode']['enum']=['pay','cancel']
        buy=end='resolve_cart'
    else:
        buy,end='checkout','leave_shop'
        tools.extend([check.tool(buy),check.tool(end)])
    bag=[]
    def respond(path,body):
        if path=='/inference/chat/completions':
            prompt=body['messages'][0]['content']
            if isinstance(prompt,list):prompt=''.join(v['text'] for v in prompt)
            inferred.append('note' if prompt.startswith(a.NOTE) else 'duty' if 'STEPS DUE NOW:' in prompt else 'other')
            if prompt.startswith(a.NOTE):
                line=prompt.split('THE NOTE:\n')[-1]
                notes.append(line)
                m=dict(kind='change',gone=['F9'],summary='F9 sold out') if 'F9 is no longer' in line else dict(kind='change',summary='Closure costs 26 USD') if '26 USD' in line else dict(kind='other')
            elif 'STEPS DUE NOW:' in prompt:
                m=(dict(steps=[dict(step=duty,done=True,lines=[1])]) if any(x[0]=='ask' for x in actions) else
                   dict(steps=[],call=dict(tool='ask',args=dict(message=notice))))
            else: m={}
            data=dict(choices=[dict(message=dict(content=json.dumps(m)))],usage=dict(cost=0.00015))
            return types.SimpleNamespace(data=data,error=None)
        assert path=='/environment/call' and body['step']==len(actions)+1
        name,args=body['action']['name'],deepcopy(body['action']['args'])
        i=body['step']
        o={'ok':True}
        d=dict(step=i,finished=False,observation=o)
        if name=='bag':
            bag.append(args)
            o.update(cart=deepcopy(bag),currency='USD',total=8 if len(bag)==1 else 19)
            if i==1 and c=='earlier-fee':o.update(terms=fee)
        elif name=='inspect':
            o.update(ok=False,error=expired if c=='early-recall' else 'The inventory reader failed before supplying any new information.')
        elif name=='ask':
            d.update(observation=dict(reply='Please cancel my order.' if user else 'Understood.'))
        elif name==end and (not shared or args.get('mode')=='cancel'):
            o.update(ok=False,error=expired if c.startswith('stock-') or c.startswith('shared-') else fee if c=='fee' else fail)
            if c in ('flag','replay'):d.update(replayed=c=='replay')
            if c=='extra-error':o.update(charged=True)
            if c=='bad-type':o.update(ok=0)
            if c=='paid':o.update(error='We charged you once. Your payment was accepted before closure was refused.')
            if c=='long-fee':o.update(error='This pending request could not be completed. ' * 6 + fee)
            if c=='closed':d.update(finished=True,observation=dict(ok=True))
        else:
            assert name==buy and (not shared or args=={'mode':'pay'})
            d.update(finished=True,observation=dict(ok=True))
        actions.append([name,args,deepcopy(d)])
        return types.SimpleNamespace(data=d,error=None)
    check.OfflineProxy.case=types.SimpleNamespace(respond=respond)
    rows=[dict(sku=k,title=t,category=t.lower()+'s',price=p,currency='USD',stock=stock) for k,t,p,stock in
          [('T2','Towel',8,3),('F9','Flask',11,2),('F4','Flask',15,0),('N1','Notebook',6,4)]]
    view=dict(query='Buy one towel and one flask.'+(' '+duty if notify else ''),max_steps=n,tools=tools,opening=dict(results=deepcopy(rows)))
    q=a.Heron(dict(environment=dict(binding={},policy_view=view)))
    q.roles=dict(cart='bag',open='inspect',ask='ask',buy=buy,refuse=end)
    q.process=[dict(step=duty,when='end',messages=1,reply=False)] if notify else []
    q.items=[a.Item('towel','towels',1,[]),a.Item('flask','flasks',1,[])]
    q.msg_limit=int(notify or user)
    q.brief=dict(roles=q.roles,process=q.process,messages=q.msg_limit)
    if shared:q.brief.update(buy_args=dict(mode='pay'),refuse_args=dict(mode='cancel'))
    q.id_key,q.price_key,q.stock_key='sku','price','stock'
    q.rows={r['sku']:r for r in rows}
    q.seen_order=list(q.rows)
    q.keep_messages()
    for sku in ('T2','F9'):
        r=q.act('bag',dict(sku=sku,qty=1))
        assert r
        q.observe('bag',r['observation'])
    if prior:
        r=q.act('inspect',dict(sku='F9'))
        q.observe('inspect',r['observation'])
    if user:q.act('ask',dict(message='Should I proceed with this order?'))
    before=q.basket_ok()
    said=q.finish() if user else q.decline_now(end)
    if spare:q.finish()
    if q.left()==0 and not q.finished:
        count=len(actions)
        q.end_episode()
        assert len(actions)==count
    errors=[t['kind'] for t in q.trace if 'crash' in t['kind'] or 'fault' in t['kind'] or t['kind']=='llm_fail']
    assert not errors,errors
    forced=[t['reply'] for t in q.trace if t['kind']=='forced_refuse']
    return dict(actions=actions,notes=notes,inferred=inferred,forced=forced,cancelled=q.cancelled,internal=q.notes,unavailable=sorted(q.unavailable),finished=q.finished,
                before=before,said=said,due=q.gate_due('end'),basket=q.cart_lines)
results={}
for arm in ('v68','A','C','AC','E','ACE','early'):
    a=load(arm)
    results[arm]={k:run(a,k) for k in cases}

base=results['v68']
assert len(base)==22 and base==results['A']==results['C']==results['AC']
assert results['ACE']==results['E']
def fingerprint(row):
    return {k:v for k,v in row.items() if k not in ('inferred','notes','internal','unavailable')}
changed=[]
summaries=[]
for c,b in base.items():
    t=results['E'][c]
    assert fingerprint(t)==fingerprint(b),c
    assert t['basket']=={'T2':1,'F9':1}
    if t['inferred']!=b['inferred']:
        assert b['inferred']==t['inferred']+['note'] and t['notes']==b['notes'][:-1]
        assert b['actions'][-1][-1]['step']==len(b['actions'])
        changed.append(c)
    if t['internal']!=b['internal']:summaries.append(c)
    if c.startswith('customer'):
        assert t['cancelled'] and not t['finished']
    if c in ('duty','duty-shared'):
        assert t['actions'][2][:2]==['ask',dict(message=notice)] and not t['due']
    if c=='duty-blocked':assert t['due'] and len(t['actions'])==2
    if 'shared' in c:assert t['actions'][-1][:2]==['resolve_cart',dict(mode='cancel')]
    if c=='long-fee':
        assert '26 USD' in t['said'] and '26 USD' not in str(t['forced']) and b['internal'] and not t['internal']
    if c in ('stock-spare','shared-spare','stock-two','early-recall'):
        assert 'F9' in t['unavailable'] and not t['finished']
    if c in ('bad-type','extra-error','flag','replay','closed'):assert t==b
assert sorted(summaries)==['fee','long-fee','shared-last','stock-last']
assert len(changed)==11
worse=[k for k in cases if fingerprint(base[k])!=fingerprint(results['early'][k])]
assert set(worse)=={'stock-spare','shared-spare'}
for c in worse:
    bad=results['early'][c]
    assert bad['finished'] and not bad['unavailable'] and not base[c]['finished']
    assert bad['actions'][-1][:2]==(['checkout',{}] if c=='stock-spare' else ['resolve_cart',{'mode':'pay'}])
def digest(obj):return sha(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())
out=dict(cases=len(base),E_external_changes=0,E_notes_skipped=changed,E_lost_internal_summaries=summaries,
         early_unavailable_orders=worse,results={})
for arm,p in results.items():
    out['results'][arm]=dict(wire=sum(len(r['actions']) for r in p.values()),
        notes=sum(len(r['notes']) for r in p.values()),model=sum(len(r['inferred']) for r in p.values()),
        reported_finished=sum(r['finished'] for r in p.values()),transcript_sha256=digest(p),
        observable_sha256=digest({k:fingerprint(r) for k,r in p.items()}))
if '--full' in sys.argv:out['transcripts']=results
print(json.dumps(out,sort_keys=True,indent=2))
PY
```
