"""Reproduce the v82 decision, test independent stores and verify immutable build provenance."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy
H=Path(__file__).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,P,git,read=map(G.get,('F','P','git','read'))
V=runpy.run_path(str(P/'verify-Codex.py'))
plan=read(P/'audit-Codex.json')
base,chosen='v81','scoped'
def pinned(r):
    assert r['ok']and r['source_bytes']==r['artifact_bytes']==899989
    assert r['compared']>=plan['retained']['compared']and r['artifact_sha256']==G['PIN']
    assert r['similarity_ok']and not any(r[k]for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
def evaluate(data):
    summary={}
    assert set(data)=={base,chosen,'verified','trust'}
    for detail in ('plain','full'):
        ref=data[base][detail]
        assert len(ref)==360
        group=summary[detail]={}
        for arm,sets in data.items():
            trial=sets[detail]
            assert trial.keys()==ref.keys()
            d=group[arm]=V['P']['measure'](ref,trial)
            if arm==chosen:d['savings']=V['no_harm'](detail,ref,trial)
            for k,r in trial.items():
                p=r['public']
                assert len(p['calls'])==p['steps'] and p['attempts']==int(bool(p['paid']))
                assert not p['models']and not p['cost']
                if p['paid']:assert p['cart']==p['receipt']==r['expected']and p['paid']==r['actual']
                if arm==chosen:assert r['errors']==sets['plain'][k]['errors']
        assert [group[k]['totals']['correct']for k in (base,chosen,'verified','trust')]==[174,264,258,210]
        assert group[chosen]['totals']['valid']==group[base]['totals']['valid']==120
        assert group[chosen]['errors']=={'unauthorized payment':96}
        assert group[chosen]['savings']==(8 if detail=='plain'else 0)
        assert group[chosen]['gains']['stop']==6
        assert group['verified']['losses']=={'exception':6}
        assert sum(group['trust']['losses'].values())>=6
    return summary
def check(root):
    q=root/'work'
    raw=G['validate'](root)
    if '--installed'in sys.argv:assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    audit=V['archive'](q)
    r=audit['retained']
    assert r['compared']>=plan['retained']['compared']
    assert dict(audit,retained=dict(r,compared=plan['retained']['compared']))==plan
    for name in ('paths','outcomes','products'):
        file=name+'-Codex.json.xz'
        assert (q/file).read_bytes()==(P/file).read_bytes()
    data={n:read(q/f'aquatics-{n}.json')for n in (base,chosen,'verified','trust')}
    blob=V['pack'](data)
    (q/'holdouts-Codex.json.xz').write_bytes(blob)
    holdouts=dict(sha256=sha256(blob).hexdigest(),panels=evaluate(data))
    installed=read(root/'development.json')
    pinned(installed)
    assert installed==dict(read(q/'retained-scoped/build.json'),artifact=str(F/'dist/agent.py'))
    assert (q/'retained-scoped/team.txt').read_bytes()==(root/'team.txt').read_bytes()
    return dict(plan=G['PLAN'],control=G['T']['pin'],proposal=plan['sources'][chosen],reproduced=plan['records'],
        **{k:audit[k]for k in ('inherited','extra','alternating','questions','paths','simulator')},
        release=False,holdouts=holdouts,retained=r,source=r['source'])
def frozen():
    r=read(F/'agent_v82.json')
    raw=(F/'agent_v82.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=G['PIN'])
    G['reverse'](raw)
    assert r['version']==82 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v82.json')
    pinned(gate)
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    report=read(H/'validation-Codex.json')
    assert report['source']==plan['sources'][chosen]and report['plan']==G['PLAN']
    assert report['reproduced']==plan['records'] and report['release']is False
    assert all(report[k]==plan[k]for k in ('inherited','extra','alternating','questions','paths','simulator'))
    assert report['retained']['normalized_results']==plan['retained']['normalized_results']
    assert read(H/'gates-Codex.json')['sha256']==G['PIN']
    assert (H/'team-Codex.txt').read_text().splitlines()[0]==report['retained']['team']
    file=H/'holdouts-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==report['holdouts']['sha256']
    assert evaluate(V['unpack'](file))==report['holdouts']['panels']
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if '--frozen'in sys.argv:frozen()
    else:print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=1))
