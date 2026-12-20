"""Verify every comparable result of the three full trials against the frozen v73 evidence."""
from pathlib import Path
from hashlib import sha256
import sys,json,collections
P=Path(__file__).parent.parent/'v73-plan'
read=lambda f:json.loads(f.read_bytes())
digest=lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
prior=lambda n:read(P/(n+'-Codex.json'))
def subset(a,b):
    if a==b:return
    assert isinstance(a,dict) and isinstance(b,dict),str((a,b))[:200]
    # The frozen study includes discarded alternatives, missing arms are checked separately.
    for k,v in a.items():subset(v,b[k])
def check(k,arm):
    get=lambda n:read(k/(n+'.json'))
    manifest=get('sources')['trials']
    source=manifest[arm]
    assert set((k/'ok').read_text().split())==set('bookbinding team woodwork recorded darkroom contacts gates histories supplies build dependencies stores'.split())
    assert (k/'history.log').read_text().splitlines()==['Completed '+n for n in ('matrix','preserve','replay','controls')]
    assert get('history/comparison')['selected']==arm
    for name in ('v73',arm):
        raw=(k/'arms'/(name+'.py')).read_bytes()
        assert len(raw)==manifest[name]['bytes']<900000 and sha256(raw).hexdigest()==manifest[name]['sha256']
    old=prior('sources')['trials']['bpqcsr']
    def norm(a):
        if isinstance(a,list):return [norm(v)for v in a]
        if isinstance(a,dict):return {norm(n):norm(v) for n,v in a.items()}
        return 'bpqcsr' if a==arm else old['sha256'] if a==source['sha256'] else a
    matched={}
    for n in ('stores','histories','bookbinding','supplies','contacts','dependencies','recorded','matrix','preserve','replay','controls'):
        v=get(('history/' if n in ('matrix','preserve','replay','controls')else '')+n)
        ref=prior(n)
        if n=='stores':
            assert len(v['shops'])==26 and all(arm in r for r in v['shops'].values()) and v['alternating'][arm]==739
        if n in ('contacts','bookbinding','histories'):
            assert set(v)==set(ref)and all(arm in r for r in v.values())
        if n=='supplies':assert arm in v
        if n=='dependencies':assert arm in v['confirmed'] and set(v)==set(ref)
        if n=='preserve':
            assert v['arms'][arm]['pin']==source
            v['arms'][arm]['pin']=old
        if n=='controls':
            trace=v['previous']
            rows={key:r['after']for key,r in trace['changes']['trace'].items()}
            assert len(rows)==96 and digest(rows)==trace['summary']['trace']['digest']
            offsets=collections.Counter()
            lines=(k/'arms'/(arm+'.py')).read_text().splitlines()
            original=(k/'arms/v73.py').read_text().splitlines()
            for row in rows.values():
                for change in row['raw']['changes']:
                    ln=change[0]
                    before=ln-(2 if 'u' in arm else 0)
                    assert 8675<=before<8936
                    assert lines[ln-1]==original[before-1]
                    change[0]=before
                    offsets[ln-before]+=1
            trace['summary']['trace']['digest']=digest(rows)
        if n in ('controls','recorded','matrix','preserve','replay'):assert norm(v)==ref,n
        else:subset(norm(v),ref)
        matched[n]=digest(norm(v))
    for label,programs in [('darkroom',[get('darkroom')['programs']]),('woodwork',list(get('woodwork')['programs'].values()))]:
        assert len(programs)==(1 if label=='darkroom' else 3)
        for group in programs:
            assert group[arm]['changes']=={}
            assert group[arm]==dict(group['v73'],changes={})
        matched[label]=digest([row[arm]for row in programs])
    assert get('woodwork')['interleaved'][arm]==get('woodwork')['interleaved']['v73']==[248,76]
    team=(k/'team.txt').read_text().splitlines()
    assert team[0].startswith('artifact '+source['sha256']+' ')and team[0].endswith('354 354')and team[-1]=='worst 0'
    assert all(x.endswith(' 0 0')for x in team[1:-1])
    g=get('gates')
    assert g==dict(prior('gates'),**source,team=[team[0],team[-1]])
    assert g['current_passed']==49 and not g['static_findings'] and g['independent_equal']
    b=get('build')
    assert b['artifact_sha256']==source['sha256']and b['source_bytes']==b['artifact_bytes']==source['bytes']
    assert all(b[t] for t in ('ok','agent_main','similarity_ok','size_ok'))and b['compared']>=119
    assert all(not b[t]for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
    return dict(source=source,normalized_results=matched,trace_offsets=offsets,current=49,historical=g['historical'],
                compared=b['compared'],team=team[0],worst=team[-1],live_release=False)
if __name__=='__main__':
    if not __debug__:raise SystemExit('require assertions')
    j=Path(sys.argv[1])
    report={a:check(j/s,a)for a,s in [('ux',''),('uz','check'),('k','safe')][:int(sys.argv[2]) if len(sys.argv)>2 else 3]}
    assert len({digest(t['normalized_results'])for t in report.values()})==1
    print(json.dumps(report,indent=1,sort_keys=True))
