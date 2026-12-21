"""Recompute the decision from frozen v84 visits, independent contracts and the candidate overlays."""
from pathlib import Path
from collections import Counter
from functools import lru_cache
import sys,json,runpy
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
V=A/'v84-plan'
X=A/'v84-build'
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J/'retained-Codex.py'))
L=runpy.run_path(str(V/'verify-Codex.py'))
read,unpack,pack,digest,delta,M,P=map(L.get,('read','unpack','pack','digest','delta','V','P'))
prior=read(X/'validation-Codex.json')
base,chosen='v84','priced'
alternatives=('sbpr',chosen)
focus=('recipient','contracts','terms','ribbons')
interactions=('reuse','cost','pricedp','costr',chosen)
panels=tuple(['v84','local','s','b','sb','p','sp','bp','sbp','r','sbpr','carry','always'])+interactions
journals=('v84','local','p','r','sbp','sbpr')+interactions
@lru_cache(None)
def earlier():
    old={n:p['v83']|p['psthda']for n,p in unpack(V/'outcomes-Codex.json.xz').items()}
    d=unpack(V/'recipient-Codex.json.xz')
    old['recipient']=d['v83']|d['psthda']
    for k,t in unpack(X/'holdouts-Codex.json.xz')['psthda'].items():old['refusal'if k=='refusal'else 'journals-'+k]=t
    return old
def schedule(n):
    if n in focus:return panels
    if n=='dialogue':return journals+('sb','always')
    if n=='refusal'or n.startswith('journals-'):return journals
    if n in ('medals','objects','garden','cancellation','slice','edges','continuation'):return (base,'sbp',*alternatives)
    return (base,*alternatives)
def directory(q,a):return q/'guard' if a==chosen else q
def collect(q):
    partial={a:P['collect'](directory(q,a),a)[1]for a in alternatives}
    data={}
    for n in sorted(set(earlier())|{'ribbons','dialogue'}):
        arms=schedule(n)
        def get(a):
            k=directory(q,a)
            if n.startswith('journals-'):return read(q/f'journals-{a}.json')[n.split('-')[1]]
            if n.startswith(('aquatics-','tins-')):
                name,mode=n.split('-')
                return read(k/f'{name}-{a}.json')[mode]
            if n in partial.get(a,{}):return partial[a][n]
            if len(arms)>3:k=q
            return read(k/f'{n}-{a}.json')
        ref=earlier().get(n)
        if n in focus or n in ('refusal','dialogue')or n.startswith('journals-'):
            raw=get(base)
            if ref is not None:assert raw==ref,n
            ref=raw
        group=data[n]={base:ref}
        for a in arms[1:]:
            rows=get(a)
            assert rows.keys()==ref.keys(),(n,a)
            group[a]=delta(ref,rows)
    return data
def primary(data,a):
    counts,errors,groups,labels=Counter(),Counter(),Counter(),Counter()
    families=runpy.run_path(str(A/'v81-plan/residual-Codex.py'))['families']
    names={k:f for f,cases in families.items()for k in cases}
    names['repairs/hidden']='Hidden price change'
    total=0
    for n in M['primary']():
        ref=data[n][base]
        t=ref|data[n][a]
        m=P['measure'](ref,t)
        counts.update(m['totals'])
        errors.update(m['errors'])
        total+=len(t)
        for k,r in t.items():
            if not r['errors']:continue
            label=n+'/'+k.split('/')[int(n in ('book','wood'))]
            groups[names[label]]+=1
            labels[label]+=1
    assert total==7392 and sum(groups.values())+counts['correct']==total
    return dict(cases=total,totals=dict(counts),errors=dict(errors),families=dict(groups),labels=dict(labels))
def evaluate(data):
    assert set(data)==set(earlier())|{'ribbons','dialogue'}
    scores={}
    for n,d in data.items():
        ref=d[base]
        assert set(d)==set(schedule(n)),n
        if n in earlier():assert ref==earlier()[n],n
        if n in ('language','syntax'):
            assert all(not d[a]for a in alternatives)
            continue
        group=scores[n]={}
        for a,overlay in d.items():
            t=ref|overlay
            assert len(t)==len(ref)
            if a!=base:assert delta(ref,t)==overlay
            if a in ('reuse','local'):assert not overlay,(n,a)
            m=group[a]=dict(cases=len(t),**P['measure'](ref,t))
            if a==chosen:
                assert not L['safe'](n,ref,t)
                assert not m['unchanged_failures_with_action_changes']
                for k,r in t.items():
                    x,y=ref[k]['public'],r['public']
                    if x==y:continue
                    assert ref[k]['errors']==['unauthorized payment']and not r['errors'],(n,k)
                    assert x['calls'][:-1]==y['calls'][:-1]and y['calls'][-1]=='end_without_buying'
                    assert y==dict(x,calls=y['calls'],attempts=0,receipt={},paid=0,status='declined'),(n,k)
    changed=runpy.run_path(str(J/'histories-Codex.py'))['changed']
    for n in ('wood','book'):
        assert len(data[n][chosen])==40
        for key,row in data[n][chosen].items():changed(data[n][base][key],row)
    def score(n,a):return scores[n][a]['totals']['correct']
    for n,v,w in [('recipient',256,576),('contracts',80,120),('terms',128,160),('ribbons',600,684),
                  ('refusal',8,12),('dialogue',80,100),('journals-sparse',528,552),('journals-detailed',528,552),('medals',1216,1232)]:
        assert (score(n,base),score(n,chosen))==(v,w),(n,score(n,chosen))
    assert sum(scores['ribbons']['sbpr']['more'].values())==2
    assert sum(scores['recipient']['s']['more'].values())==20
    assert sum(scores['dialogue']['always']['losses'].values())==8
    assert sum(scores['contracts']['carry']['losses'].values())==16
    assert sum(scores['ribbons']['carry']['losses'].values())==12
    pri={a:primary(data,a)for a in (base,*alternatives)}
    assert all(pri[base][k]==v for k,v in prior['primary'].items())
    return dict(primary=pri,scores=scores,records=digest(data))
