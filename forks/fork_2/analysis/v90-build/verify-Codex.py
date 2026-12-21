"""Reconcile both installed artifacts, historical behavior, selected controls and the independent shop."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,sys,json,runpy,lzma
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,E,git,read,pin=[G[x]for x in ('F','E','git','read','PIN')]
prior=read(H.parent/'v89-build/validation-Codex.json')['historical']
trial=read(E/'checks-Codex.json')['wait90']
M=H.parent/'v87-plan'
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def focus(q):
    for k in ('field','scope-check','coastal','other','change-wait','cart-cross','cross'):
        dest=q/'focused'/k
        assert (dest/'arms/wait90.py').read_bytes()==(q/'arms/wait90.py').read_bytes()
        for f in E.glob(f'{k}-Codex.json*'):assert f.read_bytes()==(dest/f.name).read_bytes(),f
    for f in E.glob('retention-*.json*'):
        assert f.read_bytes()==(q/'targeted'/f.name).read_bytes()
    for name in ('edits','shops','dialogue','weaving'):
        f='retention-'+name+'.json'
        assert (E.parent/'v89-plan'/f).read_bytes()==(q/'targeted'/f).read_bytes()
    assert (q/'plan-archive.log').read_text().splitlines()[-1]=='Verified the v90 decision against frozen v89.'
    observed=read(H/'observations-Codex.json')
    assert len(observed)==71
    for f,h in observed.items():assert sha256((q/f).read_bytes()).hexdigest()==h,f
    assert read(q/'ribbon-delta.json')==json.loads(lzma.decompress((H.parent/'v86-plan/cases-Codex.json.xz').read_bytes()))['ribbons']
    result=read(q/'panels-Codex.json')
    assert result==dict(read(M/'selected-Codex.json')['panels'],arm='wait90')
    assert digest(dict(result,arm='verified'))==trial['panels']
def field():
    m=runpy.run_path(str(H/'bench-Codex.py'))
    with redirect_stdout(io.StringIO()):data=m['report'](H,True)
    assert data['cases']==2544 and data['executions']==15264 and len(data['gained'])==320
    assert data['archive']=='a927c2a1bcf4c994eddc056d740b72c9202fdebb57afaa46bd525e05723865bd'
    assert all(data['groups'][k]['all']['incompatible']==8 for k in ('v89','v90'))
    return data['archive']
def inventory(r,h,team):
    assert h['trial']==trial['program']and h['control']==prior['trial']
    assert h['replay']==trial['cases']and h['current']==trial['checked']==49
    assert h['historical']==prior['historical']and h['checked_locations']==470 and h['moved']==470
    assert set(h['reconciled'])==set(prior['reconciled'])and len(h['reconciled'])==13
    lines=team.splitlines()
    extra={f'forks/fork_4/agent_v{i}.py 358 153 0 0'for i in (71,72,73)}
    extra.update(f'forks/fork_5/agent_v{i}.py 312 155 0 0'for i in (51,52))
    assert all(lines.count(x)==1 for x in extra)and r['compared']==148
    old=(H.parent/'v89-build/team-Codex.txt').read_text().replace(G['BASE'],pin)
    assert [row for row in lines if row not in extra]==old.replace('functions 1236 paragraphs 264 ','functions 1236 paragraphs 265 ').splitlines()
    assert h['entries']==len(lines)-2 and lines[0]==h['team']and h['worst']==lines[-1]=='worst 0'
    assert h['compared']==r['compared']and r['compared']>=trial['build']['compared']
    assert r['ok']and r['agent_main']and r['artifact_sha256']==pin and r['artifact']==str(F/'dist/agent.py')
    assert r['source_bytes']==r['artifact_bytes']==899986 and r['size_ok']and r['similarity_ok']
    assert not any(r[t]for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
def report(h):
    return dict(plan=G['PLAN'],control=G['BASE'],source=trial['program'],historical=h,
                primary=read(M/'selected-Codex.json')['panels']['primary'],matched_groups=51,paths=27,legacy=trial['observations'],
                studio=field(),restored=True,release=False)
def validate(q,ref):
    raw=G['build']()
    run=q/'retained-wait90'
    for f in (F/'agent.py',F/'dist/agent.py',*[q/s/'arms/wait90.py'for s in ('','targeted','retained-wait90')]):
        assert f.read_bytes()==raw
    focus(q)
    h=runpy.run_path(str(H/'history-Codex.py'))['compare'](ref,run)
    legacy=runpy.run_path(str(M/'legacy-Codex.py'))
    legacy['T']['build']=runpy.run_path(str(H.parent/'v89-plan/trials-Codex.py'))['build']
    control=legacy['normalize'](ref/'gates-joint89/rev-checks.json','joint89')
    legacy['T']['build']=runpy.run_path(str(E/'trials-Codex.py'))['build']
    rows=legacy['normalize'](run/'gates-wait90/rev-checks.json','wait90')
    assert rows==control and digest(rows)==trial['observations']
    r=read(q/'development.json')
    assert r==dict(read(run/'build.json'),artifact=str(F/'dist/agent.py'))
    inventory(r,h,(run/'team.txt').read_text())
    return report(h)
def frozen():
    r=read(F/'agent_v90.json')
    raw=(F/'agent_v90.py').read_bytes()
    assert G['build']()==raw and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==90 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    data=read(H/'validation-Codex.json')
    gate=read(F/'dist/gate-v90.json')
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    inventory(gate,data['historical'],(H/'team-Codex.txt').read_text())
    assert report(data['historical'])==data
    print('Verified v90',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
