"""Read the pinned v19 release. No archived agent is loaded."""
from pathlib import Path
import ast, json, lzma, sys, subprocess, types, re
from collections import Counter
from functools import lru_cache
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'v19')]
import build19 as release, exercise19 as tests, history19
from build19 import sha, FORK, ROOT, ex
from trial import encode,normalize,deepcopy
import trial19 as language, measure19 as score, observe3
FREEZE='ab84e104eb3de378c61597432bd488522d5501d8'
BUILD='a53939bddff9e40a0203a7833e59640dc55eae00'
SOURCE=(FORK/'agent_v19.py').read_bytes()
SHA=release.SHA

def read(name):
    raw=(HERE/name).read_bytes()
    if name.endswith('.xz'):raw=lzma.decompress(raw)
    return json.loads(raw)

def save(name,data):
    dest=HERE/name
    dest.parent.mkdir(exist_ok=True,parents=True)
    raw=(data if isinstance(data,str) else encode(data)).encode()
    if name.endswith('.xz'):raw=lzma.compress(raw,preset=2)
    dest.write_bytes(raw)

@lru_cache(None)
def pin():
    assert sha(SOURCE)==SHA and len(SOURCE)==899909
    for name in (*release.SOURCES,'agent_v19.json'):
        path=FORK/name
        assert not path.is_symlink() and path.read_bytes()==release.git(FREEZE,path)
        if name in release.SOURCES:assert path.read_bytes()==SOURCE
    rec=read('../../agent_v19.json')
    assert rec['build_commit']==BUILD and rec['artifact']==dict(bytes=len(SOURCE),sha256=SHA)
    assert rec['gates']['ok'] and read('../v19/behavior.json')['sha256']==SHA
    files=subprocess.check_output(['git','ls-tree','-r','--name-only',FREEZE,'--','analysis'],cwd=FORK).decode().splitlines()
    assert 'analysis/v19/behavior.json' in files
    subprocess.run(['git','diff','--quiet',FREEZE,'--',*files],cwd=FORK,check=True)
    return dict(build=BUILD,freeze=FREEZE,bytes=len(SOURCE),sha256=SHA,
                paid=sha((HERE.parent/'v10-paid/evidence.json.xz').read_bytes()))

def graph():
    with patch.object(observe3,'pin',pin),patch.object(observe3,'SOURCE',SOURCE):
        return observe3.dependencies()

def bytecode(a,b):
    # Compare compiled constants recursively, ignoring only source coordinates.
    for attr in ('co_code','co_flags','co_names','co_varnames','co_argcount','co_posonlyargcount',
                 'co_kwonlyargcount','co_freevars','co_cellvars','co_name','co_qualname',
                 'co_stacksize','co_exceptiontable'):
        assert getattr(a,attr)==getattr(b,attr),(a.co_qualname,attr)
    assert len(a.co_consts)==len(b.co_consts)
    total=1
    for x,y in zip(a.co_consts,b.co_consts):
        assert type(x)==type(y)
        if isinstance(x,types.CodeType):total+=bytecode(x,y)
        else:assert x==y
    return total

@lru_cache(None)
def space():
    tree=ast.parse(SOURCE)
    lines=SOURCE.splitlines(keepends=True)
    spans=set()
    for f in ast.walk(tree):
        if not isinstance(f,ast.FunctionDef):continue
        for n in ast.walk(f):
            if not isinstance(n,ast.AnnAssign) or n.value is None:continue
            if not isinstance(n.target,ast.Name) and not (isinstance(n.target,ast.Attribute)
                    and isinstance(n.target.value,ast.Name) and n.target.value.id=='self'):continue
            assert n.lineno==n.annotation.end_lineno
            spans.add((n.lineno-1,n.target.end_col_offset,n.annotation.end_col_offset))
    for k,i,j in sorted(spans,reverse=True):
        assert lines[k][i:j].startswith(b':')
        lines[k]=lines[k][:i]+lines[k][j:]
    raw=b''.join(lines)
    units=bytecode(*(compile(x,'<store>','exec',dont_inherit=True) for x in (SOURCE,raw)))
    return raw.decode(),dict(assignments=len(spans),units=units,saved=len(SOURCE)-len(raw),sha256=sha(raw))

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    print(pin(),space()[1],flush=True)
    data=graph()
    print(len(data['functions']),len(data['fields']))
    save('dependencies.json.xz',data)
