import ast,sys
def strings(p, minlen):
    t=ast.parse(open(p).read()); s=set()
    for x in ast.walk(t):
        if isinstance(x, ast.Constant) and isinstance(x.value,str) and len(x.value)>=minlen: s.add(" ".join(x.value.split()))
    return s
a=strings(sys.argv[1],int(sys.argv[3])); b=strings(sys.argv[2],int(sys.argv[3]))
for x in sorted(a&b, key=len, reverse=True)[:40]: print(repr(x[:160]))
print(len(a&b), len(a), len(b))
