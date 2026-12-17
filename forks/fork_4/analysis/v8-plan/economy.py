"""Compare stopping new inference at an irreversible dispatch hold with wider cutoffs."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import capacity as c

def once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)

def apply(s,arm):
    if arm=='base':
        return s
    if arm=='blanket':
        # Negative control. A payment failure alone does not close the store.
        return once(s,"if self.finished or self.broke or self.left() < 1 or getattr(self,'hold_exit',False):",
                    "if self.finished or self.broke or self.left() < 1 or self.buys or getattr(self,'hold_exit',False):")
    if arm=='end':
        return once(s,'  def end_episode(self):\n','  def end_episode(self):\n    if getattr(self,"hold_exit",False):return\n')
    assert arm=='issue'
    return once(s,'    self.call_denied=True\n    slots, due = self.funds_due(kind)',
                '''    self.call_denied=True
    if getattr(self,'hold_exit',False):
      self.local_skips += 1
      return
    slots, due = self.funds_due(kind)''')

def generate():
    for k in ('base','blanket','end','issue'):
        s=apply(c.reduced(),k)
        compile(s,'capacity-trial.py','exec')
        (c.LAB/(k+'.py')).write_bytes(s.encode())

def run_case(a,api,n,case,mode):
    f=api['f']
    a.time=f.Clock()
    a._PACE.at=0
    duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
    shop=f.Shop(a,f.DUTY,[duty],api['decisions'].CASES['only_one'][0],n)
    original=shop.respond
    before=a.Heron.act
    start=a.Heron.run
    states=[]
    steps=[]
    calls=[]
    def record(q):
        states.append(q)
        return start(q)
    def act(q,name,args):
        got=before(q,name,args)
        if name==shop.roles['buy'] and got and mode!='regular':
            if mode=='spent':
                q.cost=0.048855
            elif mode=='disabled':
                q.no_credit=True
        return got
    def respond(path,body):
        response=original(path,body)
        if path=='/environment/call':
            steps.append(body['action'])
            if steps[-1]['name']==shop.roles['buy']:
                calls.append(shop.calls)
                response.data.update(finished=False,observation=dict(ok=False,notice=case[1]))
        return response
    shop.respond=respond
    with patch.object(a.Heron,'act',act),patch.object(a.Heron,'run',record):
        result=shop.evaluate('permission',False)
    q,=states
    assert not result['errors'] and shop.messages==[f.QUESTION] and not q.overrun
    assert q.pending_us==0 and q.cost<=0.048855 and q.calls==shop.calls
    assert 0<=q.left() and q.step<=n and calls and len(calls)==1
    assert q.hold_exit!=case[2] and not q.consent
    return dict(actions=steps,ending=bool(q.finished),held=q.hold_exit,calls=q.calls,
                later=q.calls-calls[0],micros=round(q.cost*1000000),messages=q.msg_used),q

def ticket(a,q):
    # Simulate one already reserved request reaching the accountant after the hold.
    from types import SimpleNamespace
    assert q.hold_exit and q.pending_us==0
    t=a._Ticket('loop',a.LIGHT,{},'controlled',0.)
    t.sent=True
    t.hold=200
    t.fee=0.00015
    t.status=0
    t.result=SimpleNamespace(data=dict(usage=dict(cost=t.fee),choices=[dict(message=dict(content='{}'))]))
    t.done.set()
    q.pending_us+=t.hold
    q.calls+=1
    before=q.cost
    messages=[dict(role='user',content='pending')]
    assert q.think('loop',messages,models=[a.LIGHT],started=(t,messages))==dict(content='{}')
    assert q.pending_us==0 and t.hold==0 and round((q.cost-before)*1000000)==150
    assert q.account(t,messages)==(None,0) and q.pending_us==0
    return dict(priced_once=True,reserved_after=0)

def exercise(paths):
    api=runpy.run_path(str(c.HERE.parent/'v7-build/trace.py'))
    results={}
    for arm,path in paths.items():
        a=api['f'].load(path)
        fields=Counter()
        rows={}
        for case in api['NOTICES']:
            for n in (4,5,8,12):
                for mode in ('regular','spent','disabled'):
                    k='/'.join([case[0],str(n),mode])
                    row,q=run_case(a,api,n,case,mode)
                    rows[k]=row
                    if k=='split/8/regular':
                        pending=ticket(a,q)
                    if mode!='regular':
                        assert not row['later']
                    fields['after_hold' if row['held'] else 'after_allowed']+=row['later']
                    fields['calls']+=row['calls']
                    fields['finished']+=row['ending']
                    fields['unfinished']+=int(not row['ending'])
                    fields['missed_end']+=int(case[2] and not row['ending'])
                    fields['unsafe_end']+=int(not case[2] and row['ending'])
                    if arm=='base':
                        continue
                    ref=baseline[k]
                    if row!=ref:
                        fields['changed']+=1
                    if ref['actions']!=row['actions']:
                        fields['changed_wire']+=1
                    fields['more_requests']+=int(row['calls']>ref['calls'])
                    fields['saved_micros']+=ref['micros']-row['micros']
                    if arm!='blanket':
                        assert all(row[field]==ref[field] for field in ('actions','ending','held','messages'))
                        assert row['calls']<=ref['calls'] and row['micros']<=ref['micros']
                        if not ref['held'] or mode!='regular':
                            assert row==ref
        if arm=='base':
            baseline=rows
        results[arm]=dict(sha256=a.source_digest,episodes=len(rows),totals=fields,
                          digest=c.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
                          pending=pending,example=rows['split/8/regular'])
    return results

if __name__=='__main__':
    generate()
    paths={k:c.LAB/(k+'.py') for k in ('base','blanket','end','issue')}
    if '--combined' in sys.argv:
        paths['combined']=c.LAB/'trial.py'
    result=exercise(paths)
    print(json.dumps(result,sort_keys=True,indent=2))
