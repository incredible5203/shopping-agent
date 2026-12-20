"""Install only the frozen v78 successor selected by the v79 review."""
from pathlib import Path
from hashlib import sha256
import ast,sys,json,runpy,subprocess
H=Path(__file__).parent
P=H.parent/'v79-plan'
F=Path('forks/fork_2')
assert P.parent.parent.resolve()==F.resolve()
T=runpy.run_path(str(P/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
PLAN='e32dcd0939e01a62b960822ad42d70011d0125a8'
PIN='efa71a6e4a74f024d9eed983ea480ab9bba27464f82102ea9ae2f5d6236cc825'
def build():
    raw=T['build']('nrac').encode()
    assert len(raw)==899945<900000 and sha256(raw).hexdigest()==PIN
    return raw
def validate(root):
    assert __debug__
    raw=build()
    paths=git('ls-tree','-r',PLAN,'--',str(P),str(F/'agent_v78.py'),str(F/'agent_v78.json'),
        str(F/'update-plan-agent-v79-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==38 and git('hash-object','--',*[r.split('\t')[1]for r in paths]).decode().splitlines()==[r.split()[2]for r in paths]
    q=root/'work'
    report=read(P/'audit-Codex.json')
    assert report['selected']=='nrac' and read(q/'layout.json')==report['layout']==T['proof']()
    for arm in T['arms']:
        b=T['build'](arm).encode()
        assert len(b)<900000 and b==(q/'arms'/(arm+'.py')).read_bytes()
        assert report['sources'][arm]==read(q/'sources.json')['trials'][arm]==dict(bytes=len(b),room=899999-len(b),sha256=sha256(b).hexdigest())
    # Verify a reverse transformation independently from the forward generator.
    layout=T['build']('layout')
    tree=ast.parse(raw)
    def single(kind,where):
        item,=[node for node in ast.walk(tree)if isinstance(node,kind) and where(node)]
        return item
    expr=lambda text:ast.dump(ast.parse(text,mode='eval').body)
    same=lambda a,b:ast.dump(a)==ast.dump(b)
    word=single(ast.Constant,lambda x:x.lineno==2269 and isinstance(x.value,str) and x.value.startswith('wait for my (approval|permission)|'))
    word.value=word.value.replace('(approval|permission)','approval')
    hits=[c for c in ast.walk(tree)if isinstance(c,ast.Call)and c.lineno in (7966,8152)
        and len(c.args)==2 and getattr(c.args[0],'id',None)=='inscription']
    assert sorted(c.lineno for c in hits)==[7966,8152]
    for c in hits:
        assert ast.dump(c.args[1])==expr("' '.join(v.lower().split()).rstrip('.!')")
        c.args[1]=ast.parse("v.strip().lower().rstrip('.!')",mode='eval').body
    step=single(ast.If,lambda x:x.lineno==8153)
    assert ast.dump(step.test)==expr("not ordinary") and len(step.body)==1
    assert same(step.body[0],ast.parse("self.delivery_turn,self.delivery_term=self.msg_used,active").body[0])
    step.body=ast.parse("self.delivery_turn=self.msg_used").body
    fn=single(ast.FunctionDef,lambda x:x.name=='note_reply')
    renew,=[x for x in fn.body if x.lineno==8171]
    expected=ast.parse("""if getattr(self,'delivery_turn',-1)==self.msg_used-1:
    if self.reply_failed or (direct and topic and (literal or re.fullmatch(delivery,instruction))):
        self.delivery_turn=self.msg_used
    elif direct and topic and not self.pay_term and instruction in ('go ahead','i approve','please pay now','you may pay now'):
        self.pay_term=self.delivery_term""")
    assert same(renew,expected.body[0])
    fn.body.remove(renew)
    assert same(tree,ast.parse(layout))
    return raw
if __name__=='__main__':
    root=Path(sys.argv[1])
    raw=validate(root)
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v78.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
