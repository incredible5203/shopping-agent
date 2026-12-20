"""Compare regenerated panels, actual dispatch, identity, all retained controls and the archive."""
import json,sys,runpy
from pathlib import Path
from hashlib import sha256
from collections import Counter
E=Path(__file__).parent
G=runpy.run_path(str(E/'implement-Codex.py'))
V,F,M,git=map(G.get,('V','F','M','git'))
read=V['read']
def pinned(record):
    assert record['ok'] and record['source_bytes']==record['artifact_bytes']==899696
    assert record['compared']>=120 and record['artifact_sha256']==G['PIN']
    assert record['similarity_ok']and not any(record[k]for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
def frozen():
    r=read(F/'agent_v75.json')
    data=(F/'agent_v75.py').read_bytes()
    assert data==G['build']()and r['artifact']==dict(bytes=len(data),sha256=G['PIN'])
    assert r['version']==75 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):
        assert git('show',r['build_commit']+':'+str(F/name))==data
    gate=read(F/'dist/gate-v75.json')
    pinned(gate)
    assert gate==read(E/'development-Codex.json')and r['gates']['compared']==gate['compared']
def controls(o):
    w=o/'work'
    # Trace offsets are integer keys in memory and string keys in JSON.
    report=json.loads(json.dumps(V['main'](w)))
    old=read(M/'audit-Codex.json')
    count=report['retained']['compared']
    assert count>=old['retained']['compared']
    assert report==dict(old,retained=dict(old['retained'],compared=count))
    assert (w/'outcomes.json.xz').read_bytes()==(M/'outcomes-Codex.json.xz').read_bytes()
    return report
def check(o):
    data=G['validate'](o)
    if '--installed'in sys.argv:
        assert data==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    report=controls(o)
    x=o/'work/checked'
    build=read(o/'development.json')
    pinned(build)
    assert build==dict(read(x/'build.json'),artifact=str(F/'dist/agent.py'))
    assert (x/'team.txt').read_bytes()==(o/'team.txt').read_bytes()
    assert read(x/'gates.json')['current_passed']==49
    test=(o/'store.log').read_text()
    assert 'Ran 19 tests'in test and '\nOK\n'in test and 'solved 23 of 23'in test
    trials=report['trials']
    return dict(plan=G['PLAN'],source=report['source']['t'],control=report['source']['v74'],
                changed='Loom.turns, line 15908',simulator=[19,23],release=False,
                reproduced=report['records'],retained=report['retained'],
                trials={k:{a:t[a]for a in ('v74','t')}for k,t in trials.items()},
                additional=events(o),language=language(o/'work'))
def language(w):
    rows=read(w/'scope-t.json')
    assert read(w/'scope-v74.json')==rows
    counts=Counter(k.split('/')[0] for k in rows)
    assert counts==dict(permitted=96,restricted=88,negative=24)
    assert all(v['errors']==(['unauthorized payment']if k.startswith('restricted/')else [])for k,v in rows.items())
    return dict(cases=len(rows),groups=counts,unauthorized=88,digest=V['digest'](rows))
def events(o):
    base,current=[read(o/f'events-{arm}.json') for arm in ('v74','t')]
    assert len(base)==len(current)==80 and base.keys()==current.keys()
    early=Counter()
    for key,r in current.items():
        a=base[key]
        assert not a['early']
        assert r==dict(a,early=r['early']),(key,a,r)
        if r['early']:early[key.split('/')[-1]]+=1
    assert early==dict(plain=8,refused=8),early
    assert sum(x['paid']for x in current.values())==8
    return dict(cases=len(base),grants=8,earlier=early,control=V['digest'](base),trial=V['digest'](current))
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if '--frozen'in sys.argv:frozen()
    if not sys.argv[1].startswith('--'):
        result=check(Path(sys.argv[1]))
        if '--release'in sys.argv:raise SystemExit('Release blocked by prohibited payments and edits.')
        print(json.dumps(result,sort_keys=True,indent=1))
