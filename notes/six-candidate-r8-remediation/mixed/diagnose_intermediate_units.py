"""Bind the intermediate financial/count confusion to exact preserved sources."""
from pathlib import Path
import ast,hashlib,json,re
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).resolve().parent
rows=[];inputs=[]
def bind(path):
 data=path.read_bytes();return {'path':str(path.relative_to(ROOT)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
for name,parser,method in [('agent.py','_source_money_comparisons','foreign_payable_unit'),('alternate.py','monetary_restrictions','has_unrepresented_currency')]:
 world=ROOT/'notes/review-evidence/wesley-probes/round7-5447b8e/mixed'/('x0world.py' if name=='agent.py' else 'x1world.py')
 tree=ast.parse(world.read_text());query=ast.literal_eval(next(node.value for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(target,ast.Name) and target.id=='QUERY' for target in node.targets)))
 assert 'Total of 3 messages from your side, no more.' in query
 for version,path in [('intermediate',OUT/('literal-unit-initial-'+name)),('current',ROOT/'implementations/mixed_adaptive'/name)]:
  source=ast.parse(path.read_text());money=next(node for node in source.body if isinstance(node,ast.FunctionDef) and node.name==parser)
  guard=next(node for owner in source.body if isinstance(owner,ast.ClassDef) for node in owner.body if isinstance(node,ast.FunctionDef) and node.name==method)
  namespace={'re':re};exec(compile(ast.Module(body=[money,guard],type_ignores=[]),str(path),'exec'),namespace)
  sources={'whole_base_query':query,'without_message_count':query.replace('Total of 3 messages from your side, no more.',''),'message_count_alone':'Total of 3 messages from your side, no more.'}
  results={key:namespace[method](None,text,'US cents') for key,text in sources.items()}
  assert results==({'whole_base_query':True,'without_message_count':False,'message_count_alone':True} if version=='intermediate' else dict.fromkeys(sources,False)),results
  rows.append({'candidate':name,'version':version,'unit':'US cents','query':query,'results':results,'source':bind(path),'world':bind(world)})
  inputs.extend([path,world])
record={'inputs':[bind(path) for path in dict.fromkeys([*inputs,Path(__file__)])],'cases':rows,'conclusion':'The intermediate guard treated the explicit total-of-message-count construction as a financial operand. Removing that exact count removes the block; the current guard preserves its count role. The unchanged failed-node replay separately verifies all 126 affected regression nodes.'}
with (OUT/'intermediate-unit-causes.json').open('x') as out:json.dump(record,out,indent=2);out.write('\n')
print(json.dumps({'checks':12,'errors':0}))
