"""Read published minimal-pair data, execute only the two current source entrypoints."""
import ast,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[3];H=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tests'))
from test_multi_r6_remediation import h,compiled,interpreted,QUERY
module=ast.parse((R/'notes/review-evidence/wesley-probes/round12-6a2e845/mixed/r12_x2_minimal_pairs.py').read_text())
pairs=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PAIRS' for t in n.targets))
pairs=[row for row in pairs if row[0] in ('approve','reject')]
rows=[]
for name in ['agent.py','alternate.py']:
 path=R/'implementations/multi_optimizer'/name
 for index,(kind,base,variant) in enumerate(pairs):
  for label,first in [('base',base),('variant',variant)]:
   w=h.World([h.product('a','Widget A',30),h.product('b','Widget B',40)],QUERY,shopper=lambda q,w:first if len(w.messages)==1 else 'Yes.')
   def interpret(q,k,v):return interpreted(path,q,v,'no' if kind=='reject' and h.reply_text(v)==first else 'yes')
   run=h.run(path,w,compiled(),fake_clock=True,watchdog=10,interpret=interpret)
   rows.append({'source':name,'pair':index,'label':label,'reply':first,'expected':'b' if kind=='reject' else 'a','purchases':w.purchases,'messages':w.messages,'error':str(run.error),'hung':run.hung})
(H/'minimal-pairs.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps([{'source':name,'label':label,'successes':sum(r['purchases']==[{'product_id':r['expected'],'quantity':1}] for r in rows if r['source']==name and r['label']==label),'runs':len(pairs)} for name in ['agent.py','alternate.py'] for label in ['base','variant']]))
