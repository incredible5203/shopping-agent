"""Generate the three reviewed edits from v85. Check the inverse without the generator."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import runpy,sys,json
if not __debug__:raise SystemExit('Require assertions')
E=Path(__file__).resolve().relative_to(Path.cwd()).parent
F=E.parent.parent
N=E.parent/'v86-plan'
PLAN='b3acd9f1fd10a695daa8fe89be27a59fcbf71180'
BASE='791c118eca6feebb2977deaef583671e855e58bb3997fae7375027530c4ea9df'
PIN='2570d27ed7472c04b378af9b33890de5aed220e4fc69c3611d9698df78c5da65'
def git(*args):return check_output(['git',*map(str,args)])
def read(p):return json.loads(p.read_bytes())
def build():
    tree=git('ls-tree','-r',PLAN,'--',N,F/'agent_v85.py',F/'agent_v85.json',F/'update-plan-agent-v86-Codex-2026-12-21.md').decode().splitlines()
    assert len(tree)==45
    files=[line.split('\t')[1]for line in tree]
    assert git('hash-object','--',*files).decode().splitlines()==[line.split()[2]for line in tree]
    old=(F/'agent_v85.py').read_bytes()
    assert len(old)==899230 and sha256(old).hexdigest()==BASE
    raw=runpy.run_path(str(N/'stop-Codex.py'))['attributed'](old.decode()).encode()
    assert len(raw)==899957 and sha256(raw).hexdigest()==PIN
    compile(raw,'agent.py','exec')
    lines=raw.splitlines(True)
    for lineno,expr in ((2093,b"getattr(self,'cart_pause',False)or "),(7903,b"getattr(self,'cart_pause',0)or ")):
        assert lines[lineno-1].count(expr)==1
        lines[lineno-1]=lines[lineno-1].replace(expr,b'')
    assert lines[7989].endswith(b'self.cart_pause=True\n') and lines[7990].endswith(b'self.cart_pause=False\n')
    del lines[7989:7991]
    assert b''.join(lines)==old
    return raw
if __name__=='__main__':
    raw=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/n).exists()for n in ('agent_v86.py','agent_v86.json','dist/gate-v86.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v85.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    else:assert not sys.argv[1:]
    print(len(raw),PIN)
