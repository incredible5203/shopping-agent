"""Reconcile both installed artifacts, historical behavior, selected controls and the independent shop."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,sys,json,runpy,lzma
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,E,git,read,pin=[G[x]for x in ('F','E','git','read','PIN')]
prior=read(H.parent/'v88-build/validation-Codex.json')['historical']
trial=read(E/'checks-Codex.json')['joint89']
M=H.parent/'v87-plan'
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def focus(q):
    for k in ('pairs','field','cross','closure','boundaries','overlap'):
        dest=q/'focused'/k
        assert (dest/'arms/joint89.py').read_bytes()==(q/'arms/joint89.py').read_bytes()
        for f in E.glob(f'{k}-Codex.json*'):assert f.read_bytes()==(dest/f.name).read_bytes(),f
    for f in E.glob('*-joint-Codex.json.xz'):
        assert f.read_bytes()==(q/'focused/boundaries'/f.name).read_bytes()
    for f in E.glob('retention-*.json'):
        assert f.read_bytes()==(q/'targeted'/f.name).read_bytes()
    observed=read(H/'observations-Codex.json')
    assert len(observed)==71
    for f,h in observed.items():assert sha256((q/f).read_bytes()).hexdigest()==h,f
    assert read(q/'ribbon-delta.json')==json.loads(lzma.decompress((H.parent/'v86-plan/cases-Codex.json.xz').read_bytes()))['ribbons']
    result=read(q/'panels-Codex.json')
    assert result==dict(read(M/'selected-Codex.json')['panels'],arm='joint89')
    assert digest(dict(result,arm='verified'))==trial['panels']
def field():
    m=runpy.run_path(str(H/'tidelog-Codex.py'))
    assert m['sha']((H/'tidelog-protocol-Codex.md').read_bytes())==m['PROTOCOL']
    with redirect_stdout(io.StringIO()):m['report'](H,True)
    result=read(H/'tidelog-Codex.json')
    assert result['cases']==2160 and result['executions']==12960 and len(result['gained'])==688
    assert result['archive_sha256']=='b947d41950ef5a0a0f2219c626a3d1a00024dd59365c93a5b7d750d311030ca2'
    return result['archive_sha256']
def inventory(r,h,team):
    assert h['trial']==trial['program']and h['control']==prior['trial']
    assert h['replay']==trial['cases']and h['current']==trial['checked']==49
    assert h['historical']==prior['historical']and h['checked_locations']==470 and h['moved']==374
    assert set(h['reconciled'])==set(prior['reconciled'])and len(h['reconciled'])==13
    lines=team.splitlines()
    extra='forks/fork_4/agent_v70.py 358 153 0 0'
    assert lines.count(extra)==1 and r['compared']==143
    assert [row for row in lines if row!=extra]==(H.parent/'v88-build/team-Codex.txt').read_text().replace(G['BASE'],pin).splitlines()
    assert h['entries']==len(lines)-2 and lines[0]==h['team']and h['worst']==lines[-1]=='worst 0'
    assert h['compared']==r['compared']and r['compared']>=trial['build']['compared']
    assert r['ok']and r['agent_main']and r['artifact_sha256']==pin and r['artifact']==str(F/'dist/agent.py')
    assert r['source_bytes']==r['artifact_bytes']==899692 and r['size_ok']and r['similarity_ok']
    assert not any(r[t]for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
def report(h):
    return dict(plan=G['PLAN'],control=G['BASE'],source=trial['program'],historical=h,
                primary=read(M/'selected-Codex.json')['panels']['primary'],matched_groups=51,paths=27,legacy=trial['observations'],
                coastal=field(),restored=True,release=False)
def validate(q,ref):
    raw=G['build']()
    run=q/'retained-joint89'
    for f in (F/'agent.py',F/'dist/agent.py',*[q/s/'arms/joint89.py'for s in ('','targeted','retained-joint89')]):
        assert f.read_bytes()==raw
    focus(q)
    h=runpy.run_path(str(H/'history-Codex.py'))['compare'](ref,run)
    legacy=runpy.run_path(str(M/'legacy-Codex.py'))
    legacy['T']['build']=runpy.run_path(str(H.parent/'v88-plan/trials-Codex.py'))['build']
    control=legacy['normalize'](ref/'gates-terms88/rev-checks.json','terms88')
    legacy['T']['build']=runpy.run_path(str(E/'trials-Codex.py'))['build']
    rows=legacy['normalize'](run/'gates-joint89/rev-checks.json','joint89')
    assert rows==control and digest(rows)==trial['observations']
    r=read(q/'development.json')
    assert r==dict(read(run/'build.json'),artifact=str(F/'dist/agent.py'))
    inventory(r,h,(run/'team.txt').read_text())
    return report(h)
def frozen():
    r=read(F/'agent_v89.json')
    raw=(F/'agent_v89.py').read_bytes()
    assert G['build']()==raw and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==89 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    data=read(H/'validation-Codex.json')
    gate=read(F/'dist/gate-v89.json')
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    inventory(gate,data['historical'],(H/'team-Codex.txt').read_text())
    assert report(data['historical'])==data
    print('Verified v89',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
