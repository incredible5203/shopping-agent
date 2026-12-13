# For each function G1 touched, print a unified diff of v15 vs the source (text; source never imported).
import ast, sys, difflib
sys.dont_write_bytecode = True
F2='/work/_tensor/oro/private/oro/forks/fork_2/'
def funcs(path):
    src=open(path).read(); t=ast.parse(src); out={}
    for node in t.body:
        if isinstance(node,ast.ClassDef):
            for n in node.body:
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                    seg=ast.get_source_segment(src,n)
                    deco=''.join('@'+ast.unparse(d)+'\n' for d in n.decorator_list)
                    out[node.name+'.'+n.name]=(deco+seg, n.lineno)
    return out
v15=funcs(F2+'agent_v15.py'); src=funcs(F2+'control/agent_v8.py'); v14=funcs(F2+'agent_v14.py')
for k in ['Request.keep_messages','SearchDepth.run_cart','CartGate.gate_due','CartGate.gate','CartGate.code_gate','CartGate.code_gate_text','CartGate.gate_prompt','CartLines.set_cart','Loom.call_reply']:
    a=src.get(k,('',0)); b=v15[k]
    d=list(difflib.unified_diff(a[0].splitlines(), b[0].splitlines(), f'source:{k}@{a[1]}', f'v15:{k}@{b[1]}', lineterm='', n=0))
    print(f'##### {k}: {"EQUAL to source" if not d else str(sum(1 for x in d if x[:1] in "+-" and not x.startswith(("+++","---"))))+" differing lines"}')
    for x in d: print(x[:330])
