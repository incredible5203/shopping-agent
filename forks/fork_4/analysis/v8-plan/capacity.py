"""Reduce only block indentation. Preserve the full program, prompt text and physical lines."""
import ast
from functools import cache
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tokenize as t

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
ROOT=FORK.parents[1]
LAB=Path('/tmp/oro-f4-v1/v8-plan')
BUILD='38ad41b07b9bf3d2de76e65afa9e205dc820400f'
PIN='b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9'
sys.path.insert(0,str(HERE.parent/'v6-plan'))
from layout import equivalent

def read(path):
    return json.loads(path.read_bytes())

def git(commit,name):
    return subprocess.check_output(['git','show',commit+':forks/fork_4/'+name],cwd=ROOT)

def info(s):
    data=s.encode()
    return dict(bytes=len(data),usable=899999-len(data),sha256=sha256(data).hexdigest())

@cache
def control():
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    raw=git(BUILD,'agent.py')
    assert raw==git(BUILD,'dist/agent.py')
    assert len(raw)==899791 and sha256(raw).hexdigest()==PIN
    return raw.decode('utf-8')

def tokens(text):
    return t.generate_tokens(io.StringIO(text).readline)

def levels(text):
    rows={}
    depth=0
    protected=set()
    for token in tokens(text):
        row=token.start[0]
        if token.type==t.INDENT:
            depth+=1
            assert token.string=='    '*depth
        elif token.type==t.DEDENT:
            depth-=1
        elif row not in protected and token.type not in (t.NL,t.NEWLINE,t.ENDMARKER):
            rows.setdefault(row,depth)
        if token.end[0]!=row:
            protected.update(range(row+1,token.end[0]+1))
    assert depth==0
    return rows

def adjust(text,width):
    assert width in (2,3,4)
    lines=text.splitlines(keepends=True)
    for row,depth in levels(text).items():
        line=lines[row-1]
        assert line.startswith('    '*depth),(row,depth)
        lines[row-1]=line[(4-width)*depth:]
    return ''.join(lines)

def stream(text,width):
    for token in tokens(text):
        value=token.string
        if token.type==t.INDENT:
            assert set(value)=={' '} and len(value)%width==0
            value=len(value)//width
        yield token.type,value,token.start[0],token.end[0]

@cache
def reduced():
    return adjust(control(),2)

def check():
    original=control()
    widths={}
    source=list(stream(original,4))
    for width in (4,3,2):
        s=adjust(original,width)
        assert all(a==b for a,b in zip(source,stream(s,width),strict=True))
        assert equivalent(original,s)
        rows=list(zip(original.splitlines(),s.splitlines(),strict=True))
        assert all(a.lstrip(' ')==b.lstrip(' ') for a,b in rows)
        widths[str(width)]=dict(**info(s),changed_lines=sum(a!=b for a,b in rows))
    test='if True:\n    x="""a\n    protected\n    """\n    if x:\n        y=x\n'
    assert equivalent(test,adjust(test,2))
    broken=adjust(test,2).replace('    protected','  protected')
    assert not equivalent(test,broken)
    s=reduced()
    broken=s.replace('if self.left()<2 or not getattr','if self.left()<1 or not getattr')
    assert broken!=s and not equivalent(s,broken)
    return dict(build=BUILD,widths=widths,selected=2,lines=len(original.splitlines()),
                saved=len(original.encode())-len(s.encode()),logical_tokens=len(source),
                identical_tokens_except_block_width=True,identical_ast_and_execution=True,
                rejected_changed_literal=True,rejected_reduced_reserve=True)

if __name__=='__main__':
    LAB.mkdir(exist_ok=True,parents=True)
    for name,s in [('v7',control()),('compact',reduced())]:
        assert info(s)['usable']>=0
        compile(s,'agent.py','exec')
        (LAB/(name+'.py')).write_bytes(s.encode())
    print(json.dumps(check(),sort_keys=True,indent=2))
