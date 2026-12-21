"""Reproduce the v88 decision and independently undo every change from the numbered control."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import runpy,sys,json
if not __debug__ or not sys.flags.isolated:raise SystemExit('Use python3 -IB')
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
F=J.parent.parent
E=J.parent/'v88-plan'
PLAN='d510aa3cd6ee14f0583bbb2414e454285e20612b'
BASE='c0a0f8989db45b16b2c41e10cc4dc7a1fb60cabb9ba41bc1a2ba1bd4e442b927'
PIN='1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6'
def git(*args):return check_output(['git',*map(str,args)])
def read(p):return json.loads(p.read_bytes())
def build():
    tree=git('ls-tree','-r',PLAN,'--',E,F/'agent_v87.py',F/'agent_v87.json',F/'update-plan-agent-v88-Codex-2026-12-21.md').decode().splitlines()
    assert len(tree)==81
    names=[line.split('\t')[1]for line in tree]
    assert git('hash-object','--',*names).decode().splitlines()==[line.split()[2]for line in tree]
    old=(F/'agent_v87.py').read_bytes()
    assert len(old)==899880 and sha256(old).hexdigest()==BASE
    T=runpy.run_path(str(E/'trials-Codex.py'))
    slim=T['share'](old.decode())
    assert len(slim.encode())==898932
    raw=T['S']['scoped'](slim).encode()
    assert raw==T['build']('terms88').encode()
    assert len(raw)==899075 and sha256(raw).hexdigest()==PIN
    compile(raw,'agent.py','exec')
    lines=raw.splitlines(True)
    assert lines.pop(2945).strip()==b"if priced and getattr(self,'price_hold',0)and s.startswith('do not pay if '):s=s.replace('pay','check out',1)"
    assert lines.pop(267)==b'_Strs=list[str]\n'
    assert sum(line.count(b'_Strs')for line in lines)==241
    restored=[line.replace(b'_Strs',b'list[str]')for line in lines]
    original=old.splitlines(True)
    assert [i for i,(l,r)in enumerate(zip(restored,original,strict=True),1)if l!=r]==[2940,7991,8177]
    restored[2939]=restored[2939].replace(b'(self,priced=False)',b'(self)')
    for n in (7990,8176):restored[n]=restored[n].replace(b'self.request_scope(True)',b'self.request_scope()')
    assert b''.join(restored)==old
    return raw
if __name__=='__main__':
    raw=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/n).exists()for n in ('agent_v88.py','agent_v88.json','dist/gate-v88.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v87.py').read_bytes()
        (F/'agent.py').write_bytes(raw)
    else:assert not sys.argv[1:]
    print(len(raw),PIN)
