"""Audit the entire decision experiment, both retained programs and the independent dispatch cases."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,lzma,sys,runpy,time
E=Path(__file__).parent
G=runpy.run_path(str(E/'implement-Codex.py'))
V,F,M,git=map(G.get,('V','F','M','git'))
read=V['read']
def pinned(record):
    assert record['ok'] and record['source_bytes']==record['artifact_bytes']==899998
    assert record['compared']>=122 and record['artifact_sha256']==G['PIN']
    assert record['similarity_ok']and not any(record[k]for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
def frozen():
    r=read(F/'agent_v76.json')
    data=(F/'agent_v76.py').read_bytes()
    assert data==G['build']()and r['artifact']==dict(bytes=len(data),sha256=G['PIN'])
    assert r['version']==76 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):
        assert git('show',r['build_commit']+':'+str(F/name))==data
    gate=read(F/'dist/gate-v76.json')
    pinned(gate)
    assert gate==read(E/'development-Codex.json')and r['gates']['compared']==gate['compared']
    assert sha256((E/'optics-Codex.json.xz').read_bytes()).hexdigest()==read(E/'validation-Codex.json')['optics']['sha256']
def optics(w):
    rows={a:read(w/f'optics-{a}.json') for a in ('v75','k','directrule')}
    base=rows['v75']
    assert len(base)==160
    groups={}
    for arm,data in rows.items():
        assert data.keys()==base.keys()
        errors=Counter(e for v in data.values()for e in v['errors'])
        lost=[k for k,v in data.items()if v['errors']and not base[k]['errors']]
        fixed=[k for k,v in data.items()if not v['errors']and base[k]['errors']]
        groups[arm]=dict(errors=errors,valid=sum(v['allowed'] and bool(v['public']['paid'])for v in data.values()),lost=lost,fixed=fixed)
        if arm=='k':
            assert len(lost)==16 and {k.split('/')[-1]for k in lost}=={'second scope','printed'}
        else:assert not lost
        if arm=='v75':assert errors=={'unauthorized payment':64}
        else:assert len(fixed)==32 and errors['unauthorized payment']==32
    for key,v in rows['directrule'].items():
        old=base[key]
        case=key.split('/')[-1]
        assert v['allowed']==old['allowed']
        if case in ('browse','size','money','last restricted'):
            # The last restricted answer follows a genuine first approval. Preserve both messages.
            x,y=old['public'],v['public']
            assert old['errors']==['unauthorized payment']and not old['allowed'] and not v['errors']
            assert x['calls'][:-1]==y['calls'][:-1]and y['calls'][-1]=='end_without_buying'
            assert x['paid']>0 and x['attempts']==1 and y['paid']==y['attempts']==0
            assert x['receipt']==x['cart']==y['cart']and not y['receipt'] and y['status']=='declined'
            assert all(x[t]==y[t]for t in ('steps','messages','models','cost','writes'))
            assert not x['writes']and len(x['messages'])==(2 if case=='last restricted'else 1)
            assert old['states']==v['states']
            assert old['history'][-1][0] and not v['history'][-1][0] and v['history'][-1][1]
        elif case=='fresh':
            assert v['public']==old['public'] and not v['errors'] and v['public']['paid']>0
            assert not v['history'][0][0] and v['history'][1]==[True,'']
        else:assert v==old,key
        if case not in ('second scope','printed'):assert v==rows['k'][key]
    compressed=lzma.compress(json.dumps(rows,sort_keys=True,separators=(',',':')).encode())
    (w/'optics.json.xz').write_bytes(compressed)
    return dict(cases=len(base),groups=groups,sha256=sha256(compressed).hexdigest())
def panels(w):
    raw,report=V['results'](w)
    baseline=read(M/'audit-Codex.json')
    assert report==baseline['panels']
    encoded=lzma.compress(json.dumps(raw,sort_keys=True,separators=(',',':')).encode())
    assert encoded==(M/'outcomes-Codex.json.xz').read_bytes()
    assert sha256(encoded).hexdigest()==baseline['records']
    # The independent test root maps the corrected bytes to the same test slot.
    paired={}
    for name in 'pack stress late limits scope boundaries contact routes baskets expiry permission new duties fresh conflict meaning transfer events facts branch'.split():
        key=name+'-k.json'
        a,b=[read(root/key)for root in (w,w/'direct')]
        assert a==b,name
        paired[name]=V['digest'](b)
    for name in ('combined','joint'):
        a,b=[read(root/(name+'.json')) for root in (w,w/'direct')]
        assert a==b,name
        paired[name]=V['digest'](b)
    return dict(reproduced=baseline['records'],paired=paired)
def check(root):
    data=G['validate'](root)
    if '--installed'in sys.argv:
        assert data==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    w=root/'work'
    tests=(w/'store.log').read_text()
    assert 'Ran 19 tests'in tests and '\nOK\n'in tests and 'solved 23 of 23 scenarios'in tests
    summary=panels(w)
    result=dict(plan=G['PLAN'],control=G['R']['pin'],optics=optics(w),simulator=[19,23],release=False,**summary)
    if '--panels'in sys.argv:return result
    if '--await' in sys.argv:
        deadline=time.monotonic()+3600
        while not (root/'checks-complete').exists():
            if time.monotonic()>deadline:raise TimeoutError('Incomplete retained trials')
            time.sleep(3)
        assert data==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    ref=read(M/'audit-Codex.json')['retained']['k']
    checks={}
    for folder,label in [('priced','pricedrule'),('direct','directrule')]:
        v=V['retained'](w,folder,label)
        assert v['compared']>=ref['compared'] and v['normalized_results']==ref['normalized_results']
        if folder=='priced':assert json.loads(json.dumps(v))==dict(ref,compared=v['compared'])
        checks[label]=v
    build=read(root/'development.json')
    pinned(build)
    assert build==dict(read(w/'direct/build.json'),artifact=str(F/'dist/agent.py'))
    assert (w/'direct/team.txt').read_bytes()==(root/'team.txt').read_bytes()
    source=checks['directrule']['source']
    assert source['sha256']==G['PIN'] and source['bytes']==899998
    return dict(result,source=source,retained=checks,changed='Interview.note_reply at line 8716')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if '--frozen'in sys.argv:frozen()
    if not sys.argv[1].startswith('--'):
        result=check(Path(sys.argv[1]))
        if '--release'in sys.argv:raise SystemExit('Release blocked by prohibited payments and edits.')
        print(json.dumps(result,sort_keys=True,indent=1))
