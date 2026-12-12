import ast,sys,collections
for p in sys.argv[1:]:
    t=ast.parse(open(p).read())
    dups=[]
    def scan(body,ctx):
        c=collections.Counter()
        for n in body:
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                c[n.name]+=1
                if isinstance(n,ast.ClassDef): scan(n.body,ctx+n.name+'.')
        for k,v in c.items():
            if v>1: dups.append(ctx+k)
    scan(t.body,'')
    print(p.split('/')[-1], len(dups), dups[:20])
