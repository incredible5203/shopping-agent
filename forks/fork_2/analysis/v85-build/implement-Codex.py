"""Rebuild the approved source from frozen v84 and bound every changed span."""
from pathlib import Path
from hashlib import sha256
from difflib import SequenceMatcher
from subprocess import check_output
import json,runpy,sys
if not __debug__:raise SystemExit('Require assertions')
E=Path(__file__).parent
F=E.parent.parent
D=E.parent/'v85-reassessment'
P=E.parent/'v85-plan'
PLAN='4ba9b8f1d69eceb8b83cd8441e6b4e1ab66500b2'
PIN='791c118eca6feebb2977deaef583671e855e58bb3997fae7375027530c4ea9df'
read=lambda p:json.loads(p.read_bytes())
def git(*args):return check_output(['git',*map(str,args)])
def inputs():
    files=git('ls-tree','-r',PLAN,'--',D,P,F/'agent_v84.py',F/'agent_v84.json',F/'update-plan-agent-v85-Codex-2026-12-21.md').decode().splitlines()
    assert len(files)==56
    for row in files:
        desc,name=row.split('\t')
        assert git('hash-object','--',name).decode().strip()==desc.split()[-1],name
def build():
    inputs()
    G=runpy.run_path(str(D/'trials-Codex.py'))
    T=G['T']
    old=(F/'agent_v84.py').read_bytes()
    assert old==T['base'].encode() and T['proof']('reuse')==454 and G['proof'](T['base'])==192
    raw=G['build']('pricedrop').encode()
    assert sha256(raw).hexdigest()==PIN and len(raw)==899230
    assert raw.decode().encode()==raw
    compile(raw,'agent.py','exec')
    left,right=old.splitlines(True),raw.splitlines(True)
    edits=[(a,b,c,d)for tag,a,b,c,d in SequenceMatcher(None,left,right,autojunk=False).get_opcodes()if tag!='equal']
    assert [a+1 for a,*_ in edits]==[1009,2280,2935,2950,4098,4105,4106,4118,4122,5333,6948,7040,7947,7949,7969,7973,7988,7994,8069,8078,8084,8088,8132,8135,8156,8165,8168,10848,14063,14067]
    for a,b,c,d in reversed(edits):
        assert (b-a,d-c)=={1008:(0,2),4097:(1,0),4104:(0,1),4121:(1,0),10847:(6,1)}.get(a,(1,1))
        right[c:d]=left[a:b]
    assert b''.join(right)==old
    return raw
if __name__=='__main__':
    raw=build()
    if sys.argv[1:] == ['--install']:
        assert not any((F/n).exists()for n in ('agent_v85.py','agent_v85.json','dist/gate-v85.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v84.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    else:assert not sys.argv[1:]
    print(len(raw),PIN)
