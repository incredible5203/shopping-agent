"""Compare preserved offline reruns as data; AST repr normalization executes no code."""
import ast, hashlib, json
from pathlib import Path
BASE = Path(__file__).resolve().parent
root = BASE.parent / 'wesley-2026-12-03'
pairs={'ledger':'ledger-results.json','inventory_ranking':'inventory-ranking-results.jsonl','runner':'runner-results.json','family':'family-results.json','basket':'basket-result.json'}
class Sets(ast.NodeTransformer):
    def visit_Set(self,node):
        self.generic_visit(node)
        node.elts.sort(key=lambda e:ast.dump(e,include_attributes=False))
        return node

def canonical(value):
    if isinstance(value,dict):
        return {key:canonical(entry) for key,entry in value.items()}
    if isinstance(value,list):
        return [canonical(entry) for entry in value]
    if isinstance(value,str) and value.startswith('CandidateState('):
        return ast.dump(Sets().visit(ast.parse(value,mode='eval')),include_attributes=False)
    return value

report={}
for name,saved in pairs.items():
    old=(root/saved).read_bytes();new=(BASE / 'rerun' / f'{name}.stdout').read_bytes()
    parse=lambda data: [json.loads(row) for row in data.decode().splitlines()] if saved.endswith('jsonl') else json.loads(data)
    a,b=parse(old),parse(new)
    repr_changes=[]
    def differences(x,y,path='$'):
        if isinstance(x,dict) and isinstance(y,dict) and x.keys()==y.keys():
            for k in x:differences(x[k],y[k],path+'.'+k)
        elif isinstance(x,list) and isinstance(y,list) and len(x)==len(y):
            for n,(u,v) in enumerate(zip(x,y)):differences(u,v,path+f'[{n}]')
        elif x!=y:repr_changes.append(path)
    differences(a,b)
    report[name]={'saved':saved,'rerun_stdout':f'rerun/{name}.stdout','byte_identical':old==new,'json_equal':a==b,'equal_after_AST_set_order_normalization':canonical(a)==canonical(b),'different_fields':repr_changes,'saved_sha256':hashlib.sha256(old).hexdigest(),'rerun_sha256':hashlib.sha256(new).hexdigest()}
print(json.dumps(report,indent=2))
