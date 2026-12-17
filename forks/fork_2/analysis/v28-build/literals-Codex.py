"""Resolve a static prompt edit once and preserve each runtime prompt value exactly."""
from hashlib import sha256
from pathlib import Path
import ast, dis, json, sys, types

def fingerprint(value):
    return sha256(value.encode()).hexdigest()

def instructions(old,new,text):
    x=compile(old,"<agent>","exec")
    y=compile(new,"<agent>","exec")
    def nested(c):
        return (c.co_qualname,c.co_flags,c.co_argcount,c.co_posonlyargcount,c.co_kwonlyargcount,
                c.co_nlocals,c.co_stacksize,c.co_names,c.co_varnames,c.co_freevars,c.co_cellvars,
                c.co_exceptiontable,c.co_code,tuple(nested(v) if isinstance(v,types.CodeType)
                else (type(v),v) for v in c.co_consts))
    left=[nested(v) for v in x.co_consts if isinstance(v,types.CodeType)]
    right=[nested(v) for v in y.co_consts if isinstance(v,types.CodeType)]
    assert left==right
    def ops(c):
        out=[]
        prefixes=0
        for op in dis.get_instructions(c):
            if op.opname=="EXTENDED_ARG":
                prefixes+=1
                continue
            assert op.opcode not in dis.hasjabs and op.opcode not in dis.hasjrel
            arg=op.arg
            if op.opcode in dis.hasconst:
                v=c.co_consts[op.arg]
                arg=(type(v),v.co_qualname if isinstance(v,types.CodeType) else v)
            elif op.opcode in dis.hasname:
                arg=op.argval
            out.append((op.opname,arg,prefixes))
            prefixes=0
        return out
    before,after=ops(x),ops(y)
    old_stores=[i for i,op in enumerate(before) if op[:2]==("STORE_NAME","GUIDE")]
    new_stores=[i for i,op in enumerate(after) if op[:2]==("STORE_NAME","GUIDE")]
    assert len(old_stores)==2 and len(new_stores)==1
    lo,hi=old_stores[0]-1,old_stores[1]
    assert new_stores[0]==lo+1 and before[lo][0]==after[lo][0]=="LOAD_CONST"
    assert after[lo][1]==(str,text)
    assert before[lo][2]>=after[lo][2]
    for a,b in zip(before[:lo]+before[hi:],after[:lo]+after[lo+1:],strict=True):
        assert a[:2]==b[:2] and a[2]>=b[2],(a,b)
    return dict(unchanged_top_level_code_objects=len(left),module_instructions_removed=len(before)-len(after),
                module_prefixes_removed=sum(v[2] for v in before)-sum(v[2] for v in after),
                module_stack_before=x.co_stacksize,module_stack_after=y.co_stacksize)

def literals(source):
    tree=ast.parse(source)
    raw=source.splitlines(keepends=True)
    names=("GUIDE","NOTATION_EDGE","NOTATION","GUIDE")
    target=lambda n:n.targets[0].id if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) else None
    data=[(idx,z) for idx,z in enumerate(tree.body) if target(z) in names]
    assert len(data)==4 and tuple(target(z) for idx,z in data)==names
    start=data[0][0]
    assert [idx for idx,z in data]==list(range(start,start+4))
    a,b,c,d=(z for idx,z in data)
    assert ast.dump(d)==ast.dump(ast.parse("GUIDE = GUIDE.replace(NOTATION_EDGE, NOTATION_EDGE + NOTATION, 1)").body[0])
    for n in ast.walk(tree):
        if isinstance(n,ast.Name) and n.id in ("NOTATION_EDGE","NOTATION"):
            assert b.lineno<=n.lineno<=d.end_lineno
        if isinstance(n,ast.Constant) and isinstance(n.value,str):
            assert n.value not in ("NOTATION_EDGE","NOTATION")
    base,needle,addition=(ast.literal_eval(n.value) for n in (a,b,c))
    assert base.count(needle)==1 and addition not in base
    complete=base.replace(needle,needle+addition,1)
    assert complete.replace(needle+addition,needle,1)==base
    prompt={}
    replacements=[]
    for z in tree.body:
        name=target(z)
        if name not in ("GUIDE","BRIEF","HEAR","PLAN","TRAIL") or z is d:
            continue
        value=complete if z is a else ast.literal_eval(z.value)
        assert value.count("\n")>=3 and not any(line.rstrip()!=line for line in value.splitlines())
        assert '"""' not in value and '\\' not in value
        new=name+' = """'+value+'"""\n'
        assert ast.literal_eval(ast.parse(new).body[0].value)==value
        i,j=z.lineno-1,d.end_lineno if z is a else z.end_lineno
        previous="".join(raw[i:j])
        assert len(new.encode())<len(previous.encode())
        replacements.append((i,j,previous,new))
        prompt[name]=dict(bytes=len(value.encode()),sha256=fingerprint(value),saved=len(previous.encode())-len(new.encode()))
    assert len(prompt)==5
    lines=raw.copy()
    for i,j,old,new in reversed(replacements):
        lines[i:j]=[new]
    compact="".join(lines)
    expanded=compact.splitlines(keepends=True)
    for i,j,old,new in replacements:
        end=i+len(new.splitlines(keepends=True))
        assert "".join(expanded[i:end])==new
        expanded[i:end]=old.splitlines(keepends=True)
    assert "".join(expanded)==source
    inverse=ast.parse(compact)
    assert target(inverse.body[start])=="GUIDE" and inverse.body[start].value.value==complete
    inverse.body[start:start+1]=tree.body[start:start+4]
    assert ast.dump(inverse)==ast.dump(tree)
    report=instructions(source,compact,complete)
    return compact,dict(saved=len(source.encode())-len(compact.encode()),prompts=prompt,**report)

if __name__=="__main__":
    s=Path(sys.argv[1]).read_text()
    out,stats=literals(s)
    Path(sys.argv[2]).write_text(out)
    print(json.dumps(dict(control=fingerprint(s),built=fingerprint(out),size=len(out.encode()),**stats),indent=2))
