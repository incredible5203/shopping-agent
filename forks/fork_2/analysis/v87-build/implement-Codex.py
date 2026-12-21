"""Reproduce the reviewed v87 source. Restrict changes by location and independent reversal."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import runpy,sys,json
if not __debug__ or not sys.flags.isolated:raise SystemExit('Use python3 -IB')
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
F=J.parent.parent
E=J.parent/'v87-plan'
PLAN='a2c9b3a95c6075b4665d0b8e5fcc4072ea026600'
BASE='2570d27ed7472c04b378af9b33890de5aed220e4fc69c3611d9698df78c5da65'
PIN='c0a0f8989db45b16b2c41e10cc4dc7a1fb60cabb9ba41bc1a2ba1bd4e442b927'
def git(*args):return check_output(['git',*map(str,args)])
def read(p):return json.loads(p.read_bytes())
def build():
    tree=git('ls-tree','-r',PLAN,'--',E,F/'agent_v86.py',F/'agent_v86.json',F/'update-plan-agent-v87-Codex-2026-12-21.md').decode().splitlines()
    assert len(tree)==82
    names=[line.split('\t')[1]for line in tree]
    assert git('hash-object','--',*names).decode().splitlines()==[line.split()[2]for line in tree]
    old=(F/'agent_v86.py').read_bytes()
    assert len(old)==899957 and sha256(old).hexdigest()==BASE
    T=runpy.run_path(str(E/'trials-Codex.py'))
    slim=T['share'](old.decode())
    raw=T['A']['patch'](T['R']['confirmed'](slim)).encode()
    assert raw==T['build']('verified').encode()
    assert len(raw)==899880 and sha256(raw).hexdigest()==PIN
    compile(raw,'agent.py','exec')
    # The source reconstruction uses the original lines and literal type syntax only.
    lines=raw.splitlines(True)
    assert lines.pop(266)==b'_Record=dict[str,Any]\n'
    assert b'self.delivery_turn,self.delivery_term' in lines.pop(8175)
    assert sum(line.count(b'_Record')for line in lines)==184
    restored=[line.replace(b'_Record',b'dict[str,Any]')for line in lines]
    original=old.splitlines(True)
    assert [i for i,(l,r)in enumerate(zip(restored,original,strict=True),1)if l!=r]==[7990,7991]
    assert b'resumed_at' in restored[7989]and b'resumed_at' in restored[7990]
    restored[7989:7991]=original[7989:7991]
    assert b''.join(restored)==old
    return raw
if __name__=='__main__':
    raw=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/n).exists()for n in ('agent_v87.py','agent_v87.json','dist/gate-v87.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v86.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    else:assert not sys.argv[1:]
    print(len(raw),PIN)
