"""Reconcile build identities, observed state, historical replays and physical contract results."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,sys,json,runpy,lzma
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,E,read,pin,git=[G[x]for x in ('F','E','read','PIN','git')]
prior=read(H.parent/'v92-build/validation-Codex.json')
trial=read(E/'checks-Codex.json')['guard93']
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def compare(q):
    assert (q/'check-plan.log').read_text().splitlines()[-1].startswith('Verified the v93 decision on frozen v92')
    assert (q/'store.log').read_text().splitlines()[-1]=='solved 23 of 23 scenarios'
    assert read(q/'sources-Codex.json')==read(E/'sources-Codex.json')
    assert (q/'waiver-state-Codex.json').read_bytes()==(H.parent/'v91-plan/waiver-state-Codex.json').read_bytes()
    assert runpy.run_path(str(E/'decision-Codex.py'))['broad'](q)==read(E/'observations-Codex.json')
    check=runpy.run_path(str(E/'checks-Codex.py'))
    assert check['inventory'](q,'guard93')==trial
    for name in ('survival','cross','coastal','retention'):
        root=q/'focus'/name
        assert (root/'arms/guard93.py').read_bytes()==(F/'agent.py').read_bytes()
        for f in E.glob(name+'-*.json*'):assert f.read_bytes()==(root/f.name).read_bytes(),f
    for name in ('next','shift','mix','paths','matrix'):
        root=q/'contracts'if name=='matrix'else q
        for f in E.glob(name+'-*.json*'):assert f.read_bytes()==(root/f.name).read_bytes(),f
    for f in ('filters-Codex.json','filters-Codex.json.xz','execution-Codex.json'):
        assert (H/f).read_bytes()==(q/f).read_bytes()
    clock=runpy.run_path(str(E/'timing-Codex.py'))
    for dest in (q,q/'clock'):
        f=dest/'timing-Codex.json.xz'
        assert read(f.with_suffix(''))==dict(archive=sha256(f.read_bytes()).hexdigest(),stats=clock['summarize'](json.loads(lzma.decompress(f.read_bytes()))))
    gc=runpy.run_path(str(E/'latency-Codex.py'))
    f=q/'latency-Codex.json.xz'
    assert read(f.with_suffix(''))==dict(archive=sha256(f.read_bytes()).hexdigest(),orders=gc['summary'](json.loads(lzma.decompress(f.read_bytes()))))
def record(h):
    with redirect_stdout(io.StringIO()):
        metrics=runpy.run_path(str(H/'filters-Codex.py'))['compare'](H.resolve())
    a,b=[metrics['groups'][n]['all']for n in ('base92','guard93')]
    assert a['n']==b['n']==3168 and b['gains']>0
    assert a['authorized']==b['authorized'] and a['correct']+b['gains']==b['correct']
    assert all(not b[k]for k in ('lost','new','adverse','extra','contacts_changed','local_changed'))
    assert len(read(H/'execution-Codex.json'))==48
    assert h['control']==prior['historical']['trial'] and h['trial']==trial['program']
    assert h['current']==trial['checked']==49 and h['replay']==trial['cases']
    assert h['historical']==prior['historical']['historical']and h['checked_locations']==h['moved']==470
    assert len(h['reconciled'])==13 and set(h['reconciled'])==set(prior['historical']['reconciled'])
    assert h['entries']==len((H/'team-Codex.txt').read_text().splitlines())-2 and h['worst']=='worst 0'
    assert (H/'team-Codex.txt').read_bytes()==(E/'team-Codex.txt').read_bytes()
    installed=read(H/'development-Codex.json')
    assert installed==dict(trial['build'],artifact=str(F/'dist/agent.py'))
    assert installed['ok']and installed['compared']==h['compared']==150
    assert installed['artifact_sha256']==pin and installed['source_bytes']==installed['artifact_bytes']==899735
    assert all(not installed[k]for k in ('security_faults','identity_findings','team_identity','explanatory_text'))
    stats={f.name:read(f)['groups']['guard93']['all']for f in sorted(E.glob('matrix-*-Codex.json'))}
    assert len(stats)==10 and all(not row['lost']and not row['new']for row in stats.values())
    return dict(plan=G['PLAN'],control=G['BASE'],source=trial['program'],historical=h,primary=prior['primary'],
        filters=metrics['archive'],contracts=stats,observations=digest(read(E/'observations-Codex.json')),
        traced=digest(read(H/'execution-Codex.json')),legacy=trial['observations'],release=False)
def installed():
    raw=G['build']()
    assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    return raw
def validate(q,ref):
    raw=installed()
    run=q/'retained-guard93'
    for s in ('','contracts','retained-guard93'):assert (q/s/'arms/guard93.py').read_bytes()==raw
    assert read(q/'development.json')==read(H/'development-Codex.json')
    compare(q)
    h=runpy.run_path(str(H/'history-Codex.py'))['compare'](ref,run)
    return record(h)
def archive():
    data=read(H/'validation-Codex.json')
    assert record(data['historical'])==data
def frozen():
    r=read(F/'agent_v93.json')
    raw=(F/'agent_v93.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==93 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v93.json')
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    archive()
    print('Verified frozen v93',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--installed']:installed();archive();print('Verified installed v93',pin)
    elif sys.argv[1:]==['--frozen']:frozen()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
