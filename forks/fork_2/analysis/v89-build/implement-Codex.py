"""Reproduce the v89 decision from immutable inputs and restore every v88 byte separately."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import sys,json,runpy,ast
if not __debug__ or not sys.flags.isolated:raise SystemExit('Use python3 -IB')
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
F=J.parent.parent
E=J.parent/'v89-plan'
PLAN='bc5b1f2f44c7b063872b65825a06c3c625c3f761'
BASE='1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6'
PIN='a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e'
def git(*args):return check_output(['git',*map(str,args)])
def read(p):return json.loads(p.read_bytes())
def inverse(s):
    def edit(x,y):
        nonlocal s
        assert s.count(x)==1,x
        s=s.replace(x,y)
    def row(fragment):
        found,=[line for line in s.splitlines(True)if fragment in line]
        return found
    edit(row('adj=getattr(self,\'eta\',{}).get(self.msg_used)'),'')
    edit(row('arrive\\??\',instruction)):self.resumed_at=turn'),'')
    edit("and((moving:=limit=='hold'or getattr(self,'delivery_turn',-1)==turn-1)or adj)and((arrival:=full(",
        "and(limit=='hold'or getattr(self,'delivery_turn',-1)==turn-1)and full(")
    edit("instruction))or adj and(instruction=='wait'or full(no_charge,instruction)))and (direct or any(",
        "instruction)and (direct or any(")
    edit(":\n                if active or adj:self.eta={turn:active or adj}\n                if moving and arrival:self.delivery_turn,",":self.delivery_turn,")
    edit("if (prior_eta:=getattr(self,'delivery_turn',-1)==turn-1)or adj:","if getattr(self,'delivery_turn',-1)==turn-1:")
    edit(":\n                if prior_eta:self.delivery_turn=turn\n                if adj and(self.reply_failed or known):self.eta={turn:adj}",":self.delivery_turn=turn")
    edit('self.pay_term=adj or self.delivery_term','self.pay_term=self.delivery_term')
    edit('self.pay_term=min(adj or self.delivery_term','self.pay_term=min(self.delivery_term')
    return s
def structure(s):
    tree=ast.parse(s)
    fn,=[f for f in ast.walk(tree)if isinstance(f,ast.FunctionDef)and f.name=='note_reply']
    assert fn.lineno==7895
    fn.body=[]
    return ast.dump(tree)
def build():
    files=[E,F/'agent_v88.py',F/'agent_v88.json',F/'update-plan-agent-v89-Codex-2026-12-21.md',
           E.parent/'v88-plan/renewal-Codex.py',E.parent/'v88-plan/veto-Codex.py']
    tree=git('ls-tree','-r',PLAN,'--',*files).decode().splitlines()
    assert len(tree)==87
    assert git('hash-object','--',*[r.split('\t')[1]for r in tree]).decode().splitlines()==[r.split()[2]for r in tree]
    original=(F/'agent_v88.py').read_bytes()
    assert len(original)==899075 and sha256(original).hexdigest()==BASE
    T=runpy.run_path(str(E/'trials-Codex.py'))
    result=T['build']('joint89')
    assert result==T['R']['trial'](T['build']('amount'),'factual')==T['A']['patch'](T['build']('factual'))
    raw=result.encode()
    assert len(raw)==899692 and sha256(raw).hexdigest()==PIN
    assert inverse(result).encode()==original
    assert structure(result)==structure(original.decode())
    compile(raw,'agent.py','exec')
    return raw
if __name__=='__main__':
    raw=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/n).exists()for n in ('agent_v89.py','agent_v89.json','dist/gate-v89.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v88.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    else:assert not sys.argv[1:]
    print(len(raw),PIN,flush=True)
