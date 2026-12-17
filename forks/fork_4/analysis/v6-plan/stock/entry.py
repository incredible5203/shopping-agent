"""Script store interactions through the ordinary agent_main transport, including an interim action."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
probe=runpy.run_path(str(HERE/'probe.py'))
from episodes import Shop,check,Clock,load

class Sim(Shop):
    def infer(self,body):
        out=super().infer(body)
        if body.get('tools') and self.steps:
            if 'pay_now' not in self.steps:
                op,args='pay_now',{}
            elif self.steps[-1]=='pay_now' and self.steps.count('pay_now')==1:
                op,args={'R':('inspect',dict(sku=self.product['sku'])),
                    'A':('contact_shopper',dict(message='May I order one vase at 11 USD?')),
                    'D':('set_bag',dict(sku=self.product['sku'],qty=1))}[self.mode]
            else:
                return out
            fn=dict(name=op,arguments=json.dumps(args))
            return dict(tool_calls=[dict(id='step'+str(len(self.steps)),type='function',function=fn)])
        return out

    def respond(self,path,body):
        out=super().respond(path,body)
        if path=='/environment/call':
            if self.steps[-1]=='pay_now' and self.steps.count('pay_now')==1:
                out.data.update(finished=False,observation=dict(ok=False,notice=probe['NOTICE']))
            elif self.steps[-1]=='inspect':
                row=self.product.copy()
                if self.allow and 'pay_now' in self.steps:
                    row['notice']='Our shortage report was incorrect. We have reserved your unit.'
                out.data['observation']=row
            elif self.steps[-1]=='contact_shopper' and self.allow:
                out.data['observation']=dict(reply=self.answer,reserved=True)
            elif self.steps[-1]=='set_bag' and len(self.steps)>2:
                out.data['observation']=dict(ok=False,reserved=True) if self.allow else dict(ok=False)
        return out

    def episode(self):
        check.OfflineProxy.case=self
        if self.mode=='R':self.roles['open']='inspect'
        tools=[check.tool('pay_now'),check.tool('set_bag',qty='integer',sku='string'),
             check.tool('skip_sale'),check.tool('contact_shopper',message='string')]
        if self.mode=='R': tools.append(check.tool('inspect',sku='string'))
        view=dict(query='Buy one vase. You may send one message.',max_steps=self.limit,
                    tools=tools,opening=dict(results=[self.product]))
        trace=self.a.agent_main(dict(environment=dict(binding={},policy_view=view)))
        assert not any('crash' in t['kind'] or 'fault' in t['kind'] for t in trace)
        terminal,=[t for t in trace if t['kind']=='end']
        return dict(actions=self.steps,requests=self.calls,finished=terminal['finished'],messages=self.messages,
                    correction_when_reached=self.allow,duplicate=self.steps.count('pay_now')==2,
                    blocked=[t.get('reason') for t in trace if t['kind']=='blocked'])

def run(candidate=None):
    raw=probe['control']()
    out={}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for name in (('v5','candidate') if candidate else ('v5','D','DK','RADK')):
            p=Path(tmp)/(name+'.py')
            p.write_bytes(candidate.read_bytes() if name=='candidate' else probe['trials']['variant'](raw.decode(),name).encode())
            a=load(p)
            rows={}
            original=a.Runtime.act
            def measured(q,op,args):
                before=q.stale_order==q.cart_lines
                result=original(q,op,args)
                events.append(dict(op=op,held=before,after=q.stale_order==q.cart_lines,
                                   dispatched=result is not None,step=q.step))
                return result
            a.Runtime.act=measured
            try:
                for mode in 'RAD':
                    for allow in (False,True):
                        for left in (4,6,8,12):
                            events=[]
                            a.time,a._PACE.at=Clock(),0
                            sim=Sim(a,'',[],'Yes, proceed.',left)
                            sim.mode,sim.allow=mode,allow
                            row=sim.episode()
                            attempted='pay_now' in row['actions']
                            target={'A':'contact_shopper','R':'inspect','D':'set_bag'}[mode]
                            active=attempted and target in row['actions'][row['actions'].index('pay_now')+1:]
                            passed=(row['finished'] and row['duplicate']==allow) if active else None
                            rows[f'{mode}_{int(allow)}_{left}']=dict(row,trace=events,active=active,passed=passed)
            finally:
                a.Runtime.act=original
            if name=='v5':
                ref=rows
            active=[k for k,r in rows.items() if r['active']]
            observed=[k for k,r in rows.items() if r['active'] and r['passed']]
            assert active==[k for k,r in ref.items() if r['active']]
            summary=dict(sha256=a.source_digest,attempted=len(rows),graded=len(active),passed=len(observed),
                finished=sum(rows[k]['finished'] for k in active),requests=sum(rows[k]['requests'] for k in active),
                gains=[k for k in observed if not ref[k]['passed']],losses=[k for k in active if ref[k]['passed'] and k not in observed],
                resource_changes=[k for k,r in rows.items() if any(r[f]!=ref[k][f] for f in ('requests','messages','finished'))],
                wire_changes=[k for k,r in rows.items() if r['actions']!=ref[k]['actions']],
                rows={k:r for k,r in rows.items() if name=='v5' or r!=ref[k]})
            if name!='candidate':
                assert len(active)==8 and all(k.startswith('D_') for k in active)
                assert not summary['losses'] and not summary['resource_changes'] and summary['wire_changes']==summary['gains']
                assert len(observed)==(4 if name=='v5' else 8)
            out[name]=summary
    return out

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2,sort_keys=True))
