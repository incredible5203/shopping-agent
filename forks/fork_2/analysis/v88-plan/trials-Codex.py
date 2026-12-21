"""Generate disposable v88 candidates only. The frozen v87 source is the control."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy
J=Path(__file__).parent
F=J.parent.parent
pin='c0a0f8989db45b16b2c41e10cc4dc7a1fb60cabb9ba41bc1a2ba1bd4e442b927'
base=(F/'agent_v87.py').read_text()
assert __debug__ and sha256(base.encode()).hexdigest()==pin and len(base.encode())==899880
N=runpy.run_path(str(J/'quantity-words-Codex.py'))
L=runpy.run_path(str(J/'veto-Codex.py'))
S=runpy.run_path(str(J/'scope-Codex.py'))
old='list[str]'
alias='_Strs'
assign=alias+'='+old+'\n'
anchor='_Record=dict[str,Any]\n'
def share(s):
    assert s.count(old)==241 and alias not in s and s.count(anchor)==1
    assert old not in s.split('def agent_main(')[1]
    return s.replace(old,alias).replace(anchor,anchor+assign)
def proof(s):
    smaller=share(s)
    t=ast.parse(smaller)
    assignment,=[n for n in t.body if isinstance(n,ast.Assign)and n.lineno==268]
    assert ast.unparse(assignment.targets[0])==alias and ast.unparse(assignment.value)==old
    t.body.remove(assignment)
    sites={id(x)for f in ast.walk(t)if isinstance(f,ast.FunctionDef)
           for a in [f.returns]+[p.annotation for p in f.args.args+f.args.posonlyargs+f.args.kwonlyargs]
           if a is not None for x in ast.walk(a)}
    count=0
    class Restore(ast.NodeTransformer):
        def visit_Name(self,n):
            nonlocal count
            if n.id==alias:
                assert isinstance(n.ctx,ast.Load)and id(n)in sites
                count+=1
                return assignment.value
            return n
    assert ast.dump(Restore().visit(t))==ast.dump(ast.parse(s))and count==241
    assert smaller.replace(assign,'').replace(alias,old)==s
    assert '__annotations__'not in s and 'get_type_hints'not in s
    return dict(annotations=count,bytes_saved=len(s.encode())-len(smaller.encode()))
def original(arm):
    s=base
    if arm=='final88':return L['anchored'](original('paired88'))
    if arm in ('word','combined88','paired88','widepair88','all88'):s=N['priced'](s)
    if arm in ('adjacent88','combined88','all88'):s=L['patch'](s)
    if arm=='broad88':s=N['expanded'](s)
    if arm in ('terms88','paired88','all88'):s=S['scoped'](s)
    if arm in ('widescope88','widepair88'):s=S['broad'](s)
    if arm in ('delivery88','edit88'):s=S['scoped'](s,(arm[:-2],))
    assert arm in ('terms88','paired88','all88','widescope88','widepair88','delivery88','edit88','current87','shared88','word','adjacent88','combined88','broad88')
    return s
def build(arm):
    return base if arm=='current87'else share(original(arm))
def meta(s):
    b=s.encode()
    return dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'sources.json'
    data=json.loads(path.read_bytes())
    for arm in sys.argv[2:]:
        s=build(arm)
        compile(s,arm,'exec')
        (q/f'arms/{arm}.py').write_text(s)
        data['trials'][arm]=meta(s)
        print(arm,meta(s),flush=True)
    path.write_text(json.dumps(data,sort_keys=True))
