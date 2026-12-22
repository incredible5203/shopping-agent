"""Rebuild the approved joint trial from immutable v121, with separate names for historical scorer inputs."""
from pathlib import Path
import tempfile,sys,json,runpy,zipfile
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
P=A/'v122-plan'
F=A.parent
I=runpy.run_path(str(A/'v121-build/implement-Codex.py'))
read,git,sha,BASE=[I[k]for k in ('read','git','sha','PIN')]
PLAN='53bd9f1acebcf7e14265a29e1529ab087b2d8886'
ORIGINAL='26f6990315c1551e40eea21318cd9c6626b5d811db8e6956074b8ed0d8b33ef3'
PIN='0db5081d4582d288d7199536aac25480148f7f64f59baf16e2337360092ad4a2'
META=dict(sha256=PIN,bytes=899890,room=109)
def amend(data):
    s=data.decode()
    _,n,original,call,method=runpy.run_path(str(P/'trials-Codex.py'))['rules'][1]
    direct='self.items[0].active()'
    assert s.count(call)==n==4 and s.count(direct)==s.count(method)==1
    s=s.replace(method+'\n','').replace(call,original).replace(direct,original.replace('item.','self.items[0].'))
    assert '.active('not in s
    lines=s.splitlines(True)
    back=lines.copy()
    old='self.delivery_turn,self.delivery_term=tn,'
    assert s.count(old)==10 and s.count('def hold_payment(turn,term):self.delivery_turn,self.delivery_term=turn,term')==1
    for i,ln in enumerate(lines):
        if old in ln:
            assert s.index('    def note_reply(')<=s.index(ln)<s.index('    def take_heard(')
            a,b=ln.rstrip('\n').split(old)
            lines[i]=a+'hold_payment(tn,'+b+')\n'
            back[i]=a+old+lines[i][len(a+'hold_payment(tn,'):-2]+'\n'
    assert ''.join(back)==s
    return ''.join(lines).encode()

def build(q=None):
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    source=F/'agent_v121.py'
    for f in (source,P/'decision-Codex.json',F/'update-plan-agent-v122-Codex-2026-12-22.md'):
        assert f.read_bytes()==git('show',PLAN+':'+str(f))
    d=read(P/'decision-Codex.json')
    assert d['control']==I['META']and d['proposal']['sha256']==ORIGINAL and d['program']=='combined'
    for name,h in d['files'].items():assert sha((P/name).read_bytes())==h
    assert sha((P/'observations-Codex.zip').read_bytes())==d['archive']
    if q is None:
        with tempfile.TemporaryDirectory()as root:return build(Path(root))
    runpy.run_path(str(P/'trials-Codex.py'))['build'](source,q)
    for name in ('bounded','authority'):runpy.run_path(str(P/(name+'-Codex.py')))['build'](q)
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:assert read(q/'meta.json')==json.loads(z.read('programs.json'))
    data=(q/'arms/combined.py').read_bytes()
    assert len(data)==899974 and sha(data)==ORIGINAL
    data=amend(data)
    assert len(data)==899890<900000 and sha(data)==PIN
    (q/'arms/combined.py').write_bytes(data)
    programs=read(q/'meta.json')
    programs['combined']=META
    (q/'meta.json').write_text(json.dumps(programs,indent=1,sort_keys=True)+'\n')
    compile(data,'agent.py','exec')
    return data
def history(q):
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for arm,path,m in [('base',F/'agent_v121.py',I['META']),('selected',F/'agent.py',META),
        ('base110',F/'agent_v110.py',read(A/'v121-build/history-Codex.json')['programs']['base110'])]:
        b=path.read_bytes()
        assert sha(b)==m['sha256']
        (q/'arms'/(arm+'.py')).write_bytes(b)
        records[arm]=m
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':
    data=build(Path(sys.argv[1]))
    if '--install'in sys.argv:
        assert not(F/'agent_v122.py').exists()
        assert all(sha((F/p).read_bytes())in(BASE,ORIGINAL)for p in ('agent.py','dist/agent.py'))
        (F/'agent.py').write_bytes(data)
        history(Path(sys.argv[2]))
