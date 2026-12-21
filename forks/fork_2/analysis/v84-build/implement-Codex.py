"""Install only the selected dialogue change from the signed-off v84 decision."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy,subprocess
H=Path(__file__).parent
P=H.parent/'v84-plan'
F=Path('forks/fork_2')
assert P.parent.parent.resolve()==F.resolve()and __debug__
T=runpy.run_path(str(P/'trials-Codex.py'))
read=lambda f:json.loads(f.read_bytes())
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
PLAN='e658a21eb6562fa61faabec4a3f2dda855536555'
PIN='9f6c716bc2e8f21a36d8acd0c57c3e8357342c33dc21b0735ef678cb27102cb5'
def build():
    raw=T['build']('psthda').encode()
    assert len(raw)==899893<900000 and sha256(raw).hexdigest()==PIN
    return raw
def reverse(raw):
    prior=(F/'agent_v83.py').read_bytes()
    assert sha256(prior).hexdigest()==T['pin']and len(prior)==899847
    lines=[i for i,(a,b)in enumerate(zip(prior.splitlines(),raw.splitlines(),strict=True),1)if a!=b]
    assert lines==[7947,7984,8064,8070,8079,8084,8179]
    tree=ast.parse(raw)
    assign,=[n for n in ast.walk(tree)if isinstance(n,ast.Assign)and n.lineno==7947]
    assert assign.targets[0].elts.pop().id=='imprint'
    expr=assign.value.elts.pop()
    assert expr.value==r'(?:please )?(?:write|print|engrave) "[^"]+" on (?:the |my )?(?:card|tag|label|box|parcel|plaque)'
    # Independently reverse all new literals, inline the original expression and fold additions.
    expr.value=expr.value.replace('|box|parcel|plaque','')
    patches={7947:['| next (?:mon|tues|wednes|thurs|fri|satur|sun)day','|plaque'],
             8079:['|box|parcel|plaque'],8084:['|plaque'],
             8179:['(?:thanks|thank you)(?: for (?:checking|the information))?|']}
    class Undo(ast.NodeTransformer):
        uses=[]
        def visit_Name(self,n):
            if n.id!='imprint':return n
            assert isinstance(n.ctx,ast.Load)
            self.uses.append(n.lineno)
            return expr
        def visit_Constant(self,n):
            if isinstance(n.value,str)and n.lineno in patches:
                for word in list(patches[n.lineno]):
                    if word in n.value:
                        assert n.value.count(word)==1
                        n.value=n.value.replace(word,'')
                        patches[n.lineno].remove(word)
            return n
        def visit_BinOp(self,n):
            self.generic_visit(n)
            if n.lineno in (8064,8070)and isinstance(n.op,ast.Add)and isinstance(n.left,ast.Constant)and isinstance(n.right,ast.Constant):
                return ast.Constant(n.left.value+n.right.value)
            return n
    u=Undo()
    u.visit(tree)
    assert u.uses==[7984,8064,8070] and not any(patches.values())
    assert ast.dump(tree)==ast.dump(ast.parse(prior))
def validate(root):
    paths=git('ls-tree','-r',PLAN,'--',str(P),str(F/'agent_v83.py'),str(F/'agent_v83.json'),
        str(F/'update-plan-agent-v84-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==30 and git('hash-object','--',*[r.split('\t')[1]for r in paths]).decode().splitlines()==[r.split()[2]for r in paths]
    raw=build()
    report=read(P/'audit-Codex.json')
    assert report['selected']=='psthda'and T['proof']('psthda')==148
    assert raw==(root/'arms/psthda.py').read_bytes()==(root/'broad/arms/psthda.py').read_bytes()
    assert report['sources']['psthda']==read(root/'sources.json')['trials']['psthda']==T['describe']('psthda')
    reverse(raw)
    return raw
if __name__=='__main__':
    raw=validate(Path(sys.argv[1]))
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v83.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