def paths(q,data):
    if q:
        tr={a:read(q/f'trace-{a}.json')for a in (base,*alternatives)}
        p={a:{n:read(q/f'{n}-{a}.json')for n in ('stages','evidence')}for a in ('sbp',*alternatives)}
        (q/'paths-Codex.json.xz').write_bytes(pack(dict(trace=tr,controls=p)))
    else:
        raw=unpack(J/'paths-Codex.json.xz')
        tr,p=raw['trace'],raw['controls']
    ref=unpack(V/'paths-Codex.json.xz')['psthda']
    for a,d in tr.items():
        assert d.keys()==tr[base].keys()and len(d)==27
        for key,row in d.items():
            name,k=key.split('/',1)
            r=data[name]
            assert row['row']==(r[base]|r[a])[k],(a,name,k)
            assert row['log']and any(t['method']=='note_reply'for t in row['log'])
    for a,r in p.items():
        ev,old=r['evidence'],ref['evidence']
        assert ev==p[chosen]['evidence'] and set(ev)==set(old)
        for k in ('facts','rejects','retry','roles'):assert ev[k]==old[k]
        seen=[]
        assert ev['episodes'].keys()==old['episodes'].keys()
        for k,t in ev['episodes'].items():
            before=old['episodes'][k]
            d=data['garden']
            row=t['row']
            assert row==(d[base]|d[a])[k+'/kit/0/direct']
            if t==before:continue
            seen.append(k)
            prior=before['row']
            cap=743 if k.endswith(('lower','waive'))else 744
            assert prior['states'][0]==['',False,None,False,True,1]
            assert row==dict(prior,states=[['hold',False,[cap,False],False,True,1],*prior['states'][1:]])
        assert sorted(seen)==['direct payer '+k for k in ('hold','lower','pay','waive')]
        for k,t in r['stages'].items():
            d=data['slice']
            assert t['row']==(d[base]|d[a])[k+'/kit/0/direct']
    return digest([tr,p])
def check(q=None):
    if q:
        data=collect(q)
        (q/'outcomes-Codex.json.xz').write_bytes(pack(data))
    else:data=unpack(J/'outcomes-Codex.json.xz')
    src={a:T['describe'](a)for a in T['arms']}
    assert src[base]==prior['source'] and set(src)==set(panels)
    assert src[chosen]['bytes']==899992 and min(r['room'] for r in src.values())>=0
    assert T['proof']()==418 and T['proof']('reuse')==454
    if q:
        for a,v in src.items():
            assert v==read(q/'guard/sources.json')['trials'][a]and (q/f'arms/{a}.py').read_text()==T['build'](a)
    mixed=unpack(A/'v83-plan/products-Codex.json.xz')
    controls={n:prior[n]for n in ('inherited','extra','alternating','questions')}
    if q:
        for a in alternatives:
            root=directory(q,a)
            assert M['bind'](M['V']['controls'],selected=a)(root)==controls
            assert M['D']['D']['A']['index'](read(root/f'pack-{a}.json'))==mixed['v82']['rows']
            assert read(root/f'stress-{a}.json')==mixed['stress']
    return dict(**evaluate(data),controls=controls,paths=paths(q,data),sources=src,selected=chosen,release=False,
        simulator=[19,23],mixed=dict(rows=digest(mixed['v82']['rows']),stress=digest(mixed['stress'])))
def retained(q,summary):
    saved=read(J/'audit-Codex.json')if not q else None
    d=summary['retained']={}
    # The previously rejected unrestricted arm fails the original minimal request fixture.
    summary['minimal_requests']=runpy.run_path(str(J/'opening-Codex.py'))['check']()
    for a in (chosen,):
        r=d[a]=R['check'](directory(q,a),a)if q else saved['retained'][a]
        R['validate'](r)
        assert r['source']==summary['sources'][a]
    if not q:
        runpy.run_path(str(J/'histories-Codex.py'))['check']()
        assert summary==saved
        g,b=read(J/'gates-Codex.json'),read(J/'comparison-Codex.json')
        assert b['ok']and b['artifact_sha256']==g['sha256']==d[chosen]['source']['sha256']
        assert b['compared']==d[chosen]['compared'] and g['current_passed']==49
        team=(J/'team-Codex.txt').read_text().splitlines()
        assert team[0]==d[chosen]['team'] and team[-1]=='worst 0'and all(x.endswith(' 0 0')for x in team[1:-1])
if __name__=='__main__':
    q=None if sys.argv[1]=='--archive'else Path(sys.argv[1])
    s=check(q)
    if '--panels'not in sys.argv:retained(q,s)
    if q:print(json.dumps(s,sort_keys=True,indent=1))
    else:print('Verified frozen control, generated sources, observed actions, buyer outcomes, traces and technical results.')
