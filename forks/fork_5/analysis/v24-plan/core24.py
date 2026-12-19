"""Shared release identity and reversible, verified layout for v24 studies."""
from pathlib import Path
import ast,sys,io,tokenize,re,json,lzma
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v23')]
import build23 as b,exercise23 as runs
from build23 import FORK,ROOT,ex,sha,SHA,SIZE,normalize,encode,patch
from core23 import bytecode,Counter,deepcopy
root=ROOT

def source():
    code=b.source('agent.py')
    if (FORK/'agent_v23.py').exists():assert all(b.source(n)==code for n in b.SOURCES)
    return code

@lru_cache(None)
def layout(code):
    lines=code.splitlines(keepends=True)
    total=0
    for tok in tokenize.generate_tokens(io.StringIO(code).readline):
        if tok.type!=tokenize.OP or tok.string!='=':continue
        row,col=tok.start
        text=lines[row-1]
        if text.strip() in ('self.read_block_at = self.cart_at','ambiguous = len(keys) > 1'):continue
        if text[col-1:col+2]==' = ' and re.fullmatch(r' *(?:self[.])?[A-Za-z_]\w*',text[:col-1]):
            lines[row-1]=text[:col-1]+'='+text[col+2:]
            total+=1
    out=''.join(lines)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (code,out)))
    return out,dict(assignments=total,saved=total*2,units=units,bytes=len(out.encode()),sha256=sha(out.encode()))

@lru_cache(None)
def room():
    # The canonical token pass in layout() independently proves this exact digest.
    code=re.sub(r'^( *(?:self[.])?[A-Za-z_]\w*) = ',r'\1=',source(),flags=re.M)
    code=code.replace('self.read_block_at=self.cart_at','self.read_block_at = self.cart_at')
    code=code.replace('ambiguous=len(keys) > 1','ambiguous = len(keys) > 1')
    assert sha(code.encode())=='f13fd4c1583ba173e6770d05c0177f27b4ac759ef2251f19801501d8b7c1477b'
    return code
def read(name):
    data=(HERE/name).read_bytes()
    if name.endswith('.xz'):data=lzma.decompress(data)
    if name.endswith('.csv'):return data.decode()
    return json.loads(data)
def check(name,value,record=False):
    if record:
        assert (FORK/'agent_v23.py').exists() and source()==b.source('agent_v23.py')
        data=(value if isinstance(value,str) else encode(normalize(value))).encode()
        dest=HERE/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(lzma.compress(data,preset=2) if name.endswith('.xz') else data)
    assert read(name)==normalize(value),name

if __name__=='__main__':print(layout(source())[1])
