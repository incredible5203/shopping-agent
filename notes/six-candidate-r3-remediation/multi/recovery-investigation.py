import json,sys
from pathlib import Path
sys.path[:0]=[str(Path('tests').resolve())]
import pytest
from test_multi_v2_remediation import execute,load
from round4_cart_world import CartWorld,cart_contract
for name in ['agent.py','alternate.py']:
 for mode in ['cart_stockout','purchase_rejection']:
  module=load(name); states=[]
  clsname='CandidateTable' if name=='agent.py' else 'FrontierLedger'
  cls=getattr(module,clsname)
  class Capture(cls):
   def __init__(self,*args,**kw):super().__init__(*args,**kw);states.append(self)
  setattr(module,clsname,Capture)
  world=CartWorld(mode)
  with pytest.MonkeyPatch.context() as monkeypatch:
   proxy,events=execute(monkeypatch,world,lambda c:cart_contract('multi_optimizer',world,c),module=module)
  state=states[0]
  print(json.dumps({'source':name,'mode':mode,'calls':world.calls,'events':events,
   'quotes':str(state.quotes),'quote_failures':str(getattr(state,'quote_failures',getattr(state,'failed_measurements',None))),
   'unusable':str(getattr(state,'unusable_costs',getattr(state,'exhausted_quotes',None))),
   'declined':str(getattr(state,'refused_selections',getattr(state,'declined_selections',None)))},default=str))
