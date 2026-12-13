import ast, sys, re
sys.dont_write_bytecode = True
F2='/work/_tensor/oro/private/oro/forks/fork_2/'
def funcs(path):
    src=open(path).read(); t=ast.parse(src); out={}
    for node in t.body:
        if isinstance(node,ast.ClassDef):
            for n in node.body:
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    out[node.name+'.'+n.name]=(ast.dump(n), ast.get_source_segment(src,n), n.lineno)
        elif isinstance(node,(ast.FunctionDef,)):
            out[node.name]=(ast.dump(node), ast.get_source_segment(src,node), node.lineno)
    return out
v14=funcs(F2+'agent_v14.py'); v15=funcs(F2+'agent_v15.py'); src=funcs(F2+'control/agent_v8.py')
pat=re.compile(r"self\.reserve\b|msgs_free\(|self\.held\b|gate_msgs|msg_used\s*(>=|<)\s*self\.msg_limit|msg_limit - self\.msg_used|gate\('end'\)|gate\('order'\)|gate\(stage|code_gate\(|gate_due\(|approval_due\(|tail\(\)")
for k,(d,s,l) in sorted(v15.items(), key=lambda x:x[1][2]):
    if pat.search(s):
        st = 'source-equal' if k in src and src[k][0]==d else ('fork-only' if k not in src else 'differs from source')
        st14 = 'v14-equal' if k in v14 and v14[k][0]==d else 'changed-in-v15'
        print(f'{l:6d} {k:40s} {st:22s} {st14}')
