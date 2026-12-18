"""Space feasibility only. Delete spaces on simple assignments, verify exact tokens and code."""
from hashlib import sha256
from pathlib import Path
from types import CodeType
import io,tokenize,sys,ast,json,re

def tokens(text):
    return [(t.type,t.string) for t in tokenize.generate_tokens(io.StringIO(text).readline)]


def code(c):
    return (c.co_name,c.co_qualname,c.co_argcount,c.co_posonlyargcount,c.co_kwonlyargcount,
        c.co_nlocals,c.co_stacksize,c.co_flags,c.co_code,c.co_names,c.co_varnames,c.co_freevars,
        c.co_cellvars,c.co_firstlineno,c.co_exceptiontable,list(c.co_lines()),
        tuple(code(v) if isinstance(v,CodeType) else v for v in c.co_consts))


def inspect(path):
    t=path.read_text()
    lines=t.splitlines(keepends=True)
    loc=[]
    for token in tokenize.generate_tokens(io.StringIO(t).readline):
        if token.type!=tokenize.OP or token.string!="=":continue
        row,col=token.start
        line=lines[row-1]
        if len(loc)<1000 and line[col-1:col+2]==" = " and re.fullmatch(r"    +(?:self\.)?[A-Za-z_]\w* ",line[:col]):
            lines[row-1]=line[:col-1]+"="+line[col+2:]
            loc.append([row,col])
    compact="".join(lines)
    assert tokens(t)==tokens(compact)
    assert ast.dump(ast.parse(t))==ast.dump(ast.parse(compact))
    a,b=(code(compile(raw,"agent.py","exec",dont_inherit=True)) for raw in (t,compact))
    assert a==b
    for row,col in loc:
        line=lines[row-1]
        assert line[col-1]=="="
        lines[row-1]=line[:col-1]+" = "+line[col:]
    assert "".join(lines)==t
    assert len(compact.encode())==len(t.encode())-2*len(loc)
    return dict(control=sha256(t.encode()).hexdigest(),after=sha256(compact.encode()).hexdigest(),
        sites=loc,saved=2*len(loc),room=899999-len(compact.encode()),bytes=len(compact.encode()))


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps({name:inspect(Path(sys.argv[1])/(name+".py")) for name in ("u46","pdc")},sort_keys=True))
