"""Install only the frozen v82 successor selected by the v83 review."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy,subprocess
H=Path(__file__).parent
P=H.parent/'v83-plan'
F=Path('forks/fork_2')
assert P.parent.parent.resolve()==F.resolve()
T=runpy.run_path(str(P/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
PLAN='bfd67aa2d80bbe55ce74d9c59b759993b16e4add'
PIN='ab0614a12ebf83b0d9d8e5a787248623e9890369ab667f2f7142ba8988f5fc76'
def build():
    raw=T['build']('mqwax').encode()
    assert len(raw)==899847<900000 and sha256(raw).hexdigest()==PIN
    return raw
def validate(root):
    assert __debug__
    raw=build()
    paths=git('ls-tree','-r',PLAN,'--',str(P),str(F/'agent_v82.py'),str(F/'agent_v82.json'),
        str(F/'update-plan-agent-v83-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==35 and git('hash-object','--',*[r.split('\t')[1]for r in paths]).decode().splitlines()==[r.split()[2]for r in paths]
    q=root/'small'
    report=read(P/'audit-Codex.json')
    assert report['selected']=='mqwax' and read(q/'local.json')==report['local']==T['proof']()
    for arm in T['arms']:
        b=T['build'](arm).encode()
        assert len(b)<900000 and b==(q/'arms'/(arm+'.py')).read_bytes()
        assert report['sources'][arm]==read(q/'sources.json')['trials'][arm]==dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
    reverse(raw)
    return raw
def reverse(raw):
    # Revert the five planned edits using their exact AST positions and verify the whole module.
    tree=ast.parse(raw)
    same=lambda a,b:ast.dump(a)==ast.dump(b)
    value=lambda s:ast.parse(s,mode='eval').body
    stmt=lambda s:ast.parse(s).body[0]
    nodes={(n.lineno,type(n)):n for n in ast.walk(tree)if isinstance(n,(ast.If,ast.Assign))}
    clause=lambda i:nodes[i,ast.If]
    guard=clause(8179).test.values[1].values[1]
    assert isinstance(guard.op,ast.Or)and len(guard.values)==4
    assert same(guard.values[0],value("not known"))
    assert same(guard.values[1],value("full(inscription,instruction)"))
    guard.values[1]=value("literal")
    assert isinstance(guard.values[3],ast.Call)and guard.values[3].func.id=='full'
    guard.values[3]=ast.BoolOp(op=ast.And(),values=[value('direct'),guard.values[3]])
    delivery=nodes[7947,ast.Assign].value.elts[1]
    modifier=r'(?:,? please| today| tomorrow| to (?:my|the) [\w-]+(?: [\w-]+)?)?'
    assert delivery.value.endswith(modifier+r'\??')
    delivery.value=delivery.value[:-len(modifier)-3]+r'\??'
    tag=nodes[8061,ast.Assign]
    assert same(tag,stmt('self.pay_term,self.trait_at=active,turn'))
    tag.targets,tag.value=stmt('self.pay_term=active').targets,value('active')
    assert same(clause(8156).test.values[3].values.pop(1),
                value("len(past)==1 and getattr(self,'trait_at',-1)==turn-1"))
    new=clause(8162).body.pop(1)
    assert same(new,stmt("if not past and direct and not events and not self.process and instruction=='i will pay myself':self.delivery_turn,self.delivery_term=turn,active"))
    assert same(tree,ast.parse(T['local']()))
    # Restore local reuse by comparing matching nodes in the two functions.
    old=ast.parse((F/'agent_v82.py').read_bytes())
    def method(t):
        m,=[n for n in ast.walk(t)if isinstance(n,ast.FunctionDef)and n.name=='note_reply']
        return m
    binding=nodes[7947,ast.Assign]
    assert binding.targets[0].elts.pop(0).id=='trait_query'
    question=binding.value.elts.pop(0)
    counts={'past':0,'trait_query':0}
    def restore(node,original):
        if isinstance(node,ast.Name)and isinstance(node.ctx,ast.Load)and node.id in counts and not same(node,original):
            assert same(original,question if node.id=='trait_query'else value('self.shopper_words'))
            counts[node.id]+=1
            return original
        if isinstance(node,ast.AST):
            assert type(node)==type(original)
            for key,child in ast.iter_fields(node):
                setattr(node,key,restore(child,getattr(original,key)))
        elif isinstance(node,list):
            return [restore(a,b) for a,b in zip(node,original,strict=True)]
        return node
    restore(method(tree),method(old))
    assert counts=={'past':17,'trait_query':3}and same(tree,old)
if __name__=='__main__':
    root=Path(sys.argv[1])
    raw=validate(root)
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v82.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
