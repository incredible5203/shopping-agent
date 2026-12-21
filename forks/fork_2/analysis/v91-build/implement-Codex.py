"""Reproduce the v91 decision and reverse all edits independently against the frozen control."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import ast,json,runpy,sys
if not __debug__ or not sys.flags.isolated:raise SystemExit('Use python3 -IB')
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
F=J.parent.parent
E=J.parent/'v91-plan'
PLAN='cf5ad1b6db7decb784a0facc6a9bef20abca4a0c'
BASE='84061cf2646bffbd1e3794ffc69301a354b45fd569bd42a02dcd6bac188f1315'
PIN='3f8958a46ab542cb4254724173b6ad09f640ae68ae055aeea1b8ee6bce643944'
def git(*args):return check_output(['git',*map(str,args)])
def read(p):return json.loads(p.read_bytes())
def expand(s):
    mark='_FS=frozenset[str]\n_SS=set[str]\n'
    assert s.count(mark)==1 and s.splitlines()[269:271]==mark.splitlines()
    s=s.replace(mark,'')
    assert s.count('_FS')==14 and s.count('_SS')==37
    return s.replace('_FS','frozenset[str]').replace('_SS','set[str]')
def undo(s):
    lines=s.splitlines(True)
    def replace(number,fragment,original):
        assert lines[number-1].count(fragment)==1
        lines[number-1]=lines[number-1].replace(fragment,original)
    replace(8187,"(direct or any(answer=={'data':{'reply':words,k:'buyer'}}or answer=={'reply':{'reply':words,k:'buyer'}}for k in actors))and topic","direct and topic")
    replace(8187,"(u:=full(","full(")
    replace(8187,"(exceeds|is at least) ([0-9]{1,9}) ([a-z]+(?: [a-z]+)?)","(?:exceeds|is at least) [0-9]{1,9} [a-z]+(?: [a-z]+)?")
    replace(8187,",brief)):self.delivery_turn,self.delivery_term=turn,(int(u[2]),u[1]!='exceeds')if u[3]=='us cents'else None",",brief):self.delivery_turn,self.delivery_term=turn,None")
    replace(8194,"if not self.reply_failed","if adj and not self.reply_failed")
    replace(8195,r"or full(r'when (will|would) (it|the order|my order) arrive\??|please wait',instruction)","")
    return ''.join(lines)
def structure(s):
    tree=ast.parse(s)
    fn,=[f for f in ast.walk(tree)if isinstance(f,ast.FunctionDef)and f.name=='note_reply']
    assert fn.lineno==7896
    fn.body=[]
    return ast.dump(tree)
def build():
    files=[E,F/'agent_v90.py',F/'agent_v90.json',F/'update-plan-agent-v91-Codex-2026-12-21.md',
           E.parent/'v90-plan/change-dual-Codex.py',E.parent/'v90-plan/change-alias-Codex.py',E.parent/'v89-plan/record-list-Codex.py']
    tree=git('ls-tree','-r',PLAN,'--',*files).decode().splitlines()
    assert len(tree)==55
    assert git('hash-object','--',*[r.split('\t')[1]for r in tree]).decode().splitlines()==[r.split()[2]for r in tree]
    source=(F/'agent_v90.py').read_bytes()
    assert len(source)==899986 and sha256(source).hexdigest()==BASE
    T=runpy.run_path(str(E/'trials-Codex.py'))
    compact,amount,again,waive,actor=[T[k]for k in ('compact','amount','repeat','waiver','attribution')]
    slim=compact(source.decode())
    result=actor(waive(again(amount(slim,'bound'))))
    assert result==T['build']('sender91')==compact(waive(again(actor(amount(source.decode(),'bound')))))
    raw=result.encode()
    assert len(raw)==899929 and sha256(raw).hexdigest()==PIN
    assert undo(result)==slim and expand(slim).encode()==source
    assert len(expand(result).encode())==900236
    assert structure(expand(result))==structure(source.decode())
    compile(raw,'agent.py','exec')
    return raw
if __name__=='__main__':
    raw=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/n).exists()for n in ('agent_v91.py','agent_v91.json','dist/gate-v91.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v90.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    else:assert not sys.argv[1:]
    print(len(raw),PIN,flush=True)
