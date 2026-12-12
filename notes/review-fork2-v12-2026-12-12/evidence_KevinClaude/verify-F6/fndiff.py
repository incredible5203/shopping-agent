# Compare named methods between the source text (parsed with ast only, never executed) and fork_2 versions.
import ast, sys, difflib
R='/work/_tensor/oro/private/oro/'
FILES={'src':R+'forks/fork_2/control/agent_v8.py','v8':R+'forks/fork_2/agent_v8.py','v12':R+'forks/fork_2/agent_v12.py'}
NAMES=sys.argv[1].split(',')
def funcs(path):
    text=open(path).read(); tree=ast.parse(text); out={}
    for node in ast.walk(tree):
        if isinstance(node,ast.ClassDef):
            for b in node.body:
                if isinstance(b,(ast.FunctionDef,)) and b.name in NAMES:
                    out.setdefault(b.name,[]).append((node.name,b.lineno,ast.get_source_segment(text,b)))
    return out
F={k:funcs(v) for k,v in FILES.items()}
for n in NAMES:
    s=F['src'].get(n); a=F['v12'].get(n); e=F['v8'].get(n)
    if not s or not a:
        print(n,'missing', bool(s), bool(a)); continue
    same=s[0][2]==a[0][2]
    print(f"{n}: src {s[0][0]}:{s[0][1]}  v12 {a[0][0]}:{a[0][1]}  v8 {e[0][0]}:{e[0][1]}  src==v12 {same}  v8==v12 {e[0][2]==a[0][2]}")
    if not same and '-v' in sys.argv:
        for l in difflib.unified_diff(s[0][2].splitlines(),a[0][2].splitlines(),'src','v12',lineterm='',n=1): print('   ',l)
