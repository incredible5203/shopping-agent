"""Reproduce the v1 -> A refactoring. Run in private/oro. Only writes a temporary module."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import typing

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v1-build'))
from offline import load

WORK=Path('/tmp/oro-f4-v1/v2-work')
PIN='1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75'
ALIASES={
    'Rows':'list[dict[str, Any]]', 'Row':'dict[str, Any]', 'Texts':'list[str]',
    'Names':'set[str]', 'Counts':'dict[str, int]', 'TextMap':'dict[str, str]',
    'Pairs':'list[tuple[str, str]]', 'Answers':'list[tuple[int, str, str]]',
    'Ints':'list[int]', 'Flags':'list[tuple[str, bool]]'
}
# All 47 exception payloads differ only by a location literal or the wrapped method name.
PAYLOAD = "{'kind': 'soft_crash', 'where': location, 'error': f'{type(exc).__name__}: {exc}'[:300]}"
LOCATION = r"('\w+'|method\.__name__)"


def original():
    raw=subprocess.check_output(['git','show','e471ca0d2:forks/fork_4/dist/agent.py'],cwd=HERE)
    assert sha256(raw).hexdigest()==PIN
    return raw.decode()


def prepare(src):
    tree=ast.parse(src)
    names={n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}
    names.update(n.name for n in ast.walk(tree) if isinstance(n,(ast.ClassDef,ast.FunctionDef)))
    assert not names.intersection(set(ALIASES)|{'_soft_crash'})
    assert not any(token in src for token in ('__annotations__','get_type_hints','signature('))
    lines=src.splitlines(keepends=True)
    edits=[]
    counts=Counter()
    for node in ast.walk(tree):
        ann=getattr(node,'annotation',getattr(node,'returns',None))
        if ann:
            assert ann.lineno==ann.end_lineno
            edits.append((ann.lineno-1,ann.col_offset,ann.end_col_offset))
    for k,i,j in sorted(edits,reverse=True):
        row=lines[k]
        assert row[:j].isascii()
        seg=row[i:j]
        for tag,code in ALIASES.items():
            seg,n=re.subn(r'\b'+re.escape(code),tag,seg)
            counts[tag]+=n
        lines[k]=row[:i]+seg+row[j:]
    text=''.join(lines)
    headers=''.join(f'{tag} = {code}\n' for tag,code in ALIASES.items())
    kind = r'isinstance\((\w+|self\.budget), \(int, float\)\) and (?:\(not isinstance\(\1, bool\)\)|not isinstance\(\1, bool\))'
    truth = "isinstance(value, (int, float)) and (not isinstance(value, bool))"
    assert "if kind == 'number':\n        return "+truth in src
    def reuse(m):
        return m[0] if text[:m.start()].endswith("if kind == 'number':\n        return ") else "_fits_kind("+m[1]+", 'number')"
    text,n=re.subn(kind,reuse,text)
    counts['reuse_fits_kind']=n-1
    pattern=re.escape(PAYLOAD).replace('location',LOCATION)
    text,n=re.subn(pattern,r'_soft_crash(\1, exc)',text)
    assert n==47
    counts['_soft_crash']=n
    headers+=f'\ndef _soft_crash(location, exc):\n    return {PAYLOAD}\n\n'
    text=text.replace("LIGHT = '",headers+"LIGHT = '",1)
    # Recover the original operator grouping, prompts and call sites before comparing ASTs.
    expanded=text.replace(headers,'',1)
    expanded,n=re.subn(r'_soft_crash\('+LOCATION+r', exc\)',
                       lambda m:PAYLOAD.replace('location',m[1]),expanded)
    assert n==counts['_soft_crash']
    expanded,n=re.subn(r"_fits_kind\((\w+|self\.budget), 'number'\)",lambda m:truth.replace('value',m[1]),expanded)
    assert n==counts['reuse_fits_kind']
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.parse(ALIASES[n.id],mode='eval').body if n.id in ALIASES else n
    assert ast.dump(Expand().visit(ast.parse(expanded)))==ast.dump(tree)
    return text,counts


def annotations(mod):
    checked={}
    for name,value in vars(mod).items():
        if getattr(value,'__module__',None)!=mod.__name__:
            continue
        members=vars(value).items() if isinstance(value,type) else []
        for field,target in [(name,value)]+[(name+'.'+k,f) for k,f in members]:
            if getattr(target,'__annotations__',None):
                try:
                    types=typing.get_type_hints(target,vars(mod))
                except (NameError,TypeError) as error:
                    checked[field]=str(error)
                else:
                    checked[field]=str(types).replace(mod.__name__,'module')
    return checked


if __name__=='__main__':
    source=original()
    WORK.mkdir(exist_ok=True,parents=True)
    ref=WORK/'v1.py'
    ref.write_text(source)
    trial,counts=prepare(source)
    path=WORK/'A.py'
    path.write_text(trial)
    v1,a=load(ref),load(path)
    before,after=annotations(v1),annotations(a)
    assert before==after,[(key,val,after.get(key)) for key,val in before.items() if after.get(key)!=val][:4]
    assert set(vars(a))-set(vars(v1))==set(ALIASES)|{'_soft_crash'}
    assert set(vars(a.Runtime))==set(vars(v1.Runtime))
    print(json.dumps(dict(source=PIN,sha256=a.source_digest,bytes=path.stat().st_size,
                          expanded_ast_equal=True,replacements=counts,annotations_compared=len(before),
                          annotation_errors={k:v for k,v in before.items() if not v.startswith('{')}),indent=2))
