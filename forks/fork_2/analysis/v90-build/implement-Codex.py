"""Build the approved v90 source from frozen v89 and invert it independently."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import sys,json,runpy,ast
if not __debug__ or not sys.flags.isolated:raise SystemExit('Use python3 -IB')
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
F=J.parent.parent
E=J.parent/'v90-plan'
PLAN='aa11a73a31262da8c7e3659ac6a7a85bfd48e665'
BASE='a212ec31f7c8f8ef7a78204d3ab370bc1ed945d71a22e8cb5e73103e3004502e'
PIN='84061cf2646bffbd1e3794ffc69301a354b45fd569bd42a02dcd6bac188f1315'
def git(*args):return check_output(['git',*map(str,args)])
def read(p):return json.loads(p.read_bytes())
def remove_branches(s):
    lines=s.splitlines(True)
    for n,start in ((8192,'if adj and not self.reply_failed and known and topic'),(8185,'if turn==1 and direct and topic and not(limit or active')):
        line=lines.pop(n-1)
        assert line.lstrip().startswith(start)and line.endswith(':self.delivery_turn,self.delivery_term=turn,None\n')
    return ''.join(lines)
def expand(s):
    line='_RR=list[_Record]\n'
    assert s.count(line)==1 and s.count('_RR')==41 and s.splitlines(True)[268]==line
    return s.replace(line,'').replace('_RR','list[_Record]')
def structure(s):
    tree=ast.parse(s)
    fn,=[f for f in ast.walk(tree)if isinstance(f,ast.FunctionDef)and f.name=='note_reply']
    assert fn.lineno==7895
    fn.body=[]
    return ast.dump(tree)
def build():
    files=[E,F/'agent_v89.py',F/'agent_v89.json',F/'update-plan-agent-v90-Codex-2026-12-21.md',
           E.parent/'v89-plan/record-list-Codex.py',E.parent/'v89-plan/revision-trial-Codex.py']
    tree=git('ls-tree','-r',PLAN,'--',*files).decode().splitlines()
    assert len(tree)==101
    assert git('hash-object','--',*[r.split('\t')[1]for r in tree]).decode().splitlines()==[r.split()[2]for r in tree]
    source=(F/'agent_v89.py').read_bytes()
    assert len(source)==899692 and sha256(source).hexdigest()==BASE
    T=runpy.run_path(str(E/'trials-Codex.py'))
    slim,scope,waiver=T['V']['slim'],T['S']['narrow'],T['C']['patch']
    result=waiver(scope(slim(source.decode())))
    assert result==T['build']('wait90')==scope(waiver(slim(source.decode())))
    raw=result.encode()
    assert len(raw)==899986 and sha256(raw).hexdigest()==PIN
    assert expand(remove_branches(result)).encode()==source
    assert expand(result)==waiver(scope(source.decode()))
    assert structure(expand(result))==structure(source.decode())
    compile(raw,'agent.py','exec')
    return raw
if __name__=='__main__':
    raw=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/n).exists()for n in ('agent_v90.py','agent_v90.json','dist/gate-v90.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v89.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    else:assert not sys.argv[1:]
    print(len(raw),PIN,flush=True)
