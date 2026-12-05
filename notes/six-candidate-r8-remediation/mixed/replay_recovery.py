"""Read-only helper reuse; execute current sources and write new-path evidence only."""
from pathlib import Path
import ast,copy,hashlib,json,sys
from pytest import MonkeyPatch
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'notes/wesley-six-candidate-r4-assessment/mixed')]
import test_mixed_r8_remediation as T
old=ROOT/'notes/six-candidate-r7-remediation/mixed/replay_recovery_money.py'
# The old module writes historical output when executed normally. Extract only
# its unchanged imports, constants and episode function; never run its loops.
tree=ast.parse(old.read_text());selected=[]
for node in tree.body:
 if isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef)) or isinstance(node,ast.Assign) and not any(isinstance(target,ast.Name) and target.id=='OUT' for target in node.targets):selected.append(node)
namespace={'__file__':str(old),'__name__':'mixed_r8_read_only_helper'}
exec(compile(ast.Module(body=selected,type_ignores=[]),str(old),'exec'),namespace)
def bind(path):
 data=path.read_bytes();return {'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
input_paths=[ROOT/'implementations/mixed_adaptive'/filename for filename,_ in T.PAIRS]+[old,ROOT/'tests/test_mixed_r8_remediation.py',Path(__file__),Path(T.P.__file__),Path(T.CORPUS.__file__),*[Path(module.__file__) for module in T.CORPUS.CORPORA.values()]]
before=[bind(path) for path in input_paths]
rows=[]
for name in ('X0','X1'):
 for meaning_yes,approve_yes in ((False,False),(True,False),(True,True)):
  rows.append(namespace['episode'](name,'Go on then, grab it.',meaning_yes=meaning_yes,approve_yes=approve_yes))
 for budget in (1,2,3):rows.append(namespace['episode'](name,'Go on then, grab it.',meaning_yes=True,approve_yes=True,messages=budget))
 rows.append(namespace['episode'](name,'Fine, but I want it in black.',withdraw_yes=True,approve_yes=True))
 for price in (29,30,31):
  for phrase in ('not over 30 credits','not going over 30 credits'):
   rows.append(namespace['episode'](name,'Yes.',price=price,phrase=phrase))
for row in rows:
 assert row['error'] is None,row
 if row['phrase']:expected=row['price']<=30
 elif row['withdraw_yes']:expected=True
 else:expected=row['meaning_yes'] and row['approve_yes'] and (row['messages_limit'] is None or row['messages_limit']>=3)
 assert bool(row['bought']) is expected,row
traces=[]
for filename,name in T.PAIRS:
 for first,kind in [('Yes, I approve of that one.','accept'),("Nah, that's not the one.",'reject'),('Yes. Gift receipt in the parcel, please.','accept'),('Yes. Ω7.','accept')]:
  for meaning in ('Yes.','No.','Yes, but make it blue.'):
   with MonkeyPatch.context() as monkeypatch:
    row=T.episode(filename,name,first,monkeypatch,meaning=meaning,first_kind=kind)
   state=row.pop('state')
   attributes=('pending_reply_conditions','reply_semantic_unknowns','reply_source_debts','reply_role_proposals','reply_condition_questions','reply_resolutions','approval_snapshots','approval_refusals') if name=='X0' else ('pending','response_unknown','transaction_debts','role_transitions','role_dispatches','resolved_sources','approved','refused_baskets')
   traces.append({'candidate':name,'first':first,'meaning':meaning,**row,'ledger':{key:copy.deepcopy(getattr(state,key)) for key in attributes}})
   assert bool(row['bought']) is (kind=='accept' and first=='Yes, I approve of that one.' and meaning=='Yes.'),row

inputs=[bind(path) for path in input_paths]
assert before==inputs
value={'scope':'Scripted actual current-source entrypoints; all corpus is published development data.','inputs_before':before,'inputs_after':inputs,'inputs_stable':True,'retained_recovery_episodes':rows,'registered_role_traces':traces,'episode_count':len(rows)+len(traces)}
label=sys.argv[1] if len(sys.argv)>1 else 'recovery-traces'
with (OUT/(label+'.json')).open('x') as out:json.dump(value,out,indent=2,default=lambda value:sorted(value) if isinstance(value,set) else str(value));out.write('\n')
print(json.dumps({'retained_episodes':len(rows),'role_traces':len(traces),'errors':0}))
