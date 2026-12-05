"""Summarize fresh outputs without interpreting a safe stop as successful completion."""
import ast,collections,hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE='91307180f1887677429de67a94ae1bb53b814b59'
def rows(name):
 result=[]
 for line in (HERE/name).read_text().splitlines():
  try:value=json.loads(line)
  except ValueError:continue
  if isinstance(value,dict) and 'candidate' in value:result.append(value)
 return result
out={}
r=rows('wesley-r17_x1_heldout_current.stdout')
for name in ['X0','X1']:
 local=[x for x in r if x['candidate']==name];groups={}
 for group in ['approve','hidden_LED','no_preference']:
  groups[group]={str(typed):{'n':len(g:=[x for x in local if x['group']==group and x.get('typed') is typed]),'buys':sum(bool(x['bought']) for x in g),'errors':sum(x['error'] is not None for x in g)} for typed in [True,False]}
 money=[x for x in local if x['group']=='money'];groups['money_at_boundary']={'rows':len(money),'inclusive_buy':sum(bool(x['bought']) for x in money if x['inclusive']),'inclusive_n':sum(x['inclusive'] for x in money),'strict_buy':sum(bool(x['bought']) for x in money if not x['inclusive']),'strict_n':sum(not x['inclusive'] for x in money),'unresolved_inclusive_stops':[x['text'] for x in money if x['inclusive'] and not x['bought']]}
 out[name]=groups
recovery=rows('wesley-r17_x3_recovery.stdout')
for name in out:
 local=[x for x in recovery if x['candidate']==name and x['run']=='approve']
 out[name]['recovery_approve']={'n':len(local),'direct_buys':sum(bool(x['bought']) and x['messages']==1 for x in local),'eventual_buys':sum(bool(x['bought']) for x in local),'within3_buys':sum(bool(x['bought']) and x['messages']<=3 for x in local)}
 out[name]['nominal']={group:{'n':len(xs:=[x for x in rows('wesley-r17_x4_nominal_variants.stdout') if x['candidate']==name][a:b]),'buys':sum(bool(x['bought']) for x in xs)} for group,(a,b) in {'r16':(0,8),'r17':(8,16),'preposed':(16,22)}.items()}
records=[]
for filename,model,method in [('agent.py','InferenceModelPolicy','schedule_observed_question'),('alternate.py','InferenceModelPolicy','choose_action')]:
 current=(ROOT/'implementations/mixed_adaptive'/filename).read_bytes();prior=subprocess.check_output(['git','show',BASE+':implementations/mixed_adaptive/'+filename],cwd=ROOT)
 now=ast.parse(current);old=ast.parse(prior)
 def node(tree,name):return next(x for x in ast.walk(tree) if isinstance(x,(ast.FunctionDef,ast.ClassDef)) and x.name==name)
 def sig(n):return hashlib.sha256(ast.dump(n,include_attributes=False).encode()).hexdigest()
 rec={'file':'implementations/mixed_adaptive/'+filename,'sha256':hashlib.sha256(current).hexdigest(),'bytes':len(current),'control_sha256':hashlib.sha256(prior).hexdigest(),'control':BASE,'optional_method':method,'optional_method_ast_unchanged':sig(node(now,method))==sig(node(old,method)),'model_policy_ast':sig(node(now,model)),'model_policy_ast_unchanged':sig(node(now,model))==sig(node(old,model))}
 if filename=='alternate.py':rec['progress_ast_unchanged']=sig(node(now,'progress'))==sig(node(old,'progress'))
 records.append(rec)
(HERE/'outcomes.json').write_text(json.dumps(out,indent=2)+'\n')
(HERE/'source-contracts.json').write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps(out,indent=2))
