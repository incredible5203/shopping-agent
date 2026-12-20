"""Audit the new and preserved results. Keep bad controls and validate every changed store action."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,lzma
H=Path(__file__).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,P,git,read=map(G.get,('F','P','git','read'))
V=runpy.run_path(str(P/'verify-Codex.py'))
digest,diff=V['digest'],V['M']['diff']
plan=read(P/'audit-Codex.json')
def pinned(r):
    assert r['ok'] and r['source_bytes']==r['artifact_bytes']==899871
    assert r['compared']>=127 and r['artifact_sha256']==G['PIN']
    assert r['similarity_ok']and not any(r[k]for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
def evaluate(data):
    result={}
    for name,count,valid,charges,edits in [('lighting',576,160,176,16),('packs',112,32,0,0)]:
        rows=data[name]
        ref,trial=rows['v79'],rows['ftnvp']
        assert len(ref)==len(trial)==count
        summary=result[name]={arm:V['M']['measure'](ref,r)for arm,r in rows.items()}
        a,b=summary['v79'],summary['ftnvp']
        assert b==V['M']['verify'](ref,trial)
        assert a['totals']['valid']==b['totals']['valid']==valid
        assert b['public']==sum(b['gains'].values())==charges+edits
        for err,number in [('unauthorized payment',charges),('unauthorized edit',edits)]:
            assert a['errors'].get(err,0)-b['errors'].get(err,0)==number
        assert all(not r['totals']['calls']and not r['totals']['cost']for r in summary.values())
        if name=='packs':
            assert all(row['initial']==['',None]for row in trial.values())
            assert all(t==ref for t in rows.values())
            assert b['errors']=={'repeated rejected write':8,'unauthorized payment':56}
            assert all(r['public']['cart']==r['requested']for r in trial.values()if r['public']['paid'])
        else:
            assert sum(summary['always']['losses'].values())==128
            assert summary['replace']['errors']['unauthorized payment']==128
            assert b['errors']=={'unauthorized payment':112,'missed order':16,'unauthorized edit':16,'cart':16}
    return result
def fresh(q):
    data={name:{arm:read(q/f'{name}-{arm}.json')for arm in ('v79','ftnvp','always','replace')}for name in ('lighting','packs')}
    scores=evaluate(data)
    compressed=lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),preset=4)
    (q/'holdouts-Codex.json.xz').write_bytes(compressed)
    return dict(sha256=sha256(compressed).hexdigest(),panels=scores)
def panels(q):
    packed=P/'outcomes-Codex.json.xz'
    assert sha256(packed.read_bytes()).hexdigest()==plan['records']
    old=V['unpack'](packed)
    assert V['evaluate'](old)==plan['scores']
    actual=V['collect'](q)
    assert actual==old
    rest=V['controls'](q)
    assert all(v==plan[k]for k,v in rest.items())
    assert V['D']['verify'](V['V'],q)==plan['mixed']
    assert (q/'mixed-Codex.json.xz').read_bytes()==(P/'mixed-Codex.json.xz').read_bytes()
    tests=(q/'store.log').read_text()
    assert 'Ran 19 tests'in tests and '\nOK\n'in tests and 'solved 23 of 23 scenarios'in tests
    return dict(plan=G['PLAN'],control=G['T']['pin'],proposal=plan['sources']['ftnvp'],reproduced=plan['records'],
        **rest,simulator=[19,23],release=False,holdouts=fresh(q))
def check(root):
    q=root/'work'
    raw=G['validate'](root)
    if '--installed'in sys.argv:assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    report=panels(q)
    if '--panels'in sys.argv:return report
    r=V['R']['check'](q,'ftnvp')
    previous=plan['retained']
    assert all(r[k]==previous[k]for k in ('normalized_results','trace_offsets','current','historical','worst','team','source'))
    assert r['compared']>=previous['compared']
    installed=read(root/'development.json')
    pinned(installed)
    assert installed==dict(read(q/'retained-ftnvp/build.json'),artifact=str(F/'dist/agent.py'))
    assert (q/'retained-ftnvp/team.txt').read_bytes()==(root/'team.txt').read_bytes()
    report.update(retained=r,source=r['source'])
    return report
def frozen():
    r=read(F/'agent_v80.json')
    raw=(F/'agent_v80.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=G['PIN'])
    assert r['version']==80 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v80.json')
    pinned(gate)
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    report=read(H/'validation-Codex.json')
    assert report['source']==plan['sources']['ftnvp']and report['inherited']==plan['inherited']
    assert report['reproduced']==plan['records'] and report['release']is False
    assert all(report[k]==plan[k]for k in ('extra','alternating','questions'))
    assert report['retained']['normalized_results']==plan['retained']['normalized_results']
    assert read(H/'gates-Codex.json')['sha256']==G['PIN']
    assert (H/'team-Codex.txt').read_text().splitlines()[0]==report['retained']['team']
    file=H/'holdouts-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==report['holdouts']['sha256']
    assert evaluate(V['unpack'](file))==report['holdouts']['panels']
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if '--frozen'in sys.argv:frozen()
    elif '--fresh'in sys.argv:print(json.dumps(fresh(Path(next(x for x in sys.argv[1:]if x!='--fresh'))/'work'),sort_keys=True,indent=1))
    else:print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=1))
