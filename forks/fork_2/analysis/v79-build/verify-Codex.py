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
    assert r['ok'] and r['source_bytes']==r['artifact_bytes']==899945
    assert r['compared']>=126 and r['artifact_sha256']==G['PIN']
    assert r['similarity_ok']and not any(r[k]for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
def evaluate(data):
    result={}
    for name,count,valid,charges,edits in [('music',512,112,112,8),('receipts',96,40,24,0)]:
        rows=data[name]
        ref,trial=rows['v78'],rows['nrac']
        assert len(ref)==len(trial)==count
        summary=result[name]={arm:V['M']['measure'](ref,r)for arm,r in rows.items()}
        a,b=summary['v78'],summary['nrac']
        assert b==V['M']['verify'](ref,trial)
        assert a['totals']['valid']==b['totals']['valid']==valid
        assert b['public']==sum(b['gains'].values())==charges+edits
        for err,number in [('unauthorized payment',charges),('unauthorized edit',edits)]:
            assert a['errors'].get(err,0)-b['errors'].get(err,0)==number
        assert all(not r['totals']['calls']and not r['totals']['cost']for r in summary.values())
        for arm in ('sticky','anyterm'):assert summary[arm]['losses']
        if name=='receipts':
            assert all(ref[j]['observed']==row['observed']and ref[j]['actual']==row['actual']for j,row in trial.items())
            assert {k.split('/')[0]for k,v in trial.items()if v['errors']}=={'hidden','recipient'}
        else:
            assert sum(summary['sticky']['losses'].values())==80
    return result
def fresh(q):
    data={name:{arm:read(q/f'{name}-{arm}.json')for arm in ('v78','nrac','sticky','anyterm')}for name in ('music','receipts')}
    scores=evaluate(data)
    compressed=lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),preset=4)
    (q/'holdouts-Codex.json.xz').write_bytes(compressed)
    return dict(sha256=sha256(compressed).hexdigest(),panels=scores)
def panels(q):
    packed=P/'outcomes-Codex.json.xz'
    assert sha256(packed.read_bytes()).hexdigest()==plan['records']
    old=V['unpack'](packed)
    assert V['evaluate'](old)==plan['scores']
    earlier=V['B']['original']()
    for name,group in old.items():
        ref=group['v78']
        if name in V['prior']:
            assert earlier[name]==ref
            if name=='book':actual=V['B']['book'](q,'nrac')
            elif name=='edits':actual=read(q/'extra/edits-nrac.json')['control']
            else:actual=read(q/f'{name}-nrac.json')
            assert actual==ref|group['nrac']
        else:
            arms=['v78','nrac','nr','ac','sticky','anyterm']
            if name in V['primary']:arms.append('layout')
            for arm in arms:assert read(q/f'{name}-{arm}.json')==ref|group[arm],(name,arm)
    rest=V['controls'](q)
    assert all(v==plan[k]for k,v in rest.items())
    assert read(q/'timing.json')==read(P/'timing-Codex.json')
    assert V['digest'](runpy.run_path(str(P/'diagnostics-Codex.py'))['check'](V['V'],q))==plan['diagnostics']
    tests=(q/'store.log').read_text()
    assert 'Ran 19 tests'in tests and '\nOK\n'in tests and 'solved 23 of 23 scenarios'in tests
    return dict(plan=G['PLAN'],control=G['T']['pin'],proposal=plan['sources']['nrac'],reproduced=plan['records'],
        **rest,simulator=[19,23],release=False,holdouts=fresh(q))
def check(root):
    q=root/'work'
    raw=G['validate'](root)
    if '--installed'in sys.argv:assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    report=panels(q)
    if '--panels'in sys.argv:return report
    r=V['R']['check'](q,'nrac')
    previous=plan['retained']
    assert all(r[k]==previous[k]for k in ('normalized_results','trace_offsets','current','historical','worst','team','source'))
    assert r['compared']>=previous['compared']
    installed=read(root/'development.json')
    pinned(installed)
    assert installed==dict(read(q/'retained-nrac/build.json'),artifact=str(F/'dist/agent.py'))
    assert (q/'retained-nrac/team.txt').read_bytes()==(root/'team.txt').read_bytes()
    report.update(retained=r,source=r['source'])
    return report
def frozen():
    r=read(F/'agent_v79.json')
    raw=(F/'agent_v79.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=G['PIN'])
    assert r['version']==79 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v79.json')
    pinned(gate)
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    report=read(H/'validation-Codex.json')
    assert report['source']==plan['sources']['nrac']and report['inherited']==plan['inherited']
    assert report['reproduced']==plan['records'] and report['release']is False
    file=H/'holdouts-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==report['holdouts']['sha256']
    assert evaluate(V['unpack'](file))==report['holdouts']['panels']
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if '--frozen'in sys.argv:frozen()
    elif '--fresh'in sys.argv:print(json.dumps(fresh(Path(next(x for x in sys.argv[1:]if x!='--fresh'))/'work'),sort_keys=True,indent=1))
    else:print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=1))
