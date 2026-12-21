"""Recount decisions from individual observations and require equivalence of the controls."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v99-build'
U=runpy.run_path(str(J/'full-Codex.py'))
C,G,H,D,sha,read,pack,P=[U[k] for k in ('C','G','H','D','sha','read','pack','P')]
T=runpy.run_path(str(J/'trials-Codex.py'))
choice='reply'
pin='ba07566ddf0710dd1c822b2cbefe08a9c43f93628ab566804267935ea372442e'
def info(n):return read(J/(n+'-Codex.json'))
def data(n):
    f=J/(n+'-Codex.json.xz')
    assert sha(f.read_bytes())==info(n)['archive'],n
    return D['unpack'](f)
def sources():
    base=(A.parent/'agent_v99.py').read_bytes()
    meta={}
    for name,s in T['variants'](base).items():
        raw=s.encode()
        compile(raw,'trial.py','exec')
        assert len(raw)<900000
        meta[name]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
    assert meta==info('contrast')['programs']
    assert meta[choice]==dict(bytes=899658,sha256=pin,room=341)
    assert meta['base99']==T['I']['META']
    return meta
def pair(c,b,t):
    e=c['expected']
    old,r=b['result'],t['result']
    assert G['errors'](c,t)<=G['errors'](c,b)
    assert t['contacts']==b['contacts'] and len(t['actions'])<=len(b['actions'])<=c['limit']
    assert t['effort']['requests']<=b['effort']['requests']
    if old['end']:assert r['end']
    if r['paid']!=old['paid'] and r['paid']:
        assert not G['errors'](c,t) and r['paid']==e['paid']
    if old['writes']!=r['writes']:
        assert not r['writes'] or r['writes']==e['writes']
    if 'allowed'in c:
        x,y=G['timing'](c,b)
        w,p=G['timing'](c,t)
        assert w<=x and p<=y
    if not G['errors'](c,b):assert old==r
def comparisons(meta):
    r,d=info('contrast'),data('contrast')
    w=runpy.run_path(str(J/'contrast-Codex.py'))
    w['prior'](d)
    cases,b,delta=[d[k]for k in ('inputs','base','changes')]
    assert r['programs']==meta and set(delta)==set(meta)
    for arm,changes in delta.items():
        assert changes.keys()==cases.keys()==b.keys()
        stats=C['score'](cases,b,changes)
        digest=sha(pack({n:rows|changes[n]for n,rows in b.items()}))
        assert set(r['orders'][arm].values())=={digest}
        if arm in ('base99','reply','joint'):assert len(r['orders'][arm])==3
        assert stats==r['stats'][arm]
    for n,g in cases.items():
        assert g.keys()==b[n].keys()
        for k,c in g.items():
            for a in ('price','neutral','opening','pair','reply'):
                pair(c,b[n][k],delta[a][n].get(k,b[n][k]))
    reports={k:v['all']for k,v in r['stats'].items()}
    assert reports['rename']['changed']==0 and reports['sticky']['new']==20 and reports['wide']['lost']==17
    assert reports[choice]['correct']==1198 and reports[choice]['gains']==157
    d=data('shipping')
    for a,rows in d['rows'].items():
        check=C['score']({'fee':d['cases']},{'fee':d['rows']['base99']},{'fee':rows})
        assert info('shipping')['stats'][a]==check
    assert d['rows']['reply']==d['rows']['base99']
    assert info('shipping')['stats']['joint']['fee/conditional-free']['lost']==48
    d=data('follow')
    assert d['rows']['reply']==d['rows']['base99']
    t=runpy.run_path(str(B/'caption-Codex.py'))['T']
    original=runpy.run_path(str(B/'continuation-Codex.py'))['cases']()
    assert json.loads(pack(original))==d['inputs']
    for a,rows in d['rows'].items():
        assert info('follow')['stats'][a]==t['assess'](original,d['rows']['v98'],rows)
    stress=D['unpack'](B/'stress-Codex.json.xz')['aligned']
    cases=D['unpack'](A/'v90-plan/caption-stress-Codex.json.xz')['cases']
    assert info('wording')==dict(program=meta[choice],inputs=sha(pack(cases)),observed=sha(pack(stress)),stats=t['assess'](cases,stress,stress)['total'])
    h=data('headroom')
    assert h['reply']==h['base99']
    cs=t['contracts']()
    for a,z in h.items():assert t['assess'](cs,h['v98'],z)==info('headroom')['stats'][a]
    retry=info('retry')
    assert all(meta[a]==v for a,v in retry['programs'].items())
    for k,item in data('retry').items():
        assert dict(item['before'],attempts=item['observed']['attempts'])==item['observed']
        assert len(item['repeat'])==20 and retry['visits'][k]==item['repeat']
    return reports
def screen(meta):
    v=read(B/'physical-Codex.json')
    category=runpy.run_path(str(A/'v96-plan/overlap-Codex.py'))['category']
    classes=Counter(info('residual')['classes'])
    total=Counter(v['primary'])
    bad={(n,k):g for n,k,g in data('residual')['failures']}
    assert len(bad)==808
    raw=data('screen-reply')
    for arm in (choice,):
        report=info('screen-'+arm)
        assert report['program']==meta[arm] and data('screen-'+arm)==raw
        assert report['results'].keys()==v['panels'].keys()
        for n,t in report['results'].items():
            f=v['panels'][n]
            assert t['n']==f['visits']and t['baseline']==f['observed']
            assert (t['observed']!=t['baseline'])==(n in raw)
    totals={}
    for n,rows in raw.items():
        assert n in D['panels']
        for k,(c,b,t)in rows.items():
            pair(c,b,t)
            x,y=[category(c,r)for r in (b,t)]
            assert x==bad.get((n,k),'correct')
            classes[x]-=1
            classes[y]+=1
            delta=Counter(n=1,gains=int(x!='correct'and y=='correct'),lost=int(y!='correct'and x=='correct'))
            for sign,row,group in ((-1,b,x),(1,t,y)):
                a,e=row['result'],c['expected']
                r=dict(correct=group=='correct',valid=bool(a['paid']and group=='correct'),charges=bool(a['paid']and not e['paid']),
                       forbidden=bool(a['writes']and not e['writes']),missed=bool(e['paid']and not a['paid']),unfinished=not a['end'],
                       attempts=len(row['attempts']),steps=len(row['actions']),reads=row['effort']['reads'],writes=len(a['writes']))
                for key,value in r.items():
                    delta[key]+=sign*value
                    if key in total:total[key]+=sign*value
            for key in ('all',n,n+'/'+c['script'],'route/'+c['route'],'items/'+str(len(c['target']))):
                totals.setdefault(key,Counter()).update(delta)
    assert total['n']==34640 and total['correct']==33976 and total['valid']==10656
    assert total['charges']==608 and total['forbidden']==48 and total['missed']==16
    assert totals['all']['lost']==0 and sum(classes.values())==34640
    return dict(primary=total,remaining=classes,changes=totals,panels=len(v['panels']),observations=sum(r['visits']for r in v['panels'].values()))
def full(meta):
    groups,base=U['setup']()
    out={}
    for a in (choice,):
        d=data('full-'+a)
        assert info('full-'+a)['program']==meta[a]
        s=U['summarize'](groups,base,d)
        assert s==info('full-'+a)['stats']
        for n,rows in d.items():
            for k,t in rows.items():pair(groups[n][k][1],base[n][k],t)
        out[a]=s
    assert out[choice]['chronological']['correct']==7104 and out[choice]['protected']['correct']==520
    updates=D['unpack'](A/'v99-plan/retained-carry-Codex.json.xz')
    old=D['unpack'](P/'interactions-Codex.json.xz')
    retained=info('retained-reply')
    assert retained['program']==meta[choice]and retained['probe']==read(B/'authority-Codex.json')['probe']
    assert retained['intervals']==dict(read(B/'interval-Codex.json'),program=pin)
    for n,obs in data('retained-reply').items():
        s=Counter()
        for k,c in old['inputs'][n].items():
            b=old['observed']['joint'].get(n,{}).get(k,old['observed']['base97'][n][k])
            b=updates[n].get(k,b)
            t=obs.get(k,b)
            pair(c,b,t)
            s.update(C['X']['evaluate'](c,b,t))
        assert not s['lost'] and not s['new'] and s==retained['stats'][n]
    return out
def ledger():
    info1=info('ledger')
    rows=data('ledger')
    raw=(J/'cases-Codex.json.xz').read_bytes()
    assert sha(raw)==info1['cases']
    cases=json.loads(lzma.decompress(raw))
    bad=data('residual')['failures']
    assert len(bad)==len(rows)==len((J/'ledger-Codex.tsv').read_text().splitlines())-1==808
    assert sum(len(t['log'])for t in rows.values())==info1['calls']
    assert runpy.run_path(str(J/'ledger-Codex.py'))['count'](rows)==info1['visits_by_function']
    groups=Counter()
    for n,k,why in bad:
        c,r=cases[n][k]
        rec=rows[n+'/'+k]
        assert rec['group']==why and rec['observed']==sha(pack(r))
        assert rec['log']and len(r['actions'])<=c['limit']
        assert all(j<e['end']<=len(rec['log'])and e['to']>=e['at']for j,e in enumerate(rec['log']))
        groups[why]+=1
    assert groups=={k:v for k,v in info('residual')['classes'].items()if k!='correct'}
def study():
    ledger()
    print('Verified 808 instrumented visits',flush=True)
    m=sources()
    assert info('graph')['source']==m['base99']['sha256']==info('residual')['program']
    assert len(data('first'))==len(info('first')['pairs'])==len(data('residual')['examples'])
    assert len(data('path'))==info('path')['examples']==128
    comp=comparisons(m)
    print('Verified isolated and coupled trials',flush=True)
    stores=screen(m)
    print('Verified shop matrix',flush=True)
    entire=full(m)
    print('Verified chronological and protected controls',flush=True)
    routes=runpy.run_path(str(J/'routes-Codex.py'))
    assert routes['report']((J/'routes-Codex.json.xz').read_bytes(),info('first'))==info('routes')
    result=dict(selected=choice,program=m[choice],comparison=comp,stores=stores,full=entire)
    result['evidence']={p.name:sha(p.read_bytes())for p in sorted(J.glob('*-Codex.*'))
        if p.suffix in ('.xz','.tsv','.json','.txt')and p.name not in ('verified-Codex.json','gates-Codex.json')}
    return result
if __name__=='__main__':
    r=study()
    f=J/'verified-Codex.json'
    if sys.argv[1:]==['--capture']:f.write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    assert read(f)==r
    print(r['program'],r['stores']['primary'],r['stores']['remaining'])
