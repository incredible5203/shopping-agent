"""Optional no-additional-opcode terminal simplifications. Python 3.12 bytecode equality required."""
import ast,dis,collections,json,sys,types
from pathlib import Path
from hashlib import sha256
import runpy
_G=runpy.run_path(str(Path(__file__).with_name("guards-Codex.py")))
PIN,EXCLUDE,audit,code_tree,reserve=(_G[k] for k in ("PIN","EXCLUDE","audit","code_tree","reserve"))
def proposals(source,mode="both",limit=138,excluded=EXCLUDE):
    tree=ast.parse(source)
    raw=source.splitlines(keepends=True)
    names={}
    for n in ast.walk(tree):
        if isinstance(n,ast.FunctionDef):
            for i in range(n.lineno,n.end_lineno+1):
                names[i]=n.name
    choices=[]
    occupied=set()
    if mode!="fall":
        for n in ast.walk(tree):
            for field,kids in ast.iter_fields(n):
                if not isinstance(kids,list): continue
                for a,b in zip(kids,kids[1:]):
                    if not (isinstance(a,ast.If) and not a.orelse and len(a.body)==1 and isinstance(a.body[0],ast.Return) and isinstance(b,ast.Return)):continue
                    if a.body[0].value is None or b.value is None or a.lineno+1!=a.body[0].lineno or b.end_lineno!=b.lineno:continue
                    if not raw[a.lineno-1].lstrip().startswith("if ") or names[a.lineno] in excluded:continue
                    if b.lineno!=a.lineno+2 or a.end_lineno!=a.lineno+1:continue
                    if any(isinstance(v,(ast.IfExp,ast.Yield,ast.YieldFrom,ast.NamedExpr,ast.Lambda)) for v in ast.walk(a)): continue
                    if any(isinstance(v,(ast.IfExp,ast.Yield,ast.YieldFrom,ast.NamedExpr,ast.Lambda)) for v in ast.walk(b)): continue
                    def operand(ret):
                        expr=raw[ret.lineno-1].strip()[7:]
                        return "("+expr+")" if isinstance(ret.value,ast.Tuple) else expr
                    cond=raw[a.lineno-1].strip()[3:-1]
                    if isinstance(a.test,ast.BoolOp):cond="("+cond+")"
                    new=" "*a.col_offset+"return "+operand(a.body[0])+" if "+cond+" else "+operand(b)+"\n"
                    if len(new)>limit:continue
                    z=ast.parse(new.strip()).body[0]
                    if not isinstance(z.value,ast.IfExp):continue
                    assert [ast.dump(x) for x in (a.test,a.body[0].value,b.value)]==[ast.dump(x) for x in (z.value.test,z.value.body,z.value.orelse)]
                    start=a.lineno-1;end=b.end_lineno
                    before="".join(raw[start:end])
                    choices.append((start,end,before,new,names[a.lineno],"expression"))
                    occupied.add(b.lineno)
    if mode!="expr":
        for n in ast.walk(tree):
            if isinstance(n,ast.FunctionDef) and len(n.body)>1 and n.name not in excluded:
                z=n.body[-1]
                if z.lineno not in occupied and isinstance(z,ast.Return) and isinstance(z.value,ast.Constant) and z.value.value is None and raw[z.lineno-1].strip()=="return None":
                    choices.append((z.lineno-1,z.lineno,raw[z.lineno-1],"",n.name,"fall"))
    return sorted(choices)

def emit(s,changes):
    lines=s.splitlines(keepends=True)
    for i,j,old,new,name,kind in reversed(changes):
        assert "".join(lines[i:j])==old
        lines[i:j]=[new]
    result="".join(lines)
    expanded=result.splitlines(keepends=True)
    for i,j,old,new,name,kind in changes:
        rows=new.count("\n")
        assert "".join(expanded[i:i+rows])==new
        expanded[i:i+rows]=old.splitlines(keepends=True)
    assert "".join(expanded)==s
    return result

def simplify(s,mode="both",limit=138):
    choices=proposals(s,mode,limit)
    original=code_tree(s)
    def check(txt):
        failed=set()
        for x,y in zip(original,code_tree(txt),strict=True):
            assert x.co_qualname==y.co_qualname
            for attr in ("co_argcount","co_posonlyargcount","co_kwonlyargcount","co_stacksize","co_nlocals",
                         "co_flags","co_varnames","co_freevars","co_cellvars","co_names","co_code","co_exceptiontable"):
                if getattr(x,attr)!=getattr(y,attr):
                    failed.add(x.co_name)
        return failed
    rejected=check(emit(s,choices))
    rows=[p for p in choices if p[4] not in rejected]
    out=emit(s,rows)
    assert not check(out)
    counts=collections.Counter()
    for i,j,old,new,name,kind in rows:counts[kind]+=len(old.encode())-len(new.encode())
    return out,dict(saved=len(s.encode())-len(out.encode()),counts=counts,sites=len(rows),rejected=sorted(rejected),changes=[dict(name=p[4],line=p[0]+1,kind=p[5]) for p in rows])

if __name__=="__main__":
    path=Path(sys.argv[1])
    s=path.read_text()
    assert sha256(s.encode()).hexdigest()==PIN
    changed,stat=simplify(s,*sys.argv[3:4])
    Path(sys.argv[2]).write_text(changed)
    print(json.dumps(dict(control=PIN,built=sha256(changed.encode()).hexdigest(),size=len(changed.encode()),**stat),indent=2))
