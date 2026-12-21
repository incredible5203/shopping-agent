"""Reconcile build identities, observed state, historical replays and physical contract results."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,sys,json,runpy,lzma
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,E,read,pin,git=[G[x]for x in ('F','E','read','PIN','git')]
prior=read(H.parent/'v93-build/validation-Codex.json')
trial=read(E/'checks-Codex.json')['linked94']
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def compare(q):
    assert 'solved 23 of 23 scenarios'in (q/'store.log').read_text()and 'FAILED ('not in (q/'store.log').read_text()
    assert read(q/'sources-Codex.json')==read(E/'sources-Codex.json')
    assert (q/'waiver-state-Codex.json').read_bytes()==(H.parent/'v91-plan/waiver-state-Codex.json').read_bytes()
    assert runpy.run_path(str(E/'decision-Codex.py'))['broad'](q)==read(E/'observations-Codex.json')
    assert runpy.run_path(str(E/'checks-Codex.py'))['inventory'](q,'linked94')==trial
    for name in ('survival','cross','coastal','retention'):
        root=q/'focus'/name
        assert (root/'arms/linked94.py').read_bytes()==(F/'agent.py').read_bytes()
        origin=H.parent/'v94-plan'if name=='retention'else E
        for f in origin.glob(name+'-*.json*'):assert f.read_bytes()==(root/f.name).read_bytes(),f
    for name in ('orders','between','read','conditions','shift','mix','components','locals'):
        for f in E.glob(name+'-Codex.json*'):assert f.read_bytes()==(q/f.name).read_bytes(),f
    with redirect_stdout(io.StringIO()):
        runpy.run_path(str(H/'ordering-Codex.py'))['compare'](q)
    for name in ('nursery','scheduled','execution','edges'):
        for f in H.glob(name+'-Codex.json*'):assert f.read_bytes()==(q/f.name).read_bytes()
    clock=runpy.run_path(str(E/'timing-Codex.py'))
    for dest in (q,q/'repeat'):
        f=dest/'timing-Codex.json.xz'
        assert read(f.with_suffix(''))==dict(archive=sha256(f.read_bytes()).hexdigest(),stats=clock['summarize'](json.loads(lzma.decompress(f.read_bytes()))))
def record(h):
    with redirect_stdout(io.StringIO()):
        metrics=runpy.run_path(str(H/'nursery-Codex.py'))['compare'](H.resolve())
        runpy.run_path(str(H/'ordering-Codex.py'))['compare'](H)
        scheduled=runpy.run_path(str(H/'scheduled-Codex.py'))['compare'](H.resolve())
    assert scheduled['results']['linked94']['all']==scheduled['results']['base93']['all']
    assert scheduled['results']['linked94']['all']['charges']==64
    lookups=[read(H/('lookup-'+str(n)+'.json'))for n in (1,2)]
    diffs={k for k in set(lookups[0])|set(lookups[1])if lookups[0].get(k)!=lookups[1].get(k)}
    assert diffs and all(k.startswith('True Interview.adopt_labels.<locals>.<genexpr>@7696 ')for k in diffs)
    a,b,c=[metrics['results'][n]['all']for n in ('base93','scope94','linked94')]
    assert a['n']==b['n']==c['n']==1824
    assert (a['correct'],b['correct'],c['correct'])==(848,1280,1600)
    assert a['valid']==b['valid']==c['valid']==560 and c['charges']==192
    assert all(not row[k]for row in (b,c)for k in ('lost','new','extra','contacts','local','sent','harmful','unconfirmed','wrong_before','stale'))
    assert len(read(H/'execution-Codex.json'))==114
    assert len(read(H/'edges-Codex.json'))==15
    assert h['control']==prior['historical']['trial'] and h['trial']==trial['program']
    assert h['current']==trial['checked']==49 and h['replay']==trial['cases']
    assert h['historical']==prior['historical']['historical']and h['checked_locations']==h['moved']==470
    assert len(h['reconciled'])==13 and set(h['reconciled'])==set(prior['historical']['reconciled'])
    assert h['entries']==len((H/'team-Codex.txt').read_text().splitlines())-2 and h['worst']=='worst 0'
    assert (H/'team-Codex.txt').read_bytes()==(E/'team-Codex.txt').read_bytes()
    installed=read(H/'development-Codex.json')
    assert installed==dict(trial['build'],artifact=str(F/'dist/agent.py'))
    assert installed['ok']and installed['compared']==h['compared']==151
    assert installed['artifact_sha256']==pin and installed['source_bytes']==installed['artifact_bytes']==899872
    assert all(not installed[k]for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
    from statistics import median
    clock=runpy.run_path(str(E/'timing-Codex.py'))
    for i,info in read(H/'timing-Codex.json').items():
        f=H/('timing-'+i+'-Codex.json.xz')
        data=json.loads(lzma.decompress(f.read_bytes()))
        assert info['archive']==sha256(f.read_bytes()).hexdigest()and info['stats']==clock['summarize'](data)
        for arm in ('base93','scope94'):
            for tag in ('all','between','outside'):
                delta=[b[4]-a[4]for a,b in zip(data[arm],data['linked94'],strict=True)if tag=='all'or (tag=='between')==(a[1]=='between')]
                assert info['cpu_delta_vs_'+arm+'_'+tag]==round(median(delta)/1e6,4)
    stats={k:p['arms']['linked94']['all']for k,p in read(E/'orders-Codex.json')['panels'].items()}
    assert len(stats)==13 and all(not row['lost']and not row['new']for row in stats.values())
    return dict(plan=G['PLAN'],control=G['BASE'],source=trial['program'],historical=h,primary=prior['primary'],
        nursery=metrics['archive'],scheduled=scheduled['archive'],contracts=stats,observations=digest(read(E/'observations-Codex.json')),
        between=read(E/'between-Codex.json')['results']['linked94']['all'],
        edges=digest(read(H/'edges-Codex.json')),timing=read(H/'timing-Codex.json'),
        traced=digest(read(H/'execution-Codex.json')),legacy=trial['observations'],release=False)
def installed():
    raw=G['build']()
    assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    return raw
def validate(q,ref):
    raw=installed()
    run=q/'retained-linked94'
    for s in ('','retained-linked94'):assert (q/s/'arms/linked94.py').read_bytes()==raw
    assert read(q/'development.json')==read(H/'development-Codex.json')
    compare(q)
    h=runpy.run_path(str(H/'history-Codex.py'))['compare'](ref,run)
    return record(h)
def archive():
    data=read(H/'validation-Codex.json')
    assert record(data['historical'])==data
def frozen():
    r=read(F/'agent_v94.json')
    raw=(F/'agent_v94.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==94 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v94.json')
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    archive()
    print('Verified frozen v94',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--installed']:installed();archive();print('Verified installed v94',pin)
    elif sys.argv[1:]==['--frozen']:frozen()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
