"""Read-only MULTI source identity and policy/optimizer preservation check."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BASE='142e6c7d18790192dd7b8545d4a7b5b4013d194d'
CHECKS={
 'agent.py':{'id':'multi_optimizer.constraint_table.v8','classes':{'CandidateTable':['basket_key','payable','basket_assessment','objective_values','compare','possible_dominator','competitive','bounded_baskets','best_basket','approval_key'],'OptimizerEpisode':['infer','reserve','prepare_cart','execute_duty','run']}},
 'alternate.py':{'id':'multi_optimizer.basket_frontier.v6','classes':{'FrontierLedger':['signature','price','vector','compare','dominance_possible','frontier','_expand'],'BasketFrontierAgent':['infer','allowance','reconcile','duty','run']}}}

def dump(node):return ast.dump(node,include_attributes=False)
def definitions(tree):return {node.name:node for node in tree.body if isinstance(node,(ast.ClassDef,ast.FunctionDef))}
def main():
 result={'base':BASE,'valid':True,'targets':[]}
 for name,config in CHECKS.items():
  path=ROOT/'implementations/multi_optimizer'/name;rel=str(path.relative_to(ROOT));raw=path.read_bytes()
  current=ast.parse(raw.decode());old=ast.parse(subprocess.check_output(['git','show',BASE+':'+rel],cwd=ROOT).decode())
  a,b=definitions(current),definitions(old)
  assert dump(a['InferenceModelPolicy'])==dump(b['InferenceModelPolicy']),name
  for class_name,methods in config['classes'].items():
   ca,cb=definitions(a[class_name]),definitions(b[class_name])
   for method in methods:assert dump(ca[method])==dump(cb[method]),(name,class_name,method)
  identities=[node.value.value for node in current.body if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='IMPLEMENTATION_ID' for t in node.targets)]
  assert identities==[config['id']]
  assert len(raw)<900000
  result['targets'].append({'path':rel,'id':config['id'],'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'inference_policy_ast_unchanged':True,'protected_methods':config['classes']})
 (HERE/'source-validation.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result))
if __name__=='__main__':main()
