"""Generate scratch versions from the pinned v86 input. No external actions."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy
J=Path(__file__).parent
F=J.parent.parent
pin='2570d27ed7472c04b378af9b33890de5aed220e4fc69c3611d9698df78c5da65'
base=(F/'agent_v86.py').read_text()
assert __debug__ and sha256(base.encode()).hexdigest()==pin and len(base.encode())==899957
A=runpy.run_path(str(J/'arrival-trial-Codex.py'))
R=runpy.run_path(str(J/'edit-Codex.py'))
old='dict[str,Any]'
alias='_Record'
assign=alias+'='+old+'\n'
anchor='def _numeric(value):'
def share(s):
    head,end=s.split('def agent_main(')
    assert head.count(old)==184 and end.count(old)==2 and alias not in s and s.count(anchor)==1
    return head.replace(old,alias).replace(anchor,assign+anchor)+'def agent_main('+end
def proof(s):
    raw=share(s)
    tree=ast.parse(raw)
    stmt,=[n for n in tree.body if isinstance(n,ast.Assign)and n.lineno==267]
    assert ast.unparse(stmt.targets[0])==alias and ast.dump(stmt.value)==ast.dump(ast.parse(old,mode='eval').body)
    tree.body.remove(stmt)
    replaced=0
    sites=set()
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            nonlocal replaced
            if n.id==alias:
                assert isinstance(n.ctx,ast.Load)and id(n)in sites
                replaced+=1
                return stmt.value
            return n
    for f in ast.walk(tree):
        if isinstance(f,ast.FunctionDef):
            for expr in [f.returns]+[a.annotation for a in f.args.args+f.args.kwonlyargs+f.args.posonlyargs]:
                if expr is not None:sites.update(map(id,ast.walk(expr)))
    original=ast.parse(s)
    assert ast.dump(Expand().visit(tree))==ast.dump(original)
    assert replaced==len([n for n in ast.walk(original) if isinstance(n,ast.Subscript)and ast.unparse(n)=='dict[str, Any]'])-2==184
    assert raw.replace(assign,'').replace(alias,old)==s
    assert '__annotations__'not in s and 'get_type_hints'not in s
    return dict(annotations=replaced,bytes_saved=len(s.encode())-len(raw.encode()))
def build(a):
    s=base
    if a=='current':return s
    if a in ('pay','together','verified'):s=A['patch'](s)
    if a in ('edit','together'):s=R['patch'](s)
    if a in ('keep','again','confirmed'):s=R[a](s)
    if a=='verified':s=R['confirmed'](s)
    assert a in ('verified','confirmed','slim','pay','edit','together','keep','again')
    return share(s)
def meta(s):
    b=s.encode()
    return dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
if __name__=='__main__':
    root=Path(sys.argv[1])
    p=root/'sources.json'
    data=json.loads(p.read_bytes())
    for arm in sys.argv[2:]:
        s=build(arm)
        compile(s,arm,'exec')
        (root/f'arms/{arm}.py').write_text(s)
        data['trials'][arm]=meta(s)
        print(arm,meta(s),flush=True)
    p.write_text(json.dumps(data,sort_keys=True))
    print(proof(base))
