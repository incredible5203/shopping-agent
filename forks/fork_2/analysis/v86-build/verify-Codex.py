"""Reconcile fresh output with the reviewed v86 proposal and the independent orchard."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,json,lzma,sys,runpy
if not __debug__:raise SystemExit('Require assertions')
E=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(E/'implement-Codex.py'))
F,N,git,read,pin=map(G.get,('F','N','git','read','PIN'))
old=read(N/'retained-Codex.json')
load=lambda f:json.loads(lzma.decompress(f.read_bytes()))
def focus(q):
    data=load(N/'cases-Codex.json.xz')
    for a in ('control','attributed'):
        for p,sets in data['cancellation'].items():
            assert read(q/f'{p}-{a}.json')==sets[a],(p,a)
        assert load(q/f'explicit-{a}.json.xz')==data['explicit'][a]
        assert read(q/'shop-attributed.json')[a]==data['shop'][a]
    assert (q/'after-freeze-Codex.json.xz').read_bytes()==(N/'after-freeze-Codex.json.xz').read_bytes()
    assert read(q/'ribbon-delta.json')==data['ribbons']
    assert read(q/'panels-Codex.json')==read(N/'panels-Codex.json')
def orchard():
    R=runpy.run_path(str(E/'orchard-Codex.py'))
    f=E/'orchard-Codex.json.xz'
    doc=load(f)
    assert sha256((E/'orchard-protocol-Codex.md').read_bytes()).hexdigest()==R['PROTOCOL']
    cases=R['contracts']()
    assert json.loads(json.dumps(cases))==doc['contracts']
    with redirect_stdout(io.StringIO()):
        result=R['compare'](cases,doc['rows'])
    result['archive_sha256']=sha256(f.read_bytes()).hexdigest()
    assert json.loads(json.dumps(result))==read(E/'orchard-Codex.json')
    assert result['runs']==5520 and len(result['gained'])==192
    assert not any(result[k]for k in ('lost','added','more','adverse','changed'))
    assert [result[k]['groups']['all']['correct']for k in ('v85','v86')]==[448,640]
    return result['archive_sha256']
def inventory(r,history,team,gates):
    assert dict(history,compared=old['compared'],entries=old['entries'])==old
    assert history['entries']==158 and history['compared']==r['compared']==140
    assert r['ok'] and r['artifact_sha256']==pin and r['artifact']==str(F/'dist/agent.py')
    assert r['source_bytes']==r['artifact_bytes']==899957 and r['size_ok'] and r['similarity_ok']
    assert not any(r[t] for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
    assert gates==read(N/'gates-Codex.json')
    peer='forks/fork_4/agent_v68.py'
    assert sha256(Path(peer).read_bytes()).hexdigest()=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
    lines=team.splitlines()
    extra=peer+' 358 153 0 0'
    assert lines.count(extra)==1
    lines.remove(extra)
    assert lines==(N/'team-Codex.txt').read_text().splitlines()
def validate(q,ref):
    raw=G['build']()
    run=q/'retained-attributed'
    for f in (F/'agent.py',F/'dist/agent.py',q/'arms/attributed.py',run/'arms/attributed.py'):
        assert f.read_bytes()==raw
    focus(q)
    history=runpy.run_path(str(N/'history-Codex.py'))['compare'](ref,run)
    assert history==read(q/'history.json')
    r=read(q/'development.json')
    assert r==dict(read(run/'build.json'),artifact=str(F/'dist/agent.py'))
    inventory(r,history,(run/'team.txt').read_text(),read(run/'gates.json'))
    return dict(plan=G['PLAN'],control=G['BASE'],source=history['trial'],historical=history,
                primary=read(N/'panels-Codex.json')['primary'],matched_groups=51,paths=27,
                cancellation=read(N/'audit-Codex.json')['stop'],orchard=orchard(),restored=True,release=False)
def frozen():
    r=read(F/'agent_v86.json')
    raw=(F/'agent_v86.py').read_bytes()
    assert G['build']()==raw and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==86 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    report=read(E/'validation-Codex.json')
    gate=read(F/'dist/gate-v86.json')
    assert gate==read(E/'development-Codex.json')and r['gates']['compared']==gate['compared']
    inventory(gate,report['historical'],(E/'team-Codex.txt').read_text(),read(N/'gates-Codex.json'))
    assert report['plan']==G['PLAN']and report['control']==G['BASE']and report['source']==old['trial']
    assert report['orchard']==orchard()and not report['release']and report['restored']
    assert report['primary']==read(N/'panels-Codex.json')['primary']and report['cancellation']==read(N/'audit-Codex.json')['stop']
    print('Verified v86',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
