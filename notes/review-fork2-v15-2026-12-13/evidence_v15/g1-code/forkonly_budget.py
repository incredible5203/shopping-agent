# Which v15 functions that are not source-equal read the message budget (msgs_free, reserve, held, gate_msgs, msg_used/msg_limit)?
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
    return out
v15=funcs(F2+'agent_v15.py'); src=funcs(F2+'control/agent_v8.py')
pat=re.compile(r"msgs_free\(\)|self\.reserve\b|self\.held\b|gate_msgs|msg_used|msg_limit")
for k,(d,s,l) in sorted(v15.items(), key=lambda x:x[1][2]):
    if k in src and src[k][0]==d: continue
    hits=[(i+l, line.strip()[:200]) for i,line in enumerate(s.splitlines()) if pat.search(line)]
    if hits:
        print(f'{l:6d} {k} ({"fork-only" if k not in src else "differs"})')
        for h in hits: print(f'         {h[0]}: {h[1]}')
