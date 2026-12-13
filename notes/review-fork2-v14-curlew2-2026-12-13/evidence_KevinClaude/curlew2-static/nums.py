import ast,sys
def nums(p):
    t=ast.parse(open(p).read()); s=set()
    for x in ast.walk(t):
        if isinstance(x, ast.Constant) and isinstance(x.value,(int,float)) and not isinstance(x.value,bool) and x.value not in (0,1,2,-1,3,0.5):
            s.add(repr(x.value))
    return s
P=dict(a.split('=',1) for a in sys.argv[1:])
N={k:nums(v) for k,v in P.items()}
ks=list(P)
for k in ks[1:]:
    a,b=N[ks[0]],N[k]; print(f"{ks[0]}~{k}: numeric-literal Jaccard {len(a&b)/len(a|b):.3f} ({len(a&b)} shared)")
