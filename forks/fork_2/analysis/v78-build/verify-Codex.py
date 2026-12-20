"""Audit the new and preserved results. Keep bad controls and validate every changed store action."""
from pathlib import Path
from hashlib import sha256
import sys,json,runpy,lzma
H=Path(__file__).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,P,git,read=map(G.get,('F','P','git','read'))
V=runpy.run_path(str(P/'verify-Codex.py'))
digest,diff=V['digest'],V['diff']
plan=read(P/'audit-Codex.json')
def pinned(r):
    assert r['ok'] and r['source_bytes']==r['artifact_bytes']==899883
    assert r['compared']>=125 and r['artifact_sha256']==G['PIN']
    assert r['similarity_ok']and not any(r[k]for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
def evaluate(data):
    result={}
    for name,count,edits,charges,valid in [('camp',464,24,32,64),('cart',40,10,12,4)]:
        a,b=[data[name][arm]for arm in ('v77','signal')]
        assert len(a)==len(b)==count
        d=diff(a,b)
        assert not(d['new']or d['losses']or d['more'])
        assert set(d['gains'])==set(d['actual_changes'])and len(d['gains'])==edits+charges
        n=0
        for k,r in a.items():
            t=b[k]
            x,y=r['public'],t['public']
            assert x['messages']==y['messages']and x['cost']==y['cost']and x['models']==y['models']
            if x==y:
                assert r['errors']==t['errors']
                continue
            assert not t['errors']and y['status']=='declined' and y['calls'][-1]=='end_without_buying'
            assert not(y['receipt']or y['attempts']or y['paid'])
            if 'unauthorized edit'in r['errors']:
                n+=1
                assert not y['writes']and y['cart']==r.get('initial',{})==t.get('initial',{})
                prior=x['calls'][:len(y['calls'])-1]
                rest=x['calls'][len(prior):-1]
                assert y['calls'][:-1]==prior and x['calls'][-1]==y['calls'][-1]
                assert [v for v in rest if v!='cart_show']==x['writes']and x['writes']
                assert y==dict(x,steps=x['steps']-len(rest),cart=y['cart'],calls=y['calls'],writes=[])
            else:
                assert 'unauthorized payment'in r['errors']and x['attempts']==1 and x['paid']>0
                assert x['calls'][:-1]==y['calls'][:-1]and x['calls'][-1].startswith('checkout ')
                assert y==dict(x,attempts=0,calls=y['calls'],paid=0,receipt={},status='declined')
        assert n==edits
        result[name]={}
        for arm,trial in data[name].items():
            record=result[name][arm]=V['score'](a,trial)
            assert record['totals'][1]==valid
        result[name]['fixed']=d['gains']
    return result
def fresh(q):
    data={name:{arm:read(q/f'{name}-{arm}.json')for arm in ('v77','signal')}for name in ('camp','cart')}
    scores=evaluate(data)
    compressed=lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),preset=4)
    (q/'holdouts-Codex.json.xz').write_bytes(compressed)
    return dict(sha256=sha256(compressed).hexdigest(),panels=scores)
def panels(q):
    data=V['unpack'](P/'outcomes-Codex.json.xz')
    assert V['evaluate'](data)==plan['scores']
    for name,modes in [('wood','v77 layout reuse signal'),('edits','v77 layout reuse signal'),
                       ('gift','v77 layout reuse signal'),('pottery','v77 signal chain all bare'),
                       ('slack','v77 signal chain')]:
        for arm in modes.split():
            assert read(V['path'](q,name,arm))==data[name]['v77']|data[name][arm],(name,arm)
    books=V['R']['books'](q)
    for arm,rows in books.items():assert rows==data['book']['v77']|data['book'][arm]
    for arm in ('v77','signal'):assert read(q/f'alternating-{arm}.json')==[248,76]
    extra=V['extra'](q,data,'signal')
    assert extra==plan['paired']['signal']
    inherited=V['V']['equal_archive'](q,'signal')
    assert inherited==plan['inherited']['signal']
    budget=V['unpack'](P/'questions-Codex.json.xz')
    for m in ['control','aqs']:assert read(q/f'quest-signal-{m}.json')==budget['control']|budget[m]
    tests=(q/'store.log').read_text()
    assert 'Ran 19 tests'in tests and '\nOK\n'in tests and 'solved 23 of 23 scenarios'in tests
    return dict(plan=G['PLAN'],control=G['T']['pin'],proposal=plan['sources']['signal'],reproduced=plan['records'],
        extra=extra,inherited=inherited,simulator=[19,23],release=False,holdouts=fresh(q))
def check(root):
    q=root/'work'
    raw=G['validate'](root)
    if '--installed'in sys.argv:assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    report=panels(q)
    if '--panels'in sys.argv:return report
    r=V['R']['check'](q,'signal')
    previous=plan['retained']['signal']
    assert all(r[k]==previous[k]for k in ('normalized_results','trace_offsets','current','historical','worst','team','source'))
    assert r['compared']>=previous['compared']
    installed=read(root/'development.json')
    pinned(installed)
    assert installed==dict(read(q/'retained-signal/build.json'),artifact=str(F/'dist/agent.py'))
    assert (q/'retained-signal/team.txt').read_bytes()==(root/'team.txt').read_bytes()
    report.update(retained=r,source=r['source'])
    return report
def frozen():
    r=read(F/'agent_v78.json')
    raw=(F/'agent_v78.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=G['PIN'])
    assert r['version']==78 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v78.json')
    pinned(gate)
    assert gate==read(H/'development-Codex.json')and r['gates']['compared']==gate['compared']
    report=read(H/'validation-Codex.json')
    assert report['source']==plan['sources']['signal']and report['inherited']==plan['inherited']['signal']
    assert report['reproduced']==plan['records'] and report['release']is False
    file=H/'holdouts-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==report['holdouts']['sha256']
    assert evaluate(V['unpack'](file))==report['holdouts']['panels']
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if '--frozen'in sys.argv:frozen()
    elif '--fresh'in sys.argv:print(json.dumps(fresh(Path(sys.argv[1])/'work'),sort_keys=True,indent=1))
    else:print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=1))
