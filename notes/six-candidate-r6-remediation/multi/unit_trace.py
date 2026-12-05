import json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R/'tests'))
from test_multi_r6_remediation import h,compiled,interpreted,response_clause,QUERY
out=[]
for name in ['agent.py','alternate.py']:
 for mode in ['yes_meta','no_meta','explicit_correction']:
  path=R/'implementations/multi_optimizer'/name;first='No. At most 35 CREDITS.'
  def shopper(q,w):
   if len(w.messages)==1:return first
   if q.lower().startswith('may i buy'):return 'Yes.'
   if mode=='explicit_correction':return 'Use a budget of 35 credits instead. Withdraw "At most 35 CREDITS".'
   return 'Yes.' if mode=='yes_meta' else 'No.'
  def interpret(q,k,v):
   text=h.reply_text(v);out=interpreted(path,q,v,'no' if text==first or text=='No.' else 'yes')
   if text==first:
    out['revisions']=[{'target':'budget','op':'replace','new_value':{'value':35,'unit':'credits'},'quote':'At most 35 CREDITS','explicit':True}]
    out['clauses']=[response_clause(path,q,'No','no'),{'kind':'represented','quote':'At most 35 CREDITS','targets':['budget']}]
   if mode=='explicit_correction' and text.startswith('Use a budget'):
    out['revisions']=[{'target':'budget','op':'replace','new_value':{'value':35,'unit':'credits'},'quote':'Use a budget of 35 credits instead','explicit':True}]
   return out
  w=h.World([h.product('a','Widget A',30)],QUERY,shopper=shopper)
  run=h.run(path,w,compiled(),fake_clock=True,watchdog=10,interpret=interpret)
  out.append({'name':name,'mode':mode,'purchases':w.purchases,'messages':w.messages,'error':str(run.error),'hung':run.hung})
Path(__file__).with_suffix('.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
