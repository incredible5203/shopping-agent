"""Reconstruct the committed approval design and independently isolate the executable edits."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import ast,json,runpy,sys
if not __debug__ or not sys.flags.isolated:raise SystemExit('Use python3 -IB')
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
F=J.parent.parent
E=J.parent/'v92-plan'
PLAN='1b96b79aa46120c79b42855ce605328226906935'
BASE='3f8958a46ab542cb4254724173b6ad09f640ae68ae055aeea1b8ee6bce643944'
PIN='70071c96a756b067338fc9e318a4d62bc0edf5850b05f415f0e3b5b5fd528514'
def git(*args):return check_output(['git',*map(str,args)])
def read(p):return json.loads(p.read_bytes())
def structure(s):
    tree=ast.parse(s)
    fn,=[f for f in ast.walk(tree)if isinstance(f,ast.FunctionDef)and f.name=='note_reply']
    assert fn.lineno==7898
    fn.body=[]
    return ast.dump(tree)
def undo(t,control):
    lines=t.splitlines(True)
    orig=control.splitlines(True)
    aliases=['_Qty=dict[str,int]','_IL=list[int]','_Pair=tuple[str,str]','_Text=tuple[str,...]','_Rows=list[tuple[int,str,str]]']
    assert lines[268:273]==[a+'\n'for a in aliases]
    assert 'eta_reply='in lines[7904] and 'buyer=(direct or turn==1' in lines[8189]
    assert 'self.convert_money' in lines[8193] and 'self.delivery_term is False' in lines[8201]
    for i,j,a,b in [(8201,8206,8194,8195),(8193,8194,8186,8187),(8189,8191,8183,8184),(7904,7905,7899,7899),(268,273,268,268)]:
        lines[i:j]=orig[a:b]
    for decl in aliases:
        key,value=decl.split('=')
        lines=[s.replace(key,value)for s in lines]
    assert lines==orig
def build():
    files=[E,F/'update-plan-agent-v92-Codex-2026-12-21.md',F/'agent.py',F/'dist/agent.py',
           E.parent/'v91-plan/trials-Codex.py',E.parent/'v90-plan/change-dual-Codex.py']
    tree=git('ls-tree','-r',PLAN,'--',*files).decode().splitlines()
    assert len(tree)==78,len(tree)
    static=[r for r in tree if r.split('\t')[1]not in map(str,files[2:4])]
    assert git('hash-object','--',*[r.split('\t')[1]for r in static]).decode().splitlines()==[r.split()[2]for r in static]
    baseline=(F/'agent_v91.py').read_bytes()
    assert git('show',PLAN+':'+str(F/'agent.py'))==baseline==git('show',PLAN+':'+str(F/'dist/agent.py'))
    assert len(baseline)==899929 and sha256(baseline).hexdigest()==BASE
    T=runpy.run_path(str(E/'trials-Codex.py'))
    compact,unit,actor=[T[k]for k in ('slim','unit','nested')]
    old=baseline.decode()
    code=actor(unit(compact(old),'unit'))
    assert code==T['build']('terms92')==compact(unit(actor(old),'terms92'))
    raw=code.encode()
    assert len(raw)==899911 and sha256(raw).hexdigest()==PIN
    undo(code,old)
    assert structure(T['D']['restore'](code,T['table']))==structure(old)
    compile(raw,'agent.py','exec')
    return raw
if __name__=='__main__':
    raw=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/n).exists()for n in ('agent_v92.py','agent_v92.json','dist/gate-v92.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v91.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    else:assert not sys.argv[1:]
    print(len(raw),PIN,flush=True)
