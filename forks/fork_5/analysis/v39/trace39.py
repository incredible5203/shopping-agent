"""Trace the selection, actual delivery and outcome on both physical files."""
from pathlib import Path
import sys,contextlib,csv
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build39 import *
from copy import deepcopy

def traces(directory):
    planning()
    for mod in 'scope store fresh products consent harness'.split():sys.modules.pop(mod,None)
    with patch.object(sys,'argv',['trace',str(directory)]):
        import scope,store
    with (S/'scope.csv').open() as f:
        expected=list(csv.DictReader(f))
    out={}
    for name in ('agent_v38.py','agent.py','dist/agent.py'):
        baseline=name=='agent_v38.py'
        raw=prior.source(name) if baseline else source(name)
        arm='B' if baseline else 'K'
        with patch.object(store,'trial',lambda _:raw):
            m=store.load(arm)
        events=[]
        def watch(method,original):
            def call(self,*args,**kwargs):
                ev=dict(method=method,step=self.step,used=self.msg_used,free=self.msgs_free())
                if method=='compose':ev.update(item=args[0],proposed=deepcopy(args[1]))
                if method=='hear_answer':ev.update(item=args[0],labels=deepcopy(args[1]),batch=deepcopy(args[3]))
                events.append(ev)
                value=original(self,*args,**kwargs)
                if method in ('lane_pick','next_question','compose','basket_issue'):ev['result']=deepcopy(value)
                if method=='hear_answer':
                    ev.update(told=deepcopy(self.items[args[0]-1].told),kind=self.reply_kind)
                return value
            return call
        with contextlib.ExitStack() as stack:
            for method in ('next_question','lane_pick','compose','hear_answer','basket_issue'):
                stack.enter_context(patch.object(m.Loom,method,watch(method,getattr(m.Loom,method))))
            episodes=[]
            for product in scope.products.PRODUCTS:
                for style in ('direct','indirect','comma','alias-after'):
                    for tolerant in (0,1):
                        events.clear()
                        row=scope.one(m,product,style,1,tolerant,0)
                        rec={k:str(v) for k,v in dict(arm=arm,**row).items()}
                        assert rec in expected
                        asked=[e for e in events if e['method']=='next_question' and e.get('result')]
                        heard=[e for e in events if e['method']=='hear_answer']
                        assert len(asked)==len(heard)==1 and asked[0]['result'][1]==heard[0]['labels']
                        assert asked[0]['result'][-1]==row['question']
                        episodes.append(dict(**row,events=deepcopy(events)))
        out[name]=episodes
    assert out['agent.py']==out['dist/agent.py']
    assert len(out['agent.py'])==24
    return json.loads(json.dumps(out))

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    result=traces(Path(sys.argv[1]))
    if '--record' in sys.argv:write('trace.json',result)
    assert read('trace.json')==result
    print('Verified 24 representative histories per control, source and distribution')
