import ast, sys, hashlib
S='/work/_tensor/oro/private/oro/winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py'
F='/work/_tensor/oro/private/oro/forks/fork_2/agent_v%s.py'
paths={'sasu':S,'v0':F%0,'v2':F%2,'v8':F%8,'v11':F%11}
want=['HEAR','HOLD_REPLY','ASK_WORDS','QUIET_WORD','HEARD_NOT','REHEAR','SENSE','GATE','SHOW_STEP','OFFER_STEP','ASK_STEP','APPROVAL_STEP']
vals={}
for k,p in paths.items():
    t=ast.parse(open(p).read())
    d={}
    for n in t.body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in want:
            d[n.targets[0].id]=(ast.unparse(n.value), n.lineno)
    vals[k]=d
for w in want:
    row=[]
    for k in paths:
        v=vals[k].get(w)
        row.append(f"{k}:{hashlib.md5(v[0].encode()).hexdigest()[:6]}@{v[1]}" if v else f"{k}:-")
    print(w, ' '.join(row))
print(vals['v11']['ASK_WORDS'][0][:400]); print(vals['v11']['QUIET_WORD'][0])
