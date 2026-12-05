"""Finite actual-source consent/withdrawal traces for the coordinator decision."""
import hashlib,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tests'))
import test_multi_r12_interfaces as cases
rows=[];original=cases.execute
current={}
def capture(target,world,contract,**kw):
 result=original(target,world,contract,**kw)
 rows.append({'case':dict(current),'source':str(target.relative_to(ROOT)),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'calls':world.calls,'questions':world.messages,'replies':world.replies,'purchases':world.purchases,'events':result.events,'error':result.error,'hung':result.hung})
 return result
cases.execute=capture
for source in ['agent.py','alternate.py']:
 target=ROOT/'implementations/multi_optimizer'/source
 for first in ['That one, yes. Please order.','This one, yes. Please get it.']:
  current={'kind':'direct','first':first};cases.test_actual_closed_deictic_permission_completes_without_hypothetical_tail(target,first)
 for tail in ['','. Include a cable.']:
  current={'kind':'actual_withdrawal','tail':tail};cases.test_actual_punctuation_spanning_withdrawal_answer_keeps_delivered_sibling(target,tail)
(OUT/'deictic-traces.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
for row in rows:print(json.dumps({k:row[k] for k in ['case','source','sha256','questions','replies','purchases','error','hung']},ensure_ascii=False))
