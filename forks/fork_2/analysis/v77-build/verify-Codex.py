"""Reconcile v77 with its decision and source commit and check dispatch effects individually."""
from pathlib import Path
from hashlib import sha256
import json,lzma,sys,runpy
H=Path(__file__).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,P,V,git,read=map(G.get,('F','P','V','git','read'))
def pinned(record):
    assert record['ok'] and record['source_bytes']==record['artifact_bytes']==899957
    assert record['compared']>=123 and record['artifact_sha256']==G['PIN']
    assert record['similarity_ok']and not any(record[k]for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
def frozen():
    r=read(F/'agent_v77.json')
    data=(F/'agent_v77.py').read_bytes()
    assert data==G['build']() and r['artifact']==dict(bytes=len(data),sha256=G['PIN'])
    assert r['version']==77 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):
        assert git('show',r['build_commit']+':'+str(F/name))==data
    gate=read(F/'dist/gate-v77.json')
    pinned(gate)
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    archive=H/'holdouts-Codex.json.xz'
    hold=read(H/'validation-Codex.json')['holdouts']
    assert sha256(archive.read_bytes()).hexdigest()==hold['sha256']
    assert evaluate(V['unpack'](archive))==hold['panels']
def evaluate(rows):
    results={}
    for key,count,fixes,losses in [('textiles',176,28,(16,0)),('press',112,12,(16,12))]:
        panel=rows[key]
        ref=panel['v76']
        assert len(ref)==count and sum(v['allowed']for v in ref.values())==64
        result=results[key]={}
        for name in ('v76','answered','marker','plain'):
            data=panel[name]
            d=result[name]=V['diff'](ref,data)
            d['valid']=sum(v['allowed']and bool(v['public']['paid'])for v in data.values())
            assert all(ref[k]['allowed']==r['allowed']for k,r in data.items())
            if name=='plain':
                assert not(d['new']or d['losses']or d['more'])
                assert len(d['gains'])==fixes and set(d['gains'])==set(d['actual_changes'])
                for k in d['gains']:V['healed'](k,ref[k],data[k])
                assert d['valid']==result['v76']['valid']
        assert (len(result['answered']['losses']),len(result['marker']['losses']))==losses
    return results
def panels(q):
    baseline=read(P/'audit-Codex.json')
    assert read(q/'audit.json')=={k:v for k,v in baseline.items()if k!='retained'}
    assert (q/'outcomes-Codex.json.xz').read_bytes()==(P/'outcomes-Codex.json.xz').read_bytes()
    assert (q/'revised/arms/plain.py').read_bytes()==(q/'arms/plain.py').read_bytes()
    inherited=V['equal_archive'](q/'revised','plain')
    assert inherited==baseline['inherited']
    paired={}
    for name in 'routes conversations optics refresh facts revisions cache lifecycle edits'.split():
        rows=read(q/f'{name}-plain.json')
        assert rows==read(q/f'{name}-answered.json'),name
        paired[name]=V['digest'](rows)
    tests=(q/'store.log').read_text()
    assert 'Ran 19 tests'in tests and '\nOK\n'in tests and 'solved 23 of 23 scenarios'in tests
    hold={k:{a:read(q/f'{k}-{a}.json')for a in ('v76','answered','marker','plain')}for k in ('textiles','press')}
    report=evaluate(hold)
    encoded=lzma.compress(json.dumps(hold,sort_keys=True,separators=(',',':')).encode())
    (q/'holdouts.json.xz').write_bytes(encoded)
    return dict(plan=G['PLAN'],control=G['R']['V']['pin'],proposal=baseline['sources']['answered'],
        paired=paired,inherited=inherited,simulator=[19,23],release=False,
        holdouts=dict(sha256=sha256(encoded).hexdigest(),panels=report),reproduced=baseline['records'])
def check(root):
    data=G['validate'](root)
    q=root/'work'
    if '--installed'in sys.argv:assert data==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    report=panels(q)
    if '--panels'in sys.argv:return report
    r=runpy.run_path(str(H/'retained-Codex.py'))['check'](q)
    previous=read(P/'audit-Codex.json')['retained']['answered']
    assert all(r[k]==previous[k]for k in ('normalized_results','historical','trace_offsets','current','worst'))
    assert r['compared']>=previous['compared']
    report.update(retained=r,source=r['source'])
    installed=read(root/'development.json')
    pinned(installed)
    assert installed==dict(read(q/'retained-plain/build.json'),artifact=str(F/'dist/agent.py'))
    assert (q/'retained-plain/team.txt').read_bytes()==(root/'team.txt').read_bytes()
    assert report['source']['sha256']==G['PIN']
    return report
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if '--frozen'in sys.argv:frozen()
    if not sys.argv[1].startswith('--'):print(json.dumps(check(Path(sys.argv[1])),indent=1,sort_keys=True))
