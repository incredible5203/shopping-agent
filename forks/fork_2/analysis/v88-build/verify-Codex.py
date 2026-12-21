"""Reconcile installation, archived trials, the fresh shop, and both historical runs."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,sys,json,runpy
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,E,git,read,pin=[G[x]for x in ('F','E','git','read','PIN')]
prior=read(H.parent/'v87-build/validation-Codex.json')['historical']
trial=read(E/'checks-Codex.json')['terms88']
M=H.parent/'v87-plan'
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def focus(q):
    for k in ('equivalence','transfer','revision','protected','annotations'):
        for ext in (('.json',)if k=='annotations'else ('.json','.json.xz')):
            f=k+'-Codex'+ext
            assert (q/'focused'/f).read_bytes()==(E/f).read_bytes(),f
    for f in E.glob('retention-*.json'):
        assert f.read_bytes()==(q/'targeted'/f.name).read_bytes()
    observed=read(H/'observations-Codex.json')
    assert len(observed)==71
    for f,h in observed.items():assert sha256((q/f).read_bytes()).hexdigest()==h,f
    import lzma
    assert read(q/'ribbon-delta.json')==json.loads(lzma.decompress((H.parent/'v86-plan/cases-Codex.json.xz').read_bytes()))['ribbons']
    result=read(q/'panels-Codex.json')
    assert result==dict(read(M/'selected-Codex.json')['panels'],arm='terms88')
    assert digest(dict(result,arm='verified'))==trial['panels']
def field():
    for name in ('meridian','meridian-stop'):
        m=runpy.run_path(str(H/f'{name}-Codex.py'))
        p='meridian-protocol'if name=='meridian'else name
        assert m['sha']((H/f'{p}-Codex.md').read_bytes())==m['PROTOCOL']
        with redirect_stdout(io.StringIO()):m['report'](H,True)
    result=read(H/'meridian-Codex.json')
    assert result['executions']==18432 and len(result['gained'])==576
    return dict(main=result['archive_sha256'],recipient=read(H/'meridian-stop-Codex.json')['archive'])
def inventory(r,h,team):
    assert h['trial']==trial['program']and h['control']==prior['trial']
    assert h['replay']==trial['cases']and h['current']==trial['checked']==49
    assert h['historical']==prior['historical']and h['checked_locations']==470
    assert set(h['reconciled'])==set(prior['reconciled'])and len(h['reconciled'])==13
    extra=['forks/fork_4/agent_v69.py 358 153 0 0','forks/fork_5/agent_v50.py 312 155 0 0']
    lines=team.splitlines()
    assert h['entries']==160 and lines[0]==h['team']and h['worst']==lines[-1]=='worst 0'
    assert all(lines.count(x)==1 for x in extra)
    assert [v for v in lines if v not in extra]==(H.parent/'v87-build/team-Codex.txt').read_text().replace(G['BASE'],pin).splitlines()
    assert h['compared']==r['compared']and r['compared']>=trial['build']['compared']
    assert r['ok']and r['agent_main']and r['artifact_sha256']==pin and r['artifact']==str(F/'dist/agent.py')
    assert r['source_bytes']==r['artifact_bytes']==899075 and r['size_ok']and r['similarity_ok']
    assert not any(r[t]for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
def report(h):
    return dict(plan=G['PLAN'],control=G['BASE'],source=trial['program'],historical=h,
                primary=read(M/'selected-Codex.json')['panels']['primary'],matched_groups=51,paths=27,legacy=trial['observations'],
                field=field(),restored=True,release=False)
def validate(q,ref):
    raw=G['build']()
    run=q/'retained-terms88'
    for f in (F/'agent.py',F/'dist/agent.py',*[q/s/'arms/terms88.py'for s in ('','focused','targeted','retained-terms88')]):
        assert f.read_bytes()==raw
    focus(q)
    h=runpy.run_path(str(H/'history-Codex.py'))['compare'](ref,run)
    legacy=runpy.run_path(str(M/'legacy-Codex.py'))
    control=legacy['normalize'](ref/'gates-verified/rev-checks.json','verified')
    legacy['T']['build']=runpy.run_path(str(E/'trials-Codex.py'))['build']
    rows=legacy['normalize'](run/'gates-terms88/rev-checks.json','terms88')
    assert rows==control and digest(rows)==trial['observations']
    r=read(q/'development.json')
    assert r==dict(read(run/'build.json'),artifact=str(F/'dist/agent.py'))
    inventory(r,h,(run/'team.txt').read_text())
    return report(h)
def frozen():
    r=read(F/'agent_v88.json')
    raw=(F/'agent_v88.py').read_bytes()
    assert G['build']()==raw and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==88 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    data=read(H/'validation-Codex.json')
    gate=read(F/'dist/gate-v88.json')
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    inventory(gate,data['historical'],(H/'team-Codex.txt').read_text())
    assert report(data['historical'])==data
    print('Verified v88',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
