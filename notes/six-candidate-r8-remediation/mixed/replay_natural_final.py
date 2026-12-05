"""Current-source natural meaning corrections with complete controller ledgers."""
from pathlib import Path
import copy,hashlib,json,sys
from pytest import MonkeyPatch
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests')]
import test_mixed_r8_remediation as T

def bind(path):
 data=path.read_bytes();return {'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
paths=[ROOT/'implementations/mixed_adaptive'/filename for filename,_ in T.PAIRS]+[ROOT/'tests/test_mixed_r8_remediation.py',Path(__file__),Path(T.P.__file__)]
before=[bind(path) for path in paths];rows=[]
for filename,name in T.PAIRS:
 cases=[]
 for meaning in T.NATURAL_CORRECTIONS:
  for approval in ('Yes.','No.'):
   cases.append(('permission','Yes, I approve of that one.',dict(meaning=meaning,approval=approval),approval=='Yes.'))
  cases.append(('original_refusal',"Nah, that's not the one.",dict(meaning=meaning,first_kind='reject'),False))
  cases.append(('original_unknown','Yes, I approve of that one.',dict(meaning=meaning,explicit_unknown=True),False))
  cases.append(('original_condition','Yes. Gift receipt in the parcel, please.',dict(meaning=meaning),False))
  for tail in (' Include an invoice.',' Ω7.',' It must be rechargeable.'):
   cases.append(('new_tail','Yes, I approve of that one.',dict(meaning=meaning+tail),False))
  for change in ('quantity','phase'):
   def mutate(state,candidate,change=change):
    if change=='quantity':
     if candidate=='X0':line=state.cart[0];state.cart=[line.__class__(line.identifier,line.sku,2,line.item)]
     else:state.actual_cart[0]['quantity']=2
    else:
     if candidate=='X0':state.procedure_specs['approval']['phase']='quote'
     else:state.goals['duties'][0]['phase']='quote'
   cases.append(('stale_'+change,'Yes, I approve of that one.',dict(meaning=meaning,mutate=mutate),False))
 cases.append(('negative_meaning_alternative',"Nah, that's not the one.",dict(meaning="It just answers your question: no, please don't buy it. Nothing else.",first_kind='reject',alternative=True),True))
 for group,first,options,expected in cases:
  with MonkeyPatch.context() as monkeypatch:row=T.episode(filename,name,first,monkeypatch,**options)
  state=row.pop('state');assert bool(row['bought']) is expected,(group,row)
  if group=='negative_meaning_alternative':assert row['bought']==['b'],row
  keys=('pending_reply_conditions','reply_semantic_unknowns','reply_source_debts','reply_role_proposals','reply_condition_questions','reply_resolutions','approval_snapshots','approval_refusals') if name=='X0' else ('pending','response_unknown','transaction_debts','role_transitions','role_dispatches','resolved_sources','approved','refused_baskets')
  documents=state.sources if name=='X0' else state.documents
  rows.append({'candidate':name,'group':group,'first':first,'meaning':options['meaning'],**row,'ledger':{key:copy.deepcopy(getattr(state,key)) for key in keys},'shopper_sources':{key:copy.deepcopy(value) for key,value in documents.items() if value.get('role')=='shopper'}})
after=[bind(path) for path in paths];assert before==after
with (OUT/'natural-final-v4.json').open('x') as out:json.dump({'inputs_before':before,'inputs_after':after,'inputs_stable':True,'episode_count':len(rows),'episodes':rows},out,indent=2,default=lambda value:sorted(value) if isinstance(value,set) else str(value));out.write('\n')
print(json.dumps({'episodes':len(rows),'errors':0,'inputs_stable':True}))
