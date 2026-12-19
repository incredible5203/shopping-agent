"""Shared release identity and reversible, verified layout for v25 studies."""
from pathlib import Path
import ast,sys,io,tokenize,re,json,lzma
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v24')]
import build24 as b,exercise24 as runs
from build24 import FORK,ROOT,ex,sha,SHA,SIZE,normalize,encode,patch
from core24 import bytecode,Counter,deepcopy
root=ROOT

def source():
    code=b.source('agent.py')
    if (FORK/'agent_v24.py').exists():assert all(b.source(n)==code for n in b.SOURCES)
    return code

PATTERN='^( *(?:(?:if |elif |return |while )?(?:self\\.)?[a-zA-Z_]\\w*|[a-zA-Z_]\\w*(?:, *\\w+)+|[a-zA-Z_]\\w*: [^\\n#=]{1,40})) (==|!=|>=|<=|>|<|=) '
def compact(m):
    if m[2]=='=' and m[1].strip() in ('self.read_block_at','ambiguous'):return m[0]
    return m[1]+m[2]

def squeeze(code):return re.sub(PATTERN,compact,code,flags=re.M)

@lru_cache(None)
def layout(code):
    out=squeeze(code)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (code,out)))
    return out,dict(saved=len(code)-len(out),units=units,bytes=len(out.encode()),sha256=sha(out.encode()))

@lru_cache(None)
def room():
    code=squeeze(source())
    assert sha(code.encode())=='3da5bbca6edc1a1c41c067c5767faa09b56243ced079186eb02ea9f5b14f0bdc'
    return code

def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    if name.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(name,value,record=False):
    if record:
        assert (FORK/'agent_v24.py').exists() and source()==b.source('agent_v24.py')
        data=(value if isinstance(value,str) else encode(normalize(value))).encode()
        dest=HERE/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(lzma.compress(data,preset=2) if name.endswith('.xz') else data)
    assert read(name)==normalize(value),name

if __name__=='__main__':print(layout(source())[1])
