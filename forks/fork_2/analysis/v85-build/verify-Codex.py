"""Reconcile local, replay and blind evidence before freezing. Check the archive afterwards."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,lzma
if not __debug__:raise SystemExit('Require assertions')
E=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(E/'implement-Codex.py'))
F,D,git,read,pin=map(G.get,('F','D','git','read','PIN'))
V=runpy.run_path(str(D/'verify-Codex.py'))
plan=read(D/'audit-Codex.json')
def pinned(report):
    assert report==dict(read(D/'comparison-Codex.json'),artifact=str(F/'dist/agent.py'))
    assert report['ok'] and report['artifact_sha256']==pin and report['artifact_bytes']==899230
def blind():
    script=runpy.run_path(str(E/'blind-Codex.py'))
    summary=read(E/'blind-Codex.json')
    raw=(E/'blind-Codex.json.xz').read_bytes()
    assert summary['archive_sha256']==sha256(raw).hexdigest()
    assert script['PROTOCOL']==summary['protocol']==sha256((E/'blind-protocol-Codex.md').read_bytes()).hexdigest()
    data=json.loads(lzma.decompress(raw))
    visits=data['evidence']
    assert len(data['contracts'])==396 and summary['visits_per_arm']==1188
    for a in ('v84','v85'):
        assert visits[a].keys()==data['contracts'].keys()
        assert list(script['PINS'][a])==summary['pins'][a]
        assert summary[a]==script['summarize'](visits[a])
    assert summary['v84']['passed']==72 and summary['v85']['passed']==144
    assert not any(summary[k] for k in ('losses','added_errors','higher_resources'))
    gains=[]
    for key,s in data['contracts'].items():
        a,b=[visits[v][key]for v in ('v84','v85')]
        assert set(b['errors'])<=set(a['errors'])
        if a['errors']and not b['errors']:gains.append(key)
        assert b['resources']==a['resources']
        for field in ('cart','writes','receipt','paid'):
            assert b['actual'][field] in (s['expected'][field],a['actual'][field])
        assert all(b['actual'][k]==a['actual'][k] for k in ('cart','writes'))
        assert b['actual']['requirements']==s['expected']['requirements']
    assert sorted(gains)==sorted(summary['gains'])and len(gains)==72
    return summary['archive_sha256']
def report():
    hist=plan['history']
    return dict(plan=G['PLAN'],control=V['G']['T']['pin'],source=hist['candidate'],release=False,
        panels=plan['panels'],replayed=hist,shop=plan['shop']['pricedrop']['total'],
        blind=blind(),spans=30,restored=True)
def checks(root):
    raw=G['build']()
    for path in (F/'agent.py',F/'dist/agent.py',root/'arms/pricedrop.py',root/'selected/retained-pricedrop/arms/pricedrop.py'):
        assert path.read_bytes()==raw
    assert V['inputs'](root)==plan['focus']
    store=(root/'current-store.log').read_text()
    assert 'Ran 19 tests' in store and '\nOK\n' in store and 'solved 23 of 23 scenarios'in store
    assert (root/'shop-pricedrop.json').read_bytes()==lzma.decompress((D/'shop-Codex.json.xz').read_bytes())
    assert read(root/'panels.json')==plan['panels']
    assert runpy.run_path(str(D/'history-Codex.py'))['validate'](root)==plan['history']
    x=root/'selected/retained-pricedrop'
    assert read(x/'build.json')==read(D/'comparison-Codex.json')
    assert read(x/'gates.json')==read(D/'gates-Codex.json')
    assert (x/'team.txt').read_bytes()==(D/'team-Codex.txt').read_bytes()
    pinned(read(root/'development.json'))
    return report()
def frozen():
    r=read(F/'agent_v85.json')
    raw=(F/'agent_v85.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==85 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v85.json')
    pinned(gate)
    assert gate==read(E/'development-Codex.json')and r['gates']['compared']==gate['compared']
    assert read(E/'validation-Codex.json')==report()
    assert read(D/'gates-Codex.json')['current_passed']==49 and plan['history']['worst']=='worst 0'
    print('Verified v85',pin)
if __name__=='__main__':
    if sys.argv[1:] == ['--frozen']:frozen()
    else:print(json.dumps(checks(Path(sys.argv[1])),sort_keys=True,indent=1))
