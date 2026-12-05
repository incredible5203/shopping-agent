import sys,json
from pathlib import Path
sys.path[:0]=['/tmp','/work/_tensor/oro/private/oro/tests']
import oro_multi_floor_plugin
from pytest import MonkeyPatch
import test_multi_six_remediation as t
out=[]
for fn in ['agent.py','alternate.py']:
 m=t.load(fn);states=[];cls=m.CandidateTable if fn=='agent.py' else m.FrontierLedger;init=cls.__init__
 def ctor(self,*a,**kw):init(self,*a,**kw);states.append(self)
 cls.__init__=ctor
 text='Yes, as long as it arrives this week.'
 w=t.f.World(approval=True,replies=[text,'I withdraw the condition "it arrives this week".','Yes.'])
 def reply(context,value,system):
  if context.get('reply')==text:value.update(reply={'answer':'yes','quote':text},revisions=[],unresolved=[])
  return value
 with MonkeyPatch.context() as mp:proxy,events=t.run(mp,m,w,reply=reply)
 state=states[-1]
 out.append({'file':fn,'calls':w.calls,'events':events,'pending':state.pending,'account':getattr(state,'source_accounting',getattr(state,'instruction_coverage',None))})
Path('/tmp/oro-withdrawal-overlay-trace.json').write_text(json.dumps(out,indent=2,default=str))
for r in out:print(json.dumps(r,default=str))
