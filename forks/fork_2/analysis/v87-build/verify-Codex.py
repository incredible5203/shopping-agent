"""Reconcile the approved bytes, control series, historical reports and independent holdout."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,sys,json,runpy
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,E,git,read,pin=[G[x]for x in ('F','E','git','read','PIN')]
prior=read(H.parent/'v86-build/validation-Codex.json')['historical']
trial=read(E/'selected-Codex.json')
def focus(q):
    for k in ('interruption','revised-payment','revised-stores'):
        for ext in ('.json','.json.xz'):
            f=k+'-Codex'+ext
            assert (q/f).read_bytes()==(E/f).read_bytes()
    with redirect_stdout(io.StringIO()):
        edits=runpy.run_path(str(E/'recheck-edits-Codex.py'))['compare'](q,['current','slim','pay','confirmed','verified'])
        runpy.run_path(str(E/'panels-Codex.py'))['check'](q,'verified')
    assert all(edits[k]==val for k,val in trial['edits'].items())
    assert read(q/'panels-Codex.json')==trial['panels']
def museum():
    r=runpy.run_path(str(H/'pressroom-Codex.py'))
    assert sha256((H/'pressroom-protocol-Codex.md').read_bytes()).hexdigest()==r['RULE']
    with redirect_stdout(io.StringIO()):r['report'](H,True)
    data=read(H/'pressroom-Codex.json')
    assert data['executions']==12672 and data['contracts']==2112 and len(data['gained'])==672
    assert [data['groups'][v]['all']['correct']for v in ('v86','v87')]==[992,1664]
    return data['archive_sha256']
def inventory(r,h,team):
    assert h['trial']==trial['program']and h['control']==prior['trial']
    assert h['replay']==trial['cases']and h['current']==trial['checked']==49
    assert h['historical']==prior['historical']and h['checked_locations']==470
    assert set(h['reconciled'])==set(prior['reconciled'])and len(h['reconciled'])==13
    assert h['team']==trial['team']and h['worst']==trial['worst']
    assert h['entries']==trial['entries']and team==(E/'selected-team-Codex.txt').read_text()
    assert h['compared']==r['compared']and r['compared']>=trial['compared']
    assert r['ok']and r['agent_main']and r['artifact_sha256']==pin and r['artifact']==str(F/'dist/agent.py')
    assert r['source_bytes']==r['artifact_bytes']==899880 and r['size_ok']and r['similarity_ok']
    assert not any(r[t]for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
def report(h):
    return dict(plan=G['PLAN'],control=G['BASE'],source=trial['program'],historical=h,
                primary=trial['panels']['primary'],matched_groups=51,paths=27,legacy=read(E/'legacy-Codex.json')['sha256'],
                pressroom=museum(),restored=True,release=False)
def validate(q,ref):
    raw=G['build']()
    run=q/'retained-verified'
    for f in (F/'agent.py',F/'dist/agent.py',q/'arms/verified.py',run/'arms/verified.py'):
        assert f.read_bytes()==raw
    focus(q)
    compare=runpy.run_path(str(E/'history-Codex.py'))['compare']
    compare.__globals__['choice']='verified'
    h=compare(ref,run)
    assert runpy.run_path(str(E/'legacy-Codex.py'))['audit'](ref,run)==read(E/'legacy-Codex.json')
    assert read(run/'gates.json')==read(E/'selected-gates-Codex.json')
    r=read(q/'development.json')
    assert r==dict(read(run/'build.json'),artifact=str(F/'dist/agent.py'))
    inventory(r,h,(run/'team.txt').read_text())
    return report(h)
def frozen():
    r=read(F/'agent_v87.json')
    raw=(F/'agent_v87.py').read_bytes()
    assert G['build']()==raw and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==87 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    data=read(H/'validation-Codex.json')
    gate=read(F/'dist/gate-v87.json')
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    inventory(gate,data['historical'],(H/'team-Codex.txt').read_text())
    assert report(data['historical'])==data
    print('Verified v87',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
