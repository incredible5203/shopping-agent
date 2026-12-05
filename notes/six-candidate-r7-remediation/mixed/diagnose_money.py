"""Read-only runtime instrumentation for the R3 scoped money regression."""
import json
from pathlib import Path
import sys
import pytest
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tests'))
import test_mixed_r3_remediation as T
TRACE=[]
original=T.common7.load
def load(path):
    module=original(path)
    for name in ('permission_source_ownership','permission_outline','scoped_model_reply','strict_payable_allowed'):
        method=getattr(module.LivePlan,name)
        def wrapped(self,*args,_name=name,_method=method,**kwargs):
            value=_method(self,*args,**kwargs)
            TRACE.append({'name':_name,'args':args,'result':value,'budget_bounds':self.reply_budget_bounds,'cost':str(self.current_cost(self.cart))})
            return value
        setattr(module.LivePlan,name,wrapped)
    return module
with pytest.MonkeyPatch.context() as monkeypatch:
    monkeypatch.setattr(T.common7,'load',load)
    world=T.cart('agent.py',monkeypatch,'Yes, 30 credits is fine.')
print(json.dumps({'bought':world.bought,'calls':world.calls,'trace':TRACE},default=str,indent=2))
