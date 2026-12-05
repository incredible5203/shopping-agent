import json,sys
sys.path[:0]=['tests','notes/wesley-six-candidate-r4-assessment/mixed']
import pytest
from test_mixed_r3_remediation import cart,target,common7
for filename in ['agent.py','alternate.py']:
 mp=pytest.MonkeyPatch();states=[];original=common7.load
 def load(path):
  module=original(path);cls=module.LivePlan if filename=='agent.py' else module.TransactionWorkflow
  class Capture(cls):
   def __init__(self,*args,**kw):super().__init__(*args,**kw);states.append(self)
  setattr(module,'LivePlan' if filename=='agent.py' else 'TransactionWorkflow',Capture);return module
 mp.setattr(common7,'load',load)
 world=cart(filename,mp,'Go on then, grab it.',later='Yes.')
 s=states[-1]
 print(json.dumps({'file':filename,'bought':world.bought,'calls':world.calls,'state':{key:repr(getattr(s,key,None)) for key in ['pending_reply_conditions','reply_action_ambiguities','reply_semantic_unknowns','reply_condition_questions','reply_resolutions','pending','action_ambiguities','response_unknown','resolved_sources','diagnostics','advisory_diagnostics','approved','reply_interpretations','response_commitments']}},default=str))
 mp.undo()
