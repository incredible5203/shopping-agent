"""For each item reverted since v8, the first version (v9..v14) in which it equals the source (or is absent if absent in source)."""
import ast
F='/work/_tensor/oro/private/oro/forks/fork_2/'
def items(path):
    t=ast.parse(open(path).read()); out={}
    for n in t.body:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)): out[n.name]=ast.unparse(n)
        elif isinstance(n,ast.ClassDef):
            for m in n.body:
                if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef)): out[n.name+'.'+m.name]=ast.unparse(m)
        elif isinstance(n,ast.Assign):
            for x in n.targets:
                if isinstance(x,ast.Name): out[x.id]=ast.unparse(n)
    return out
src=items(F+'control/agent_v8.py')
V={f'v{i}':items(F+f'agent_v{i}.py') for i in range(0,14)}; V['v14']=items(F+'agent.py')
names=['RULED_HOLDS','Ending.ruled_hold','Ending.ruled_note','Ending.settled_back','Ending.swap_ruled','Interview.ask_next','Interview.coverage_short','Interview.lead_first','Interview.list_now','Interview.settle','Interview.uncovered']
for nm in names:
    row=[]
    for v in [f'v{i}' for i in range(0,14)]+['v14']:
        row.append('S' if V[v].get(nm)==src.get(nm) else 'D')
    print(f'{nm:26}', ''.join(row), ' (S=same as source, D=departure; v0..v14)')
