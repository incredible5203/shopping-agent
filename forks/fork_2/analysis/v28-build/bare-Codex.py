"""Optional explicit exit form. Check AST on reinserting None and instruction identity including exception tables."""
import ast,dis,json,runpy,sys,types
from pathlib import Path
from hashlib import sha256
GUARDS=runpy.run_path(str(Path(__file__).with_name("guards-Codex.py")))
def code_shape(text):
    def shape(c):
        return tuple(getattr(c,a) for a in ('co_name','co_qualname','co_argcount','co_posonlyargcount','co_kwonlyargcount','co_stacksize','co_nlocals','co_flags','co_varnames','co_freevars','co_cellvars','co_names','co_code','co_exceptiontable'))+tuple(
             shape(k) if isinstance(k,types.CodeType) else (type(k).__name__,k) for k in c.co_consts)
    return shape(compile(text,"<agent>","exec"))
def bare(source,exclude=GUARDS['EXCLUDE']):
    tree=ast.parse(source)
    raw=source.splitlines(keepends=True)
    names={}
    for n in ast.walk(tree):
        if isinstance(n,ast.FunctionDef):
            for i in range(n.lineno,n.end_lineno+1):
                names[i]=n.name
    rows=[]
    for n in ast.walk(tree):
        if (isinstance(n,ast.Return) and isinstance(n.value,ast.Constant) and n.value.value is None
              and names[n.lineno] not in exclude and raw[n.lineno-1]==" "*n.col_offset+"return None\n"):
            rows.append((n.lineno,names[n.lineno]))
    revised=raw.copy()
    for i,_ in rows:revised[i-1]=raw[i-1].replace('return None','return')
    candidate="".join(revised)
    reverse=ast.parse(candidate)
    at={i for i,_ in rows}
    for ret in ast.walk(reverse):
        if isinstance(ret,ast.Return) and ret.lineno in at:
            assert ret.value is None
            ret.value=ast.Constant(value=None)
            at.remove(ret.lineno)
    assert not at and ast.dump(reverse)==ast.dump(tree)
    for i,_ in rows:revised[i-1]=revised[i-1].replace('return','return None')
    assert "".join(revised)==source
    assert code_shape(source)==code_shape(candidate)
    return candidate,dict(saved=len(source.encode())-len(candidate.encode()),sites=sorted(rows))
if __name__=="__main__":
    path=Path(sys.argv[1])
    s=path.read_text()
    out,stats=bare(s)
    Path(sys.argv[2]).write_text(out)
    print(json.dumps(dict(control=sha256(s.encode()).hexdigest(),built=sha256(out.encode()).hexdigest(),size=len(out.encode()),**stats),indent=2))
