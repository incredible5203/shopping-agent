"""Actual-entrypoint malformed envelope versus fixed-pin thinking quarantine."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
from test_multi_r4_remediation import h,compiled,QUERY
rows=[]
for artifact in ['agent.py','agent_v1.py']:
 for shape in ['list_thinking','bad_fence_thinking','plain_thinking']:
  target=ROOT/'miners/02_multi_optimizer'/artifact
  def reject(n,p,proxy,shape=shape):
   if n!=1:return NotImplemented
   content=[{'type':'thinking','thinking':'provider ignored non-thinking contract'}] if shape=='list_thinking' else '```json\n{not valid JSON}\n```' if shape=='bad_fence_thinking' else '{}'
   return {'model':p['model'],'choices':[{'finish_reason':'stop','message':{'content':content}}],'usage':{'reasoning_tokens':1,'cost':0.001}}
  w=h.World([h.product('a','Widget A',30)],QUERY)
  r=h.run(target,w,compiled(),fake_clock=True,watchdog=15,env={'ORO_MINER_MODEL_PIN':'anthropic/claude-haiku-5.5'},reject=reject)
  row={'target':artifact,'shape':shape,'purchases':w.purchases,'models':[p['model'] for p in r.proxy.requests],'calls':w.calls,'events':r.events,'error':r.error,'hung':r.hung};rows.append(row)
  print(json.dumps({k:v for k,v in row.items() if k not in ('events','calls')},ensure_ascii=False))
(OUT/'fence-order-results.json').write_text(json.dumps(rows,indent=2)+'\n')
