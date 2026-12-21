"""Reconcile the installed and isolated builds with the frozen source and observed customer actions."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,sys,json,runpy,lzma
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,E,read,pin=[G[x]for x in ('F','E','read','PIN')]
prior=read(H.parent/'v90-build/validation-Codex.json')['historical']
trial=read(E/'checks-Codex.json')['sender91']
M=H.parent/'v87-plan'
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def focus(q):
    for k in ('coastal','mix','survival','cross','types'):
        dest=q/'focused'/k
        assert (dest/'arms/sender91.py').read_bytes()==(q/'arms/sender91.py').read_bytes()
        for f in E.glob(f'{k}-Codex.json*'):assert f.read_bytes()==(dest/f.name).read_bytes(),f
    for f in E.glob('retention-*.json*'):
        assert f.read_bytes()==(q/'targeted'/f.name).read_bytes()
    assert (q/'plan-archive.log').read_text().splitlines()[-1]=='Verified the v91 decision against frozen v90.'
    assert (q/'waiver-state-Codex.json').read_bytes()==(E/'waiver-state-Codex.json').read_bytes()
    observed=read(H/'observations-Codex.json')
    old=read(H.parent/'v90-build/observations-Codex.json')
    assert len(observed)==len(old)==71
    changed=set()
    for f,h in observed.items():
        raw=(q/f).read_bytes()
        assert sha256(raw).hexdigest()==h,f
        previous=old[f.replace('sender91','wait90')]
        if h!=previous:
            label=f.split('-')[0]
            changed.add(label)
            if label in ('branch','combined'):
                original=json.loads(raw)
                restored={k.replace('sender91','wait90',1):v for k,v in original.items()}
                assert len(restored)==len(original)
                normalized=json.dumps(restored,sort_keys=True).encode()+b'\n'
                assert sha256(normalized).hexdigest()==previous,f
    assert changed=={'branch','combined','continuity'}
    assert read(q/'ribbon-delta.json')==json.loads(lzma.decompress((H.parent/'v86-plan/cases-Codex.json.xz').read_bytes()))['ribbons']
    result=read(q/'panels-Codex.json')
    assert result==dict(read(M/'selected-Codex.json')['panels'],arm='sender91')
    assert digest(dict(result,arm='verified'))==trial['panels']
    for name in ('contracts-Codex.json','paper-Codex.json','paper-Codex.json.xz'):
        assert (q/'contracts'/name).read_bytes()==(H/name).read_bytes()
    for name in ('studio','new','scope','field'):
        for arm,result in read(H/'contracts-Codex.json')[name].items():
            f=q/'contracts'/f'{name}-{arm}.json'
            assert sha256(f.read_bytes()).hexdigest()==result['digest']
def experiments():
    m=runpy.run_path(str(H/'paper-check-Codex.py'))
    c=runpy.run_path(str(H/'contracts-Codex.py'))
    with redirect_stdout(io.StringIO()):
        data=m['report'](H.resolve())
        report={name:c['check'](H.resolve(),name)for name in c['names']}
    assert report==read(H/'contracts-Codex.json')
    assert data['archive']=='b9ac0b4f2162a1eb1df2dc6cedabca56bd259d1f403503925475ac03fe361414'
    assert len(data['gains'])==2048 and len(data['internal'])==768
    for arm,correct,prohibited in [('base90',1632,2528),('sender91',3680,480)]:
        row=data['groups'][arm]['all']
        assert row['n']==4160 and row['authorized']==1280 and row['correct']==correct
        assert row['prohibited']==prohibited and row['forbidden']==160
    return dict(paper=data['archive'],contracts=digest(report))
def inventory(r,h,team):
    assert h['trial']==trial['program']and h['control']==prior['trial']
    assert h['replay']==trial['cases']and h['current']==trial['checked']==49
    assert h['historical']==prior['historical']and h['checked_locations']==470 and h['moved']==470
    assert set(h['reconciled'])==set(prior['reconciled'])and len(h['reconciled'])==13
    lines=team.splitlines()
    extra='forks/fork_4/agent_v74.py 358 153 0 0'
    assert lines.count(extra)==1 and r['compared']==149
    old=(H.parent/'v90-build/team-Codex.txt').read_text().replace(G['BASE'],pin)
    assert [row for row in lines if row!=extra]==old.splitlines()
    assert h['entries']==len(lines)-2 and lines[0]==h['team']and h['worst']==lines[-1]=='worst 0'
    assert h['compared']==r['compared']and r['compared']>=trial['build']['compared']
    assert r['ok']and r['agent_main']and r['artifact_sha256']==pin and r['artifact']==str(F/'dist/agent.py')
    assert r['source_bytes']==r['artifact_bytes']==899929 and r['size_ok']and r['similarity_ok']
    assert not any(r[t]for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
def report(h):
    return dict(plan=G['PLAN'],control=G['BASE'],source=trial['program'],historical=h,
                primary=read(M/'selected-Codex.json')['panels']['primary'],matched_groups=51,paths=27,legacy=trial['observations'],
                experiments=experiments(),restored=True,release=False)
def installed():
    raw=G['build']()
    for f in (F/'agent.py',F/'dist/agent.py'):assert f.read_bytes()==raw
    return raw
def validate(q,ref):
    raw=installed()
    run=q/'retained-sender91'
    for s in ('','contracts','targeted','retained-sender91'):assert (q/s/'arms/sender91.py').read_bytes()==raw
    focus(q)
    h=runpy.run_path(str(H/'history-Codex.py'))['compare'](ref,run)
    legacy=runpy.run_path(str(M/'legacy-Codex.py'))
    legacy['T']['build']=runpy.run_path(str(H.parent/'v90-plan/trials-Codex.py'))['build']
    control=legacy['normalize'](ref/'gates-wait90/rev-checks.json','wait90')
    legacy['T']['build']=runpy.run_path(str(E/'trials-Codex.py'))['build']
    rows=legacy['normalize'](run/'gates-sender91/rev-checks.json','sender91')
    assert rows==control and digest(rows)==trial['observations']
    r=read(q/'development.json')
    assert r==dict(read(run/'build.json'),artifact=str(F/'dist/agent.py'))
    inventory(r,h,(run/'team.txt').read_text())
    return report(h)
def archive():
    installed()
    h=read(H/'validation-Codex.json')
    inventory(read(H/'development-Codex.json'),h['historical'],(H/'team-Codex.txt').read_text())
    assert report(h['historical'])==h
    print('Verified installed v91',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--installed']:archive()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
