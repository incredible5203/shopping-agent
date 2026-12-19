"""Measure ordinary source syntax alternatives with identical ASTs and compiled constants."""
from pathlib import Path
import ast,io,sys,tokenize
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v20')]
import build20 as b
from build20 import c,sha,FORK,ROOT,ex,SHA
from core20 import bytecode,normalize,encode,patch

@lru_cache(None)
def layout(source):
    tree=ast.parse(source)
    raw=source.encode()
    lines=raw.splitlines(keepends=True)
    offsets=set()
    for t in tokenize.generate_tokens(io.StringIO(source).readline):
        if t.string!=',' or not t.line.strip().startswith('def '):continue
        row,col=t.end
        if t.line[col:col+1]==' ' and not t.line[col+1].isspace():
            offsets.add((row-1,len(t.line[:col].encode())))
    commas=len(offsets)
    # A sole generator argument needs only the delimiters of the call.
    for n in ast.walk(tree):
        if not (isinstance(n,ast.Call) and len(n.args)==1 and not n.keywords and
                isinstance(n.args[0],ast.GeneratorExp)):continue
        g=n.args[0]
        if n.lineno!=n.end_lineno:continue
        i,j,k=n.lineno-1,g.col_offset,g.end_col_offset
        if lines[i][j-1:j+1]==b'((' and lines[i][k-1:k+1]==b'))' and k+1==n.end_col_offset:
            offsets.update(((i,j),(i,k-1)))
    for i,j in sorted(offsets,reverse=True):
        assert lines[i][j:j+1] in (b' ',b'(',b')')
        lines[i]=lines[i][:j]+lines[i][j+1:]
    out=b''.join(lines)
    assert ast.dump(tree)==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<store>','exec',dont_inherit=True) for x in (raw,out)))
    return out.decode(),dict(commas=commas,expressions=(len(offsets)-commas)//2,units=units,
                             saved=len(raw)-len(out),bytes=len(out),sha256=sha(out))

def room():
    return layout(b.source('agent_v20.py'))[0]

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    print(layout(b.source('agent.py'))[1])
