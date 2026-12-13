import ast, sys
sys.dont_write_bytecode=True
def items(path):
    t=ast.parse(open(path).read()); out={}
    for node in t.body:
        if isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef)): out[node.name+'.'+f.name]=ast.dump(f)
        elif isinstance(node,(ast.FunctionDef,)): out[node.name]=ast.dump(node)
        elif isinstance(node,ast.Assign):
            for tg in node.targets:
                if isinstance(tg,ast.Name): out['='+tg.id]=ast.dump(node.value)
    return out
a=items('/work/_tensor/oro/private/oro/forks/fork_2/agent_v15.py'); b=items('/work/_tensor/oro/private/oro/forks/fork_2/agent_v16.py')
print('removed', sorted(set(a)-set(b))); print('added', sorted(set(b)-set(a)))
print('changed', sorted(k for k in set(a)&set(b) if a[k]!=b[k]))
