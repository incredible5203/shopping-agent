"""Audit indirect getattr through two immutable module names while indexing the original compiled program."""
from pathlib import Path
import runpy,inspect,ast
from collections import Counter
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J.parent/'v94-dependencies/graph-Codex.py'))
def index(raw):
    tree=ast.parse(raw)
    aliases={'PERMIT':'checkout_permission','DENY':'checkout_blocked'}
    names=set(aliases)|{'_ga'}
    definitions=[n for n in ast.walk(tree)if isinstance(n,ast.Name)and n.id in names and not isinstance(n.ctx,ast.Load)]
    assert Counter(n.id for n in definitions)==Counter({'_ga':1,'PERMIT':1,'DENY':1})
    assert not any(isinstance(n,ast.arg)and n.arg in names for n in ast.walk(tree))
    assert {raw.splitlines()[n.lineno-1]for n in definitions}=={'_ga=getattr',*(k+'='+repr(v)for k,v in aliases.items())}
    pattern="            if name in ('getattr','setattr','hasattr','delattr')"
    key='                key=n.args[1]'
    body=inspect.getsource(G['index'])
    assert body.count(pattern)==body.count(key)==1
    env=dict(G['index'].__globals__,constant_keys=aliases)
    body=body.replace(pattern,"            if name=='_ga':name='getattr'\n"+pattern)
    body=body.replace(key,key+"\n                if isinstance(key,ast.Name)and key.id in constant_keys:key=ast.Constant(constant_keys[key.id])")
    exec(compile(body,'constant-key-index','exec'),env)
    result=env['index'](raw)
    assert not result['unresolved']
    calls=[n for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='_ga'
        and isinstance(n.args[0],ast.Name)and n.args[0].id=='self']
    seen={(key.split('.',1)[1],line,col) for key,rows in result['fields'].items()for fn,line,col,op in rows if op=='optional-read'}
    assert Counter(n.args[1].id for n in calls if isinstance(n.args[1],ast.Name))=={'PERMIT':6,'DENY':5}
    for n in calls:
        key=n.args[1]
        value=key.value if isinstance(key,ast.Constant)else aliases[key.id]
        assert (value,n.lineno,n.col_offset)in seen
    return result
