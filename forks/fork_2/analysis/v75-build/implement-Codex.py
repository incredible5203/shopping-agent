"""Generate and validate the approved change against the frozen v74 source."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,subprocess,json
E=Path(__file__).parent
M=E.parent/'v75-plan'
F=Path('forks/fork_2')
V=runpy.run_path(str(M/'verify-Codex.py'))
R=V['G']
PIN='e4ecf358e4eaa5e694a5e122602ff5bbb29f65395786af097a949600f47e5bd4'
PLAN='36c0ed298fc70c368bc7177142184705a33b7860'
def git(*args):return subprocess.check_output(['git','--no-optional-locks',*args])
def build():
    raw=R['build']('t').encode()
    assert len(raw)==899696<900000 and sha256(raw).hexdigest()==PIN
    lines=[(i,x,y)for i,(x,y)in enumerate(zip(R['base'].splitlines(),raw.decode().splitlines(),strict=True),1)if x!=y]
    assert len(lines)==1 and lines[0][0]==15908
    return raw
def validate(root):
    assert __debug__
    paths=git('ls-tree','-r',PLAN,'--',str(M),str(F/'agent_v74.py'),str(F/'agent_v74.json'),
        str(F/'update-plan-agent-v75-Codex-2026-12-20.md')).decode().splitlines()
    assert len(paths)==21
    assert git('hash-object','--',*[row.split('\t')[1] for row in paths]).decode().splitlines()==[row.split()[2]for row in paths]
    raw=build()
    assert raw==(root/'work/checked/arms/t.py').read_bytes()==(root/'work/arms/t.py').read_bytes()
    assert V['programs'](root/'work')==V['read'](M/'audit-Codex.json')['source']
    return raw
if __name__=='__main__':
    raw=validate(Path(sys.argv[1]))
    if '--apply'in sys.argv:
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==R['base'].encode()
        (F/'agent.py').write_bytes(raw)
    print(PIN,len(raw))
