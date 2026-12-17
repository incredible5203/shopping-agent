"""Combine adjacent stores of one immutable scalar. Verify source expansion and every bytecode edit."""
from hashlib import sha256
from pathlib import Path
import ast, dis, json, sys, types

PIN = "97d6211ff51d828e1705d4fdd6c278145ffbc05f0819eba62923e9a26b969a3f"

def code_units(s):
    def visit(c):
        yield c
        for v in c.co_consts:
            if isinstance(v,types.CodeType):
                yield from visit(v)
    return list(visit(compile(s,"<agent>","exec")))

def shape(node):
    if not (isinstance(node,ast.Assign) and len(node.targets)==1 and node.lineno==node.end_lineno
            and isinstance(node.value,ast.Constant) and type(node.value.value) in (str,int,float,bool,type(None))):
        return
    target=node.targets[0]
    if isinstance(target,ast.Name):
        return ("local",ast.dump(node.value))
    if isinstance(target,ast.Attribute) and isinstance(target.value,ast.Name) and target.value.id=="self":
        return ("self",ast.dump(node.value))

def scalars(source):
    tree=ast.parse(source)
    raw=source.splitlines(keepends=True)
    changes=[]
    for parent in ast.walk(tree):
        if isinstance(parent,(ast.Module,ast.ClassDef)):
            continue
        for _,suite in ast.iter_fields(parent):
            if not isinstance(suite,list):
                continue
            j=0
            while j<len(suite):
                a=suite[j]
                j+=1
                kind=shape(a)
                if not kind:
                    continue
                group=[a]
                while j<len(suite) and shape(suite[j])==kind and suite[j].lineno==group[-1].end_lineno+1:
                    group.append(suite[j])
                    j+=1
                if len(group)<2:
                    continue
                names=[ast.unparse(b.targets[0]) for b in group]
                assert len(set(names))==len(names)
                literal=raw[a.lineno-1].strip().split(" = ",1)[1]
                before="".join(raw[a.lineno-1:group[-1].lineno])
                after=" "*a.col_offset+" = ".join(names+[literal])+"\n"
                assert len(after)<=130
                changes.append((a.lineno,before,after,names))
    changes.sort()
    out=raw.copy()
    sites=[]
    adjustment=0
    for line,old,new,names in changes:
        sites.append(dict(old_line=line,line=line-adjustment,targets=names,saved=len(old.encode())-len(new.encode())))
        adjustment+=len(names)-1
    for line,old,new,names in reversed(changes):
        assert "".join(out[line-1:line-1+len(names)])==old
        out[line-1:line-1+len(names)]=[new]
    compact="".join(out)
    restored=compact.splitlines(keepends=True)
    for line,old,new,names in changes:
        assert restored[line-1]==new
        restored[line-1:line]=old.splitlines(keepends=True)
    assert "".join(restored)==source
    selected={r["line"]:r["targets"] for r in sites}
    class Expand(ast.NodeTransformer):
        def visit_Assign(self,z):
            if z.lineno not in selected:
                return z
            assert list(map(ast.unparse,z.targets))==selected.pop(z.lineno)
            assert isinstance(z.value,ast.Constant)
            return [ast.Assign(targets=[target],value=z.value,type_comment=None) for target in z.targets]
    assert ast.dump(Expand().visit(ast.parse(compact)))==ast.dump(tree) and not selected
    checks=prove(source,compact,sites)
    assert len(source.encode())-len(compact.encode())==sum(r["saved"] for r in sites)
    return compact,dict(sites=sites,saved=len(source.encode())-len(compact.encode()),**checks)

def prove(before,after,sites):
    groups={item["line"]:item for item in sites}
    seen=set()
    bodies=[]
    allocations={}
    for x,y in zip(code_units(before),code_units(after),strict=True):
        for attr in ("co_qualname","co_flags","co_argcount","co_posonlyargcount","co_kwonlyargcount","co_nlocals",
                     "co_names","co_varnames","co_freevars","co_cellvars","co_exceptiontable"):
            assert getattr(x,attr)==getattr(y,attr),(x.co_qualname,attr)
        def values(c):
            return [(type(v),v.co_qualname if isinstance(v,types.CodeType) else v) for v in c.co_consts]
        assert values(x)==values(y)
        if x.co_stacksize!=y.co_stacksize:
            allocations[y.co_qualname]=[x.co_stacksize,y.co_stacksize]
        if x.co_code==y.co_code:
            continue
        a=list(dis.get_instructions(x))
        b=list(dis.get_instructions(y))
        assert len(a)==len(b) and len(x.co_code)==len(y.co_code)
        i=0
        while i<len(b):
            start=b[i].positions.lineno
            if start not in groups or b[i].opname!="LOAD_CONST":
                assert (a[i].offset,a[i].opcode,a[i].arg)==(b[i].offset,b[i].opcode,b[i].arg),(x.co_qualname,i,a[i],b[i])
                i+=1
                continue
            r=groups[start]
            assert start not in seen and a[i].positions.lineno==r["old_line"]
            seen.add(start)
            old=[]
            new=[]
            const=("LOAD_CONST",a[i].arg)
            new.append(const)
            for k,name in enumerate(r["targets"]):
                old.append(const)
                if k+1<len(r["targets"]):
                    new.append(("COPY",1))
                if name.startswith("self."):
                    writes=[("LOAD_FAST",y.co_varnames.index("self")),("STORE_ATTR",y.co_names.index(name[5:]))]
                else:
                    writes=[("STORE_FAST",y.co_varnames.index(name))]
                old.extend(writes)
                new.extend(writes)
            assert len(old)==len(new)
            for code,expected in ((a,old),(b,new)):
                segment=code[i:i+len(expected)]
                assert [(v.opname,v.arg) for v in segment]==expected,(r,segment)
                assert not any(v.is_jump_target for v in segment[1:])
            assert a[i].offset==b[i].offset and a[i+len(old)-1].offset==b[i+len(new)-1].offset
            i+=len(new)
        bodies.append(y.co_qualname)
    assert seen==set(groups)
    return dict(bodies=bodies,frame_stack_changes=allocations,constant_loads_replaced_by_copy=sum(len(r["targets"])-1 for r in sites))

if __name__=="__main__":
    path=Path(sys.argv[1])
    s=path.read_text()
    assert sha256(s.encode()).hexdigest()==PIN
    changed,stat=scalars(s)
    Path(sys.argv[2]).write_text(changed)
    print(json.dumps(dict(control=PIN,built=sha256(changed.encode()).hexdigest(),size=len(changed.encode()),**stat),indent=2))
