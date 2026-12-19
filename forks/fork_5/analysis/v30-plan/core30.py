"""Shared release identity and reversible, verified layout for v30 studies."""
from pathlib import Path
import ast,sys,io,tokenize,re,json,lzma
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v29')]
import build29 as b,exercise29 as runs
from build29 import FORK,ROOT,ex,sha,SHA,SIZE,normalize,encode,patch
from core29 import bytecode,Counter,deepcopy
root=ROOT

def source():
    code=b.source('agent.py')
    if (FORK/'agent_v29.py').exists():assert all(b.source(n)==code for n in b.SOURCES)
    return code

from core29 import squeeze as trim
def squeeze(code):
    code=trim(code,2)
    rows=code.splitlines(keepends=True)
    offsets=[tok.end for tok in tokenize.generate_tokens(io.StringIO(code).readline)
             if tok.type==tokenize.OP and tok.string==':' and tok.line[tok.end[1]:].startswith(' ')]
    for n,j in reversed(offsets):rows[n-1]=rows[n-1][:j]+rows[n-1][j+1:]
    return ''.join(rows)

@lru_cache(None)
def layout(code):
    out=squeeze(code)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (code,out)))
    return out,dict(saved=len(code)-len(out),units=units,bytes=len(out.encode()),sha256=sha(out.encode()))

@lru_cache(None)
def room():
    code=squeeze(source())
    assert len(code.encode())<899705
    return code

def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    if name.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(name,value,record=False):
    if record:
        assert (FORK/'agent_v29.py').exists() and source()==b.source('agent_v29.py')
        data=(value if isinstance(value,str) else encode(normalize(value))).encode()
        dest=HERE/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(lzma.compress(data,preset=2) if name.endswith('.xz') else data)
    assert read(name)==normalize(value),name

if __name__=='__main__':print(layout(source())[1])
