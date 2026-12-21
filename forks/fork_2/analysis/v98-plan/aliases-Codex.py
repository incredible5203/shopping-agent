"""Recognize the v97 getattr alias during graph extraction without changing offsets or bytecode."""
from pathlib import Path
import runpy,inspect,ast
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J.parent/'v94-dependencies/graph-Codex.py'))
def index(raw):
    tree=ast.parse(raw)
    bindings=[n for n in ast.walk(tree)if isinstance(n,ast.Name)and n.id=='_ga'and isinstance(n.ctx,ast.Store)]
    assert len(bindings)==1 and raw.splitlines()[bindings[0].lineno-1]=='_ga=getattr'
    pattern="            if name in ('getattr','setattr','hasattr','delattr')"
    body=inspect.getsource(G['index'])
    assert body.count(pattern)==1
    env=G['index'].__globals__.copy()
    exec(compile(body.replace(pattern,"            if name=='_ga':name='getattr'\n"+pattern),'alias-aware-index','exec'),env)
    result=env['index'](raw)
    calls=[n for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='_ga'
        and isinstance(n.args[0],ast.Name)and n.args[0].id=='self'and isinstance(n.args[1],ast.Constant)]
    seen={(key.split('.',1)[1],line,col) for key,rows in result['fields'].items()for fn,line,col,op in rows if op=='optional-read'}
    assert calls and all((n.args[1].value,n.lineno,n.col_offset)in seen for n in calls)
    return result
