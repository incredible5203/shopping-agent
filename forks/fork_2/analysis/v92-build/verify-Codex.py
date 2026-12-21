"""Reconcile the installed and isolated builds with the frozen source and observed customer actions."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,sys,json,runpy,lzma
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,E,read,pin=[G[x]for x in ('F','E','read','PIN')]
prior=read(H.parent/'v91-build/validation-Codex.json')['historical']
trial=read(E/'checks-Codex.json')['terms92']
git=G['git']
M=H.parent/'v87-plan'
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def focus(q):
    for k in ('coastal','mix','survival','cross','types'):
        dest=q/'focused'/k
        assert (dest/'arms/terms92.py').read_bytes()==(q/'arms/terms92.py').read_bytes()
        for f in E.glob(f'{k}-Codex.json*'):assert f.read_bytes()==(dest/f.name).read_bytes(),f
    for f in E.glob('retention-*.json*'):
        assert f.read_bytes()==(q/'targeted'/f.name).read_bytes()
    assert (q/'verified-decision.log').read_text().splitlines()[-1]=='Verified the v92 decision against implemented v91 and frozen v90.'
    assert (q/'waiver-state-Codex.json').read_bytes()==(E.parent/'v91-plan/waiver-state-Codex.json').read_bytes()
    observed=read(H/'observations-Codex.json')
    old=read(H.parent/'v91-build/observations-Codex.json')
    assert len(observed)==len(old)==71
    changed=set()
    for f,h in observed.items():
        raw=(q/f).read_bytes()
        assert sha256(raw).hexdigest()==h,f
        previous=old[f.replace('terms92','sender91')]
        if h!=previous:
            label=f.split('-')[0]
            changed.add(label)
            if label in ('branch','combined'):
                original=json.loads(raw)
                restored={k.replace('terms92','sender91',1):v for k,v in original.items()}
                assert len(restored)==len(original)
                normalized=json.dumps(restored,sort_keys=True).encode()+b'\n'
                assert sha256(normalized).hexdigest()==previous,f
    assert changed=={'branch','combined'}
    assert read(q/'ribbon-delta.json')==json.loads(lzma.decompress((H.parent/'v86-plan/cases-Codex.json.xz').read_bytes()))['ribbons']
    result=read(q/'panels-Codex.json')
    assert result==dict(read(M/'selected-Codex.json')['panels'],arm='terms92')
    assert digest(dict(result,arm='verified'))==trial['panels']
    for name in ('contracts-Codex.json','lamps-Codex.json','lamps-Codex.json.xz','timing-Codex.json','timing-Codex.json.xz'):
        assert (q/'contracts'/name).read_bytes()==(H/name).read_bytes()
    for name in ('studio','new','scope','field','paper','currency','wording'):
        for arm,result in read(H/'contracts-Codex.json')[name].items():
            f=q/'contracts'/f'{name}-{arm}.json'
            assert sha256(f.read_bytes()).hexdigest()==result['digest']
def experiments():
    m=runpy.run_path(str(H/'lamps-Codex.py'))
    c=runpy.run_path(str(H/'contracts-Codex.py'))
    clock=runpy.run_path(str(H/'timing-Codex.py'))
    with redirect_stdout(io.StringIO()):
        data=m['compare'](H.resolve())
        report={name:c['check'](H.resolve(),name)for name in c['names']}
    assert report==read(H/'contracts-Codex.json')
    metrics=read(H/'timing-Codex.json')
    f=H/'timing-Codex.json.xz'
    assert metrics['archive']==sha256(f.read_bytes()).hexdigest()
    assert clock['summarize'](json.loads(lzma.decompress(f.read_bytes())))==metrics['stats']
    before,after=[data['groups'][n]['all']for n in ('base91','terms92')]
    assert before['n']==after['n']==2400 and not after['lost']and after['gains']>0
    assert before['authorized']==after['authorized']and before['prohibited']-after['prohibited']==after['gains']
    return dict(lamps=data['archive'],contracts=digest(report),timing=metrics['archive'])
def inventory(r,h,team):
    assert h['trial']==trial['program']and h['control']==prior['trial']
    assert h['replay']==trial['cases']and h['current']==trial['checked']==49
    assert h['historical']==prior['historical']and h['checked_locations']==470 and h['moved']==470
    assert set(h['reconciled'])==set(prior['reconciled'])and len(h['reconciled'])==13
    lines=team.splitlines()
    old=read(E/'checks-Codex.json')['terms92']
    assert digest(team)==old['team']
    assert r['compared']==149
    assert h['entries']==len(lines)-2 and lines[0]==h['team']and h['worst']==lines[-1]=='worst 0'
    assert h['compared']==r['compared']and r['compared']>=trial['build']['compared']
    assert r['ok']and r['agent_main']and r['artifact_sha256']==pin and r['artifact']==str(F/'dist/agent.py')
    assert r['source_bytes']==r['artifact_bytes']==899911 and r['size_ok']and r['similarity_ok']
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
    run=q/'retained-terms92'
    for s in ('','contracts','targeted','retained-terms92'):assert (q/s/'arms/terms92.py').read_bytes()==raw
    focus(q)
    h=runpy.run_path(str(H/'history-Codex.py'))['compare'](ref,run)
    legacy=runpy.run_path(str(M/'legacy-Codex.py'))
    legacy['T']['build']=runpy.run_path(str(H.parent/'v91-plan/trials-Codex.py'))['build']
    control=legacy['normalize'](ref/'gates-sender91/rev-checks.json','sender91')
    legacy['T']['build']=runpy.run_path(str(E/'trials-Codex.py'))['build']
    rows=legacy['normalize'](run/'gates-terms92/rev-checks.json','terms92')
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
    print('Verified installed v92',pin)
def frozen():
    r=read(F/'agent_v92.json')
    raw=(F/'agent_v92.py').read_bytes()
    assert G['build']()==raw and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==92 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    data=read(H/'validation-Codex.json')
    gate=read(F/'dist/gate-v92.json')
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    inventory(gate,data['historical'],(H/'team-Codex.txt').read_text())
    assert report(data['historical'])==data
    print('Verified frozen v92',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--installed']:archive()
    elif sys.argv[1:]==['--frozen']:frozen()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
