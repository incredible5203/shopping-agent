"""Shared release identity and reversible, verified layout for v33 studies."""
from pathlib import Path
import ast,sys,io,tokenize,re,json,lzma
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v32')]
import build32 as b,exercise32 as runs
from build32 import FORK,ROOT,ex,sha,SHA,SIZE,normalize,encode,patch
from core32 import bytecode,Counter,deepcopy
root=ROOT

def source():
    code=b.source('agent.py')
    if (FORK/'agent_v32.py').exists():assert all(b.source(n)==code for n in b.SOURCES)
    return code

@lru_cache(None)
def squeeze(code):
    # Only redundant grouping. Keep the line layout, names, strings and indentation.
    lines=code.encode().splitlines(keepends=True)
    cuts=set()
    for node in ast.walk(ast.parse(code)):
        if isinstance(node,(ast.Assign,ast.Return)):
            v=node.value
            if not isinstance(v,ast.Tuple) or not v.elts or isinstance(v.elts[0],ast.Tuple) or v.end_lineno!=v.lineno:continue
            i,start,end=v.lineno-1,v.col_offset,v.end_col_offset
            if lines[i][start:start+1]==b'(' and lines[i][end-1:end]==b')':
                cuts.update(((i,start),(i,end-1)))
        if not isinstance(node,ast.BoolOp):continue
        for v in node.values:
            if v.lineno!=v.end_lineno or not isinstance(v,(ast.UnaryOp,ast.Compare,ast.Call,ast.Attribute,ast.Name)):continue
            i,start,end=v.lineno-1,v.col_offset,v.end_col_offset
            if lines[i][start-1:start]==b'(' and lines[i][end:end+1]==b')':
                cuts.update(((i,start-1),(i,end)))
    for i,j in sorted(cuts,reverse=True):lines[i]=lines[i][:j]+lines[i][j+1:]
    return b''.join(lines).decode()

@lru_cache(None)
def layout(code):
    out=squeeze(code)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (code,out)))
    return out,dict(saved=len(code)-len(out),units=units,bytes=len(out.encode()),sha256=sha(out.encode()))

@lru_cache(None)
def room():
    code=squeeze(source())
    assert len(code.encode())<SIZE
    return code

def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    if name.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(name,value,record=False):
    if record:
        assert (FORK/'agent_v32.py').exists() and source()==b.source('agent_v32.py')
        data=(value if isinstance(value,str) else encode(normalize(value))).encode()
        dest=HERE/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(lzma.compress(data,preset=2) if name.endswith('.xz') else data)
    assert read(name)==normalize(value),name

if __name__=='__main__':print(layout(source())[1])
