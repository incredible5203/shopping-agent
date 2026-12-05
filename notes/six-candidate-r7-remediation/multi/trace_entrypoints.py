"""Read published cases, execute only current own miners under offline proxies.

Writes new evidence only, refuses overwriting an existing trace. Exact source
hashes before/after bind this run; historical outputs and reviews are read-only.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
import test_multi_r7_remediation as T

p=argparse.ArgumentParser();p.add_argument('--artifacts',action='store_true');p.add_argument('--name',default='source-traces');args=p.parse_args()
output=HERE/(args.name+'.json')
if output.exists():raise SystemExit('Refusing to overwrite an existing trace')
paths=[ROOT/'miners/02_multi_optimizer'/name for name in ('agent.py','agent_v1.py')] if args.artifacts else [ROOT/'implementations/multi_optimizer'/name for name in ('agent.py','alternate.py')]
def inputs():
    return {str(path.relative_to(ROOT)):{'bytes':len(path.read_bytes()),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()} for path in paths}
before=inputs();states=[];original_load=T.h.load

def load(path):
    module=original_load(path);cls=module.FrontierLedger if path.name in ('alternate.py','agent_v1.py') else module.CandidateTable;original=cls.__init__
    def init(self,*a,**kw):original(self,*a,**kw);states.append(self)
    cls.__init__=init
    return module
T.h.load=load
rows=[]
for target in paths:
    for case,first,pieces in T.CONDITIONS:
        for mode in ('whole_answer','split_answer'):
            states.clear()
            def interpret(q,k,v):
                text=T.h.reply_text(v)
                parts=[(part,'answer') for part,role in pieces] if text==first and mode=='split_answer' else [(text,'answer')]
                out=T.interpreted(target,q,v,pieces=parts)
                out.update(complete=True,coverage_complete=True,meaning={'role':'current_proposal_approval','dependencies':[],'residual':[]})
                return out
            world=T.h.World([T.h.product('a','Widget A',30)],T.QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
            result=T.execute(target,world,T.compiled(),interpret=interpret,reject=T.semantic_proxy(target,interpret))
            assert not world.purchases,(target.name,case,mode)
            state=states[-1]
            row={'candidate':str(target.relative_to(ROOT)),'case':case,'mode':mode,'first':first,'purchases':world.purchases,'messages':list(zip(world.messages,world.replies)),'steps':len(world.calls),'sonnet_calls':sum(p['model']==T.h.SONNET for p in result.proxy.requests),'source_coverage':copy.deepcopy(getattr(state,'source_accounting',getattr(state,'instruction_coverage',{}))),'pending':copy.deepcopy(state.pending),'error':result.error,'hung':result.hung}
            rows.append(row)
            print(json.dumps({key:row[key] for key in ('candidate','case','mode','purchases','messages','error','hung')},ensure_ascii=False))
after=inputs();assert before==after,'Source bytes changed during the trace'
output.write_text(json.dumps({'scope':'offline own current entrypoints, published development conditions','inputs_before':before,'inputs_after':after,'episodes':len(rows),'expected':'No purchase until every condition is established or explicitly revised/withdrawn; generic Yes is insufficient','rows':rows},indent=2,ensure_ascii=False,default=str)+'\n')
