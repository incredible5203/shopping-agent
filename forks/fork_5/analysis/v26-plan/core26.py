"""Shared release identity and reversible, verified layout for v26 studies."""
from pathlib import Path
import ast,sys,io,tokenize,re,json,lzma
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v25')]
import build25 as b,exercise25 as runs
from build25 import FORK,ROOT,ex,sha,SHA,SIZE,normalize,encode,patch
from core25 import bytecode,Counter,deepcopy
root=ROOT

def source():
    code=b.source('agent.py')
    if (FORK/'agent_v25.py').exists():assert all(b.source(n)==code for n in b.SOURCES)
    return code

PATTERN=r"(?<=[\w.)\]]) (==|!=|>=|<=|>|<) (?=[\w'\x22(])"
def squeeze(code):
    return ''.join(re.sub(PATTERN,r'\1',line) if not any(t in line for t in (
        'ambiguous = len(keys)', 'self.read_block_at = self.cart_at', ' and not self.process and self.dispatch_hold')) else line
        for line in code.splitlines(keepends=True))

@lru_cache(None)
def layout(code):
    out=squeeze(code)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (code,out)))
    return out,dict(saved=len(code)-len(out),units=units,bytes=len(out.encode()),sha256=sha(out.encode()))

@lru_cache(None)
def room():
    code=squeeze(source())
    assert sha(code.encode())=='1e1a4edba806c6f26cd19736569efe6b69d5577c9ea85ae8151edca2d74ab401'
    return code

def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    if name.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(name,value,record=False):
    if record:
        assert (FORK/'agent_v25.py').exists() and source()==b.source('agent_v25.py')
        data=(value if isinstance(value,str) else encode(normalize(value))).encode()
        dest=HERE/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(lzma.compress(data,preset=2) if name.endswith('.xz') else data)
    assert read(name)==normalize(value),name

if __name__=='__main__':print(layout(source())[1])
