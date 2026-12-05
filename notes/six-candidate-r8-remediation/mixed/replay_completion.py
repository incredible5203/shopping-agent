"""Record direct recognition separately from bounded runtime meaning recovery."""
from pathlib import Path
import copy,hashlib,json,sys
from pytest import MonkeyPatch
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests')]
import test_mixed_r8_remediation as T
import x0world as W0,x1world as W1

def bind(path):
 data=path.read_bytes();return {'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
paths=[ROOT/'implementations/mixed_adaptive'/filename for filename,_ in T.PAIRS]+[ROOT/'tests/test_mixed_r8_remediation.py',Path(__file__),Path(T.P.__file__),Path(T.H.__file__)]
before=[bind(path) for path in paths];rows=[]
for filename,name in T.PAIRS:
 for text,parts in T.H.APPROVE:
  with MonkeyPatch.context() as monkeypatch:
   row=T.episode(filename,name,text,monkeypatch,parts=[(quote,'accept' if role=='answer' else role) for quote,role in parts])
  row.pop('state');assert row['bought']==['a'] and len(row['questions'])<=3,row
  rows.append({'candidate':name,'group':'approval','text':text,'direct':len(row['questions'])==1,**row})
 for text,parts in T.H.REJECT:
  with MonkeyPatch.context() as monkeypatch:
   row=T.episode(filename,name,text,monkeypatch,first_kind='reject',parts=[(quote,'reject' if role=='answer' else role) for quote,role in parts])
  state=row.pop('state');negative=bool(state.approval_refusals) if name=='X0' else bool(state.refused_baskets)
  assert negative and not row['bought'],row
  rows.append({'candidate':name,'group':'refusal','text':text,'direct':len(row['questions'])==1,'actual_negative_commitment':negative,**row})
 for text in T.H.NO_PREF:
  with MonkeyPatch.context() as monkeypatch:
   cls=W0.Shopper if name=='X0' else W1.Shopper;original=cls.__call__
   def reply(self,message):
    if 'mean only no preference' in message:self.log.append((message,'Yes.'));return 'Yes.'
    return original(self,message)
   monkeypatch.setattr(cls,'__call__',reply)
   row=T.P.hidden(T.target(filename),name,text,typed=True,no_pref=True)
  assert row['error'] is None and row['bought']==['L01'] and len(row['questions'])<=3,row
  rows.append({'candidate':name,'group':'indifference','text':text,'direct':len(row['questions'])==2,**row})
after=[bind(path) for path in paths];assert before==after
summary=[{'candidate':name,'group':group,'episodes':sum(row['candidate']==name and row['group']==group for row in rows),'direct':sum(row['candidate']==name and row['group']==group and row['direct'] for row in rows),'bounded_recovery':sum(row['candidate']==name and row['group']==group and not row['direct'] for row in rows),'maximum_messages':max(len(row['questions']) for row in rows if row['candidate']==name and row['group']==group)} for name in ('X0','X1') for group in ('approval','refusal','indifference')]
label=sys.argv[1] if len(sys.argv)>1 else 'completion-final'
with (OUT/(label+'.json')).open('x') as out:json.dump({'inputs_before':before,'inputs_after':after,'inputs_stable':True,'episode_count':len(rows),'groups':summary,'episodes':rows},out,indent=2);out.write('\n')
print(json.dumps({'episodes':len(rows),'errors':0,'groups':summary}))
