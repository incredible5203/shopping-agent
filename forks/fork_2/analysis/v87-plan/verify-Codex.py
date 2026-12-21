"""Reproduce the v87 decision from the frozen source, retained counts and per-visit deltas."""
from pathlib import Path
from hashlib import sha256
from subprocess import run
from tempfile import TemporaryDirectory
import json,lzma,sys,runpy
if not __debug__ or not sys.flags.isolated:raise SystemExit('Use python3 -IB')
J=Path(__file__).parent
I=J.parent/'v86-build'
N=J.parent/'v86-plan'
F=J.parent.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
def invoke(name,*args):
    run([sys.executable,'-IB',str(J/(name+'-Codex.py')),*args],check=True)
def check():
    runpy.run_path(str(I/'verify-Codex.py'))['frozen']()
    legacy=read(J/'legacy-Codex.json')
    assert legacy['sha256']=='bf66285ff764bd5f63f3e9ab78ce2056d04bd53fb14fc64a4434022039605432'
    assert len(legacy['observations'])==54
    assert sum(not r['historical']and not r['exit']for r in legacy['observations'])==49
    source=T['build']('verified')
    assert source.count(T['assign'])==1
    unshared=source.replace(T['assign'],'').replace(T['alias'],T['old'])
    base=T['base']
    lines=unshared.splitlines(keepends=True)
    original=base.splitlines(keepends=True)
    assert len(lines)==len(original)+1 and 'self.delivery_turn,self.delivery_term' in lines[8175]
    del lines[8175]
    assert [i for i,(l,r) in enumerate(zip(lines,original,strict=True),1)if l!=r]==[7990,7991]
    lines[7989:7991]=original[7989:7991]
    assert ''.join(lines)==base
    assert T['A']['patch'](T['R']['confirmed'](base))==unshared
    expected=read(J/'cross-payment-Codex.json')['programs']
    second=read(J/'integrated-edits-Codex.json')
    assert set(expected)==set(second)=={'slim','pay','edit','together'}
    sources={a:T['meta'](T['build'](a))for a in expected}
    for a,h in expected.items():
        assert sources[a]['sha256']==h==second[a]['sha256']
        assert sources[a]['bytes']==second[a]['bytes']<900000
    assert sources['together']==dict(bytes=899822,room=177,sha256='ae0390a5f3c50438d3aa201cba7e3b38983a80cf0367f6b640de32c7c9f18429')
    with TemporaryDirectory()as q:
        hints=read(J/'annotations-Codex.json')
        assert set(hints)=={'slim','pay','edit','together','confirmed','verified'}
        final=runpy.run_path(str(J/'annotations-Codex.py'))['check'](Path(q),('verified',))
        assert all(m==final['verified']for m in hints.values())
    for test in ('score-edits','recheck-edits','orchard-cross','spelling','interruption','revised','revised-stores','selected'):
        invoke(test,'--archive')
    invoke('verify-payments',J,F/'agent_v86.py')
    r=read(J/'quantity-Codex.json')
    blob=(J/'quantity-Codex.json.xz').read_bytes()
    assert sha256(blob).hexdigest()==r['sha256']
    data=json.loads(lzma.decompress(blob))
    Q=runpy.run_path(str(J/'quantity-Codex.py'))
    data['rows']={k:data['rows'][k] for k in ('v86','broad','target')}
    assert r['cases']==len(Q['cases']())==46
    assert Q['summary'](data)==r['summary']
    assert r['sources']==data['sources']=={k:sha256(Q['source'](T['base'],k).encode()).hexdigest()for k in data['rows']}
    panels=read(J/'panels-Codex.json')
    assert panels==dict(read(N/'panels-Codex.json'),arm='together')
    assert len(panels['groups'])==51 and panels['paths']==27
    h=read(J/'retained-Codex.json')
    before=read(I/'validation-Codex.json')['historical']
    assert h['replay']==before['replay']and h['control']==before['trial']and h['trial']==sources['together']
    assert len(h['reconciled'])==13 and h['checked_locations']==h['moved']==470
    gates=read(J/'gates-Codex.json')
    assert gates==dict(read(N/'gates-Codex.json'),**sources['together'],team=[h['team'],'worst 0'])
    lines=(J/'team-Codex.txt').read_text().splitlines()
    assert lines[0]==h['team']and lines[1:]==(I/'team-Codex.txt').read_text().splitlines()[1:]
    b=read(J/'build-Codex.json')
    assert h['entries']==len(lines)-2==158 and b['compared']==h['compared']==140
    assert b['artifact_sha256']==sources['together']['sha256']and b['ok']and b['agent_main']
    assert b['source_bytes']==b['artifact_bytes']==899822 and b['size_ok']and b['similarity_ok']
    assert not any(b[k]for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
    revisions=read(J/'interruption-Codex.json')['arms']
    assert len(revisions['together']['losses'])==8 and revisions['current']['correct']==32
    for target in ('confirmed','verified'):
        r=revisions[target]
        assert r['correct']==44 and len(r['gains'])==12 and not(r['losses'] or r['new'] or r['more'])
    print('Verified local v87 trials and the frozen v86 baseline.')
if __name__=='__main__':check()
