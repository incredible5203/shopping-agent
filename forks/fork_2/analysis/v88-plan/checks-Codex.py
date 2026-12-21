"""Reconcile local build, recorded prompts, older observations and the complete outcome suite."""
from pathlib import Path
from hashlib import sha256
import sys,runpy,json
J=Path(__file__).parent
H=J.parent/'v87-build'
E=J.parent/'v87-plan'
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
digest=lambda x:sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()
prior=read(E/'selected-Codex.json')
arms={'terms88':'scoped','paired88':'','final88':'joint'}
def inventory(q,arm):
    path=q/arms[arm]
    r=path/('retained-'+arm)
    b=read(r/'build.json')
    gates=read(r/'gates.json')
    team=(r/'team.txt').read_text()
    raw=T['build'](arm)
    s=T['meta'](raw)
    assert (r/f'arms/{arm}.py').read_text()==raw
    assert b['artifact_sha256']==s['sha256']and b['artifact_bytes']==b['source_bytes']==s['bytes']
    assert b['artifact']=='scratch/'+arm+'.py'and b['compared']==prior['compared']
    assert all(b[k]for k in ('ok','agent_main','size_ok','similarity_ok'))
    assert not any(b[k]for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
    assert team==(H/'team-Codex.txt').read_text().replace(T['pin'],s['sha256'])
    lines=team.splitlines()
    assert gates==dict(read(E/'selected-gates-Codex.json'),**s,team=[lines[0],lines[-1]])
    assert read(path/'panels-Codex.json')==dict(prior['panels'],arm=arm)
    legacy=runpy.run_path(str(E/'legacy-Codex.py'))
    legacy['T']['build']=T['build']
    rows=legacy['normalize'](r/f'gates-{arm}/rev-checks.json',arm)
    assert digest(rows)==read(E/'legacy-Codex.json')['sha256']
    replay=read(r/'recorded.json')
    assert replay['sha256']==s['sha256']and replay['totals']==prior['cases']
    replay['sha256']=read(J.parent/'v86-build/validation-Codex.json')['historical']['control']['sha256']
    assert digest(replay)==prior['recorded']
    return dict(program=s,build=b,team=digest(team),checked=gates['current_passed'],observations=digest(rows),
        panels=digest(prior['panels']),recorded=digest(replay),cases=replay['totals'])
def verify(data):
    for name in arms:
        entry=data[name]
        ref=T['meta'](T['build'](name))
        assert ref==entry['program']and ref['sha256']==entry['build']['artifact_sha256']
        assert entry['checked']==49 and entry['observations']==read(E/'legacy-Codex.json')['sha256']
        assert entry['panels']==digest(prior['panels'])and entry['recorded']==prior['recorded']and entry['cases']==prior['cases']
        assert entry['team']==digest((H/'team-Codex.txt').read_text().replace(T['pin'],ref['sha256']))
        assert entry['build']['ok']and entry['build']['compared']==140
    assert data['terms88']['program']==dict(bytes=899075,room=924,sha256='1443da623a112edfb8c342253d38aad06a7c91745ed55dc78b8255901fc343e6')
if __name__=='__main__':
    if sys.argv[1:] == ['--archive']:verify(read(J/'checks-Codex.json'))
    else:
        q=Path(sys.argv[1])
        data={arm:inventory(q,arm)for arm in arms}
        verify(data)
        (q/'checks-Codex.json').write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
