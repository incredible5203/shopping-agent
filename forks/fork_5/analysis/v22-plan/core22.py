"""Source identity, layout and reusable tests for the follow-up to v21."""
from pathlib import Path
import ast,sys,io,tokenize
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v21')]
import build21 as b, exercise21 as runs
from build21 import prior,t,ex,ROOT,FORK,SHA,sha,encode,normalize,patch
from core20 import bytecode,deepcopy,Counter

@lru_cache(None)
def layout(code):
    # Only horizontal spaces following an annotation or a quoted dictionary key.
    lines=code.splitlines(keepends=True)
    offsets=[]
    prev=''
    count=0
    for tok in tokenize.generate_tokens(io.StringIO(code).readline):
        row,col=tok.end
        if tok.string==':' and tok.type==tokenize.OP and tok.line[col:col+1]==' ' and not tok.line[col+1].isspace():
            header=tok.line.lstrip().startswith('def ')
            if header or prev==tokenize.STRING:
                offsets.append((row-1,col))
                count+=header
        prev=tok.type
    for row,col in reversed(offsets):
        v=lines[row]
        lines[row]=v[:col]+v[col+1:]
    out=''.join(lines)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<comparison>','exec',dont_inherit=True) for x in (code,out)))
    return out,dict(headers=count,keys=len(offsets)-count,bytes=len(out.encode()),sha256=sha(out.encode()),
                    saved=len(offsets),units=units)

def room():
    return layout(b.source('agent.py'))[0]

if __name__=='__main__':
    print(layout(b.source('agent.py'))[1])

@lru_cache(None)
def signatures(code):
    # The historical mixed-offer negative control inserts 89 bytes into its own copy.
    # Preserve the line numbers and leave room for the unmodified harness.
    lines=code.splitlines(keepends=True)
    total=0
    for tok in tokenize.generate_tokens(io.StringIO(code).readline):
        if tok.type!=tokenize.OP or tok.string!='->':continue
        row,col=tok.start
        text=lines[row-1]
        if text[col-2:col+3]==') -> ':
            lines[row-1]=text[:col-1]+'->'+text[col+3:]
            total+=1
    out=''.join(lines)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse(out))
    units=bytecode(*(compile(x,'<agent>','exec',dont_inherit=True) for x in (code,out)))
    return out,dict(headers=total,saved=total*2,units=units,bytes=len(out.encode()),sha256=sha(out.encode()))
