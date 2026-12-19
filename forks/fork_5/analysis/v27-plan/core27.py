"""Shared release identity and reversible, verified layout for v27 studies."""
from pathlib import Path
import ast,sys,io,tokenize,re,json,lzma
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v26')]
import build26 as b,exercise26 as runs
from build26 import FORK,ROOT,ex,sha,SHA,SIZE,normalize,encode,patch
from core26 import bytecode,Counter,deepcopy
root=ROOT

def source():
    code=b.source('agent.py')
    if (FORK/'agent_v26.py').exists():assert all(b.source(n)==code for n in b.SOURCES)
    return code

def squeeze(code):
    lines=code.splitlines(keepends=True)
    offsets=[]
    for token in tokenize.generate_tokens(io.StringIO(code).readline):
        if token.type!=tokenize.OP or token.string not in ('+=','-=','+','-','*','/'):continue
        row,col=token.start
        text=lines[row-1]
        stop=token.end[1]
        if col>1 and text[col-1]==' ' and text[stop]==' ' and text[col-2] not in ' \t' and text[stop+1]!=' ':
            offsets.append((row-1,col-1,stop+1,token.string))
    for ix,left,right,value in reversed(offsets):
        lines[ix]=lines[ix][:left]+value+lines[ix][right:]
    return ''.join(lines)

@lru_cache(None)
def layout(code):
    out=squeeze(code)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (code,out)))
    return out,dict(saved=len(code)-len(out),units=units,bytes=len(out.encode()),sha256=sha(out.encode()))

@lru_cache(None)
def room():
    code=squeeze(source())
    assert sha(code.encode())=='2fef59092772c0be75fec1c37224b26608ac75c9bede2872b6210ec6840f9fe2'
    return code

def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    if name.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(name,value,record=False):
    if record:
        assert (FORK/'agent_v26.py').exists() and source()==b.source('agent_v26.py')
        data=(value if isinstance(value,str) else encode(normalize(value))).encode()
        dest=HERE/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(lzma.compress(data,preset=2) if name.endswith('.xz') else data)
    assert read(name)==normalize(value),name

if __name__=='__main__':print(layout(source())[1])
