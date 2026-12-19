"""Shared release identity and reversible, verified layout for v29 studies."""
from pathlib import Path
import ast,sys,io,tokenize,re,json,lzma
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v28')]
import build28 as b,exercise28 as runs
from build28 import FORK,ROOT,ex,sha,SHA,SIZE,normalize,encode,patch
from core28 import bytecode,Counter,deepcopy
root=ROOT

def source():
    code=b.source('agent.py')
    if (FORK/'agent_v28.py').exists():assert all(b.source(n)==code for n in b.SOURCES)
    return code

def squeeze(code,offset=4):
    lines=code.splitlines(keepends=True)
    stack=[]
    seen=set()
    for tok in tokenize.generate_tokens(io.StringIO(code).readline):
        n,j=tok.start
        if n>len(lines):break
        row=lines[n-1]
        if n not in seen and stack and j>stack[0]+offset and not row[:j].strip() and tok.type not in (tokenize.NL,tokenize.NEWLINE):
            lines[n-1]=' '*(stack[0]+offset)+row[j:]
        seen.add(n)
        if tok.type!=tokenize.OP:continue
        if tok.string in ('{','[','('):stack.append(len(row)-len(row.lstrip()))
        elif tok.string in ('}',']',')'):stack.pop()
    assert not stack
    # Keep the existing source anchors and remove redundant separator spaces.
    positions=[]
    for tok in tokenize.generate_tokens(io.StringIO(''.join(lines)).readline):
        if tok.type==tokenize.OP and tok.string==',':
            n,j=tok.end
            if lines[n-1][j:j+1]==' ' and lines[n-1][j+1:j+2] not in (' ','\n'):
                positions.append((n-1,j))
    for n,j in reversed(positions):lines[n]=lines[n][:j]+lines[n][j+1:]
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
    assert len(code.encode())<897503
    return code

def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    if name.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(name,value,record=False):
    if record:
        assert (FORK/'agent_v28.py').exists() and source()==b.source('agent_v28.py')
        data=(value if isinstance(value,str) else encode(normalize(value))).encode()
        dest=HERE/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(lzma.compress(data,preset=2) if name.endswith('.xz') else data)
    assert read(name)==normalize(value),name

if __name__=='__main__':print(layout(source())[1])
