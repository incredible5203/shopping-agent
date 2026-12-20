"""Shared release identity and reversible, verified layout for v38 studies."""
from pathlib import Path
import ast,sys,io,tokenize,re,json,lzma
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v37')]
import build37 as b,exercise37 as runs
from build37 import FORK,ROOT,ex,sha,SHA,SIZE,normalize,encode,patch
from core37 import bytecode,Counter,deepcopy
root=ROOT

def source():
    code=b.source('agent.py')
    if (FORK/'agent_v37.py').exists():assert all(b.source(n)==code for n in b.SOURCES)
    return code

@lru_cache(None)
def squeeze(code):
    # Use raw syntax only when the exact literal survives round-trip comparison.
    rows=code.splitlines(keepends=True)
    for token in reversed(list(tokenize.generate_tokens(io.StringIO(code).readline))):
        if token.type!=tokenize.STRING or token.string[0] not in "'\"" or token.start[0]!=token.end[0]:continue
        proposed='r'+token.string.replace(chr(92)*2,chr(92))
        if len(proposed)>=len(token.string):continue
        try:
            if ast.literal_eval(token.string)!=ast.literal_eval(proposed):continue
        except (ValueError,SyntaxError):continue
        n,i=token.start
        j=token.end[1]
        rows[n-1]=rows[n-1][:i]+proposed+rows[n-1][j:]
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
    assert len(code.encode())<SIZE
    return code

def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    if name.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(name,value,record=False):
    if record:
        assert (FORK/'agent_v37.py').exists() and source()==b.source('agent_v37.py')
        data=(value if isinstance(value,str) else encode(normalize(value))).encode()
        dest=HERE/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(lzma.compress(data,preset=2) if name.endswith('.xz') else data)
    assert read(name)==normalize(value),name

if __name__=='__main__':print(layout(source())[1])
