"""Shared release identity and reversible, verified layout for v23 studies."""
from pathlib import Path
import ast,sys,io,tokenize,re,json,lzma
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v22')]
import build22 as b,exercise22 as runs
from build22 import FORK,ROOT,ex,sha,SHA,SIZE,normalize,encode,patch
from core22 import bytecode,Counter,deepcopy
root=ROOT

def source():
    code=b.source('agent.py')
    if (FORK/'agent_v22.py').exists():
        assert all(b.source(n)==code for n in b.SOURCES)
    return code

@lru_cache(None)
def layout(code):
    lines=code.splitlines(keepends=True)
    total=0
    for tok in tokenize.generate_tokens(io.StringIO(code).readline):
        if tok.type!=tokenize.OP or tok.string!='=':continue
        row,col=tok.start
        text=lines[row-1]
        if text[col-1:col+2]==' = ' and re.fullmatch(r' *[A-Za-z_]{1,4}',text[:col-1]):
            lines[row-1]=text[:col-1]+'='+text[col+2:]
            total+=1
    out=''.join(lines)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (code,out)))
    return out,dict(assignments=total,saved=total*2,units=units,bytes=len(out.encode()),sha256=sha(out.encode()))

def room():return layout(source())[0]
def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    if name.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(name,value,record=False):
    if record:
        assert (FORK/'agent_v22.py').exists() and source()==b.source('agent_v22.py')
        data=(value if isinstance(value,str) else encode(normalize(value))).encode()
        dest=HERE/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(lzma.compress(data,preset=2) if name.endswith('.xz') else data)
    assert read(name)==normalize(value),name

if __name__=='__main__':print(layout(source())[1])
