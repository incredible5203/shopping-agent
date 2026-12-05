import sys,json
from pathlib import Path
sys.path.insert(0,'/work/_tensor/oro/private/oro/tests')
from test_multi_r4_remediation import h,execute,compiled,interpreted
from test_multi_r6_remediation import semantic_proxy
root=Path('/tmp/oro-specialization-common-corrected/implementations/multi_optimizer')
Q='Buy one widget within 100 credits. Ask for my approval before buying. Total of 3 messages from your side.'
out=[];base=h.load
for fn in ['agent.py','alternate.py']:
 for first in ["That's rechargeable, buy it.",'Yes, I forbid buying that order.',"Yes, let's glorpishly proceed with that proposal.",'Yes, thanks for making it waterproof.',"Yes please, that is ideal.","Sure, I concur with that selection."]:
  states=[];snap=[]
  def load(path):
   m=base(path);cls=m.CandidateTable if fn=='agent.py' else m.FrontierLedger;init=cls.__init__
   def ctor(self,*a,**kw):init(self,*a,**kw);states.append(self)
   cls.__init__=ctor
   method='retain_source_conditions' if fn=='agent.py' else 'retain_instruction';orig=getattr(cls,method)
   def retain(self,*a,**kw):
    r=orig(self,*a,**kw);snap.append({'source':str(a[0]),'pending':json.loads(json.dumps(self.pending,default=str))});return r
   setattr(cls,method,retain);return m
  h.load=load
  w=h.World([h.product('a','Widget A',30)],Q,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
  interpret=lambda q,k,v:interpreted(root/fn,q,v)
  r=execute(root/fn,w,compiled(),interpret=interpret,reject=semantic_proxy(root/fn,interpret))
  out.append({'file':fn,'first':first,'messages':w.messages,'purchases':w.purchases,'snapshots':snap,'events':r.events})
h.load=base
Path('/tmp/oro-multi-protected-state-trace.json').write_text(json.dumps(out,indent=2,default=str))
for row in out:
 print(json.dumps({k:v for k,v in row.items() if k not in ['events','snapshots']}))
 print(json.dumps([s for s in row['snapshots'] if s['pending']][:1]))
