"""Reconcile the fresh build, original trials, adverse controls and independent store."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import sys,json,runpy
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
H=Path(__file__).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,P,git,read=map(G.get,('F','P','git','read'))
V=runpy.run_path(str(P/'verify-Codex.py'))
plan=read(P/'audit-Codex.json')
base,chosen='v82','mqwax'
arms=(base,chosen,'mqw','prefix','lock','drop')
def pinned(r):
    assert r['ok']and r['source_bytes']==r['artifact_bytes']==899847
    assert r['compared']>=plan['retained'][chosen]['compared']and r['artifact_sha256']==G['PIN']
    assert r['similarity_ok']and not any(r[k]for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
def evaluate(data):
    summary={}
    assert set(data)==set(arms)
    for detail in ('sparse','detailed'):
        ref=data[base][detail]
        assert len(ref)==552
        group=summary[detail]={}
        for arm,sets in data.items():
            trial=sets[detail]
            assert trial.keys()==ref.keys()
            d=group[arm]=V['P']['measure'](ref,trial)
            if arm in ('mqw',chosen):d['shorter']=V['V']['no_harm'](detail,ref,trial)
            for k,r in trial.items():
                p=r['public']
                assert len(p['calls'])==p['steps'] and p['attempts']==int(bool(p['paid']))
                assert not p['models']and not p['cost']
                if p['paid']:assert p['cart']==p['receipt']==r['expected']and p['paid']==r['actual']
                if arm==chosen:assert r['errors']==sets['sparse'][k]['errors']
        assert [group[k]['totals']['correct']for k in (base,'mqw',chosen)]==[312,444,492]
        assert group[chosen]['errors']=={'unauthorized payment':36,'unauthorized edit':12,'cart':12,'missed order':12}
        assert group[chosen]['totals']['writes']==352 and group[chosen]['totals']['valid']==228
        assert group[chosen]['totals']['steps']==(3108 if detail=='sparse' else 2904)
        assert group[chosen]['totals']['valid']==group[base]['totals']['valid']
        assert sum(group['lock']['losses'].values())==132 and not group['drop']['losses']
        assert [group[k]['totals']['correct']for k in ('prefix','lock','drop')]==[456,336,348]
    return summary
def check(root):
    q=root/'small'
    j=root/'work'
    raw=G['validate'](root)
    if '--installed'in sys.argv:assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    if '--installed'in sys.argv and (root/'panels.json').is_file():
        # The panel runner finished before the two historical runners. Check the
        # whole signed-off dataset and every fresh compressed file below.
        audit=read(root/'panels.json')
        assert audit=={k:v for k,v in plan.items()if k!='retained'}
        audit['retained']={a:V['R']['check'](p,a)for p,a in [(j,chosen),(q,'mqw')]}
    else:audit=V['archive'](q,j)
    for arm,result in audit['retained'].items():
        earlier=plan['retained'][arm]
        assert result['compared']>=earlier['compared']
        assert dict(result,compared=earlier['compared'])==earlier
    assert dict(audit,retained=plan['retained'])==plan
    for name in ('paths','outcomes','products','edits'):
        file=name+'-Codex.json.xz'
        assert (q/file).read_bytes()==(P/file).read_bytes()
    changes=runpy.run_path(str(P/'edits-Codex.py'))['check'](q)
    assert changes==read(P/'edits-Codex.json')
    assert (j/'histories-Codex.json.xz').read_bytes()==(P/'histories-Codex.json.xz').read_bytes()
    data={a:read(q/f'tins-{a}.json')for a in arms}
    blob=V['pack'](data)
    (q/'holdouts-Codex.json.xz').write_bytes(blob)
    holdouts=dict(sha256=sha256(blob).hexdigest(),panels=evaluate(data))
    installed=read(root/'development.json')
    pinned(installed)
    assert installed==dict(read(j/'retained-mqwax/build.json'),artifact=str(F/'dist/agent.py'))
    assert (j/'retained-mqwax/team.txt').read_bytes()==(root/'team.txt').read_bytes()
    r=audit['retained'][chosen]
    return dict(plan=G['PLAN'],control=G['T']['pin'],proposal=plan['sources'][chosen],reproduced=plan['records'],
        **audit['controls'][chosen],paths=audit['paths'],simulator=audit['simulator'],primary=audit['primary'][chosen],
        edits=changes['records'],release=False,holdouts=holdouts,retained=r,source=r['source'])
def frozen():
    r=read(F/'agent_v83.json')
    raw=(F/'agent_v83.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=G['PIN'])
    G['reverse'](raw)
    assert r['version']==83 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v83.json')
    pinned(gate)
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    report=read(H/'validation-Codex.json')
    assert report['source']==plan['sources'][chosen]and report['plan']==G['PLAN']
    assert report['reproduced']==plan['records'] and report['release']is False
    assert all(report[k]==v for k,v in plan['controls'][chosen].items())
    assert report['primary']==plan['primary'][chosen]and report['paths']==plan['paths']
    assert report['edits']==read(P/'edits-Codex.json')['records']
    assert report['retained']['normalized_results']==plan['retained'][chosen]['normalized_results']
    assert read(H/'gates-Codex.json')['sha256']==G['PIN']
    assert (H/'team-Codex.txt').read_text().splitlines()[0]==report['retained']['team']
    file=H/'holdouts-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==report['holdouts']['sha256']
    assert evaluate(V['unpack'](file))==report['holdouts']['panels']
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if '--frozen'in sys.argv:frozen()
    else:print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=1))
