"""Finite actual flow/message reserve controls, including inherited current sources."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
from test_multi_r4_remediation import h,compiled,interpreted,QUERY
rows=[]
for artifact in ['agent.py','agent_v1.py']:
 for first in ['Yes.','Awesome, place the order.']:
  for limit in [2,3]:
   target=ROOT/'miners/02_multi_optimizer'/artifact;c=compiled();c['question_limit']={'value':limit,'quote':'Total of '+str(limit)+' messages'}
   w=h.World([h.product('a','Widget A',30)],QUERY.replace('Total of 3 messages','Total of '+str(limit)+' messages'),shopper=lambda q,w,f=first:f if len(w.messages)==1 else 'Yes.')
   r=h.run(target,w,c,interpret=lambda q,k,v:interpreted(target,q,v),fake_clock=True,watchdog=15)
   row={'target':artifact,'first':first,'limit':limit,'purchases':w.purchases,'messages':w.messages,'calls':w.calls,'events':r.events,'error':r.error};rows.append(row)
   print(json.dumps({k:v for k,v in row.items() if k not in ('events',)},ensure_ascii=False))
(OUT/'reserve-steps-results.json').write_text(json.dumps(rows,indent=2)+'\n')
