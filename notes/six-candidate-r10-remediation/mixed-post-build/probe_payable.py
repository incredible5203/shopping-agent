"""Read-only native-state diagnosis of the protected exact-payable regression."""
from __future__ import annotations

import copy
import hashlib
import inspect
import json
from pathlib import Path
import sys

import pytest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tests'))
import test_mixed_r3_remediation as T


def run(filename,name,path,reply):
    states=[];events=[]
    host=T.A if name=='X0' else T.B
    loader=host.load
    def loaded(actual_path):
        module=loader(actual_path);base=module.LivePlan if name=='X0' else module.TransactionWorkflow
        method='permission_source_ownership' if name=='X0' else 'transaction_obligations'
        bound_name='reply_budget_bounds' if name=='X0' else 'source_limits'
        original=getattr(base,method)
        class Capture(base):
            def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
        def trace(self,source,literal,direction):
            before=copy.deepcopy(getattr(self,bound_name));result=original(self,source,literal,direction)
            if before!=getattr(self,bound_name):
                events.append({'caller':inspect.currentframe().f_back.f_code.co_name,'source':source,'literal':literal,'direction':direction,'return':result,'before':[(str(key),value) for key,value in before.items()],'after':[(str(key),copy.deepcopy(value)) for key,value in getattr(self,bound_name).items()]})
            return result
        setattr(Capture,method,trace)
        setattr(module,'LivePlan' if name=='X0' else 'TransactionWorkflow',Capture)
        return module
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(host,'load',loaded)
        if name=='X0':
            class World(T.A.SuiteWorld):
                def compile(self,snapshot):
                    proposal=super().compile(snapshot);T.attach(proposal,snapshot,filename);return proposal
            world=World(shopper=T.A.Shopper(revise_budget=False,approve=reply))
            module,dialogue,telemetry=T.A.run(world,path=path);error=None
        else:
            world=T.B.SuiteWorld(generic=True,shopper=T.B.Shopper(approve=reply),hooks=[lambda w,s,p:T.attach(p,s,filename)])
            module,dialogue,telemetry,error,_=T.B.run(world,path=path)
    state=states[-1];documents=state.sources if name=='X0' else state.documents
    if name=='X0':
        details={'independent':state.reply_independent_obligations,'pending':state.pending_reply_conditions,'bounds':[(str(key),value) for key,value in state.reply_budget_bounds.items()],'monetary_debt':state.money_uncertainties,'interpretations':state.reply_interpretations,'completed':state.engine.completed}
        lines=state.cart or state.procedure_attempt_lines.get('approval',[])
        details['payable_allowed']=copy.deepcopy(state).strict_payable_allowed(lines)
        details['final_guard']=copy.deepcopy(state).guard('buy',{'product_id':'L02'},steps_left=20)
    else:
        details={'independent':state.selection_arguments,'pending':state.pending,'bounds':[(str(key),value) for key,value in state.source_limits.items()],'monetary_debt':state.financial_unknown,'commitments':state.response_commitments,'completed':state.duties_done}
        lines=next((document['action'].get('lines',[]) for document in reversed(list(documents.values())) if document.get('action',{}).get('question',{}).get('kind')=='approval'),[])
        details['payable_allowed']=copy.deepcopy(state).payable_bounds(lines)
    return {'candidate':name,'target':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'reply':reply,'bought':world.bought,'finished':world.finished,'error':error,'calls':world.calls,'sources':documents,'native_bounds_created':events,'state':details}


def main():
    rows=[]
    for mode in ['source','artifact']:
        for filename,name in [('agent.py','X0'),('alternate.py','X1')]:
            path=ROOT/'implementations/mixed_adaptive'/filename if mode=='source' else ROOT/'miners/03_mixed_adaptive'/('agent.py' if name=='X0' else 'agent_v1.py')
            for reply in ['Yes, 2400 US cents is fine.','Yes, 30 credits is fine.']:
                row=run(filename,name,path,reply);rows.append(row)
                print(json.dumps({key:row[key] for key in ['candidate','target','sha256','reply','bought','finished','error']}|{'payable_allowed':row['state']['payable_allowed'],'native_bounds_created':row['native_bounds_created']},ensure_ascii=False),flush=True)
    (HERE/'payable-state.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2,default=str)+'\n')


if __name__=='__main__':main()
