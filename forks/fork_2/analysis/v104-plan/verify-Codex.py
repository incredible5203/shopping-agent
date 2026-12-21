"""Recount decisions from individual observations and require equivalence of the controls."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v103-build'
U=runpy.run_path(str(J/'full-Codex.py'))
C,G,H,D,sha,read,pack,P=[U[k] for k in ('C','G','H','D','sha','read','pack','P')]
T=runpy.run_path(str(J/'trials-Codex.py'))
choice='renew'
pin='ce55eda10602127b309431f36ff1ae01bd0748ca83d24e48568178d2cde869db'
def info(n):return read(J/(n+'-Codex.json'))
def data(n):
    f=J/(n+'-Codex.json.xz')
    assert sha(f.read_bytes())==info(n)['archive'],n
    return D['unpack'](f)
def sources(source):
    base=source.read_bytes()
    m1=T['variants'](base)
    m2=runpy.run_path(str(J/'refine-Codex.py'))['variants'](m1)
    m3=runpy.run_path(str(J/'renew-Codex.py'))['variants'](m2)
    meta={}
    for stem,arms in zip(('contrast','refined','renewed'),(m1,m2,m3)):
        part={}
        for name,s in arms.items():
            raw=s.encode()
            compile(raw,'trial.py','exec')
            assert len(raw)<900000
            part[name]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
            if name in meta:assert part[name]==meta[name]
        assert info(stem)['programs']==part
        meta.update(part)
    assert meta[choice]==dict(bytes=899759,sha256=pin,room=240)
    assert meta['base103']==T['I']['META']and len(meta)==29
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
        assert old['writes'][:len(r['writes'])]==r['writes'] and (not r['writes']or r['writes']==e['writes'])
    if 'allowed'in c:
        x,y=G['timing'](c,b)
        w,p=G['timing'](c,t)
        assert w<=x and p<=y
    if not G['errors'](c,b):assert old==r
def comparisons(meta):
    reports={}
    W=runpy.run_path(str(J/'contrast-Codex.py'))
    cases={n:{k:c for k,(m,c)in g.items()}for n,g in W['decks']().items()}
    assert sum(map(len,cases.values()))==1756
    base=None
    for stem,repeat in [('contrast',('base103','core','joined','target')),('refined',('base103','solid')),('renewed',('base103',choice))]:
        r,d=info(stem),data(stem)
        assert cases==d['inputs']
        if base is None:base=d['base']
        assert d['base']==base and d['changes'].keys()==r['programs'].keys()
        for arm,delta in d['changes'].items():
            assert delta.keys()==base.keys()==cases.keys()
            stats=C['score'](cases,base,delta)
            assert stats==r['stats'][arm]
            assert all(set(delta[n])<=set(g)==set(cases[n])for n,g in base.items())
            digest=sha(pack({n:rows|delta[n]for n,rows in base.items()}))
            assert set(r['orders'][arm].values())=={digest}
            assert len(r['orders'][arm])==(3 if arm in repeat else 1)
            reports[arm]=stats['all']
            if arm==choice:
                for n,g in cases.items():
                    for k,c in g.items():pair(c,base[n][k],delta[n].get(k,base[n][k]))
        print('Recounted',stem,flush=True)
    assert reports['rename']['changed']==0
    assert (reports['pause']['new'],reports['plan']['new'],reports['dispatch']['new'])==(51,42,42)
    assert reports[choice]['correct']==1604 and reports[choice]['gains']==256 and not reports[choice]['new']
    for name,arm in [('runtime','solid'),('cpu',choice)]:
        r=info(name)
        assert r['programs']=={a:meta[a]for a in ('base103',arm)}
        assert {(n,k)for n,k,*_ in r['paired_ns']}=={(n,k) for n,g in cases.items()for k in g}
        assert len(r['paired_ns'])==1756
        assert r['summary']==runpy.run_path(str(J/'runtime-Codex.py'))['summary'](r)
    return reports
def fees():
    old=D['unpack'](A/'v103-plan/shipping-Codex.json.xz')
    out={}
    for stem in ('shipping','proof','recheck'):
        d=data(stem)
        assert d['cases']==old['cases']and d['rows']['base103']==old['rows']['scoped']
        cases,base=d['cases'],d['rows']['base103']
        for arm,rows in d['rows'].items():
            assert rows.keys()==base.keys()==cases.keys()
            stats=C['score']({'fee':cases},{'fee':base},{'fee':rows})
            assert stats==info(stem)['stats'][arm]
            out[arm]=stats['all']
            if arm==choice:
                for k,c in cases.items():pair(c,base[k],rows[k])
    assert [out[k]['lost']for k in ('stop','target','refresh',choice)]==[16,32,48,0]
    assert out[choice]['correct']==480 and out[choice]['charges']==0 and out[choice]['valid']==240
    r,s=data('reprice'),data('revised')
    assert r['cases']==s['cases']and r['data']['base103']==s['data']['base103']
    score=runpy.run_path(str(J/'reprice-Codex.py'))['score']
    for name,d in [('reprice',r),('revised',s)]:
        assert score(d['cases'],d['data'])==info(name)['stats']
    assert sum(t['correct']for t in info('revised')['stats'][choice].values())==len(s['cases'])==240
    marks=runpy.run_path(str(J/'snapshot-Codex.py'))['score'](data('snapshot'))
    assert marks==info('snapshot')['stats']and sum(c['n']for c in marks.values())==384
    assert {k for k,v in marks.items()if v['changed']}=={'control','price'}
    return out
def screen(meta):
    v=read(B/'physical-Codex.json')
    category=runpy.run_path(str(A/'v96-plan/overlap-Codex.py'))['category']
    classes=Counter(info('residual')['classes'])
    total=Counter(v['primary'])
    bad={(n,k):g for n,k,g in data('residual')['failures']}
    assert len(bad)==112
    raw=data('screen-'+choice)
    assert raw.keys()=={'studio','nursery','boundary'}
    for other in ('target','solid'):
        assert info('screen-'+other)['program']==meta[other]
        assert set(data('screen-'+other))==set(raw)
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
    assert total['n']==34640 and total['correct']==34624 and total['valid']==10672
    assert total['charges']==0 and total['forbidden']==16 and total['missed']==0
    assert totals['all']['lost']==0 and sum(classes.values())==34640
    return dict(primary=total,remaining=classes,changes=totals,panels=len(v['panels']),observations=sum(r['visits']for r in v['panels'].values()))
def full(meta):
    groups,base=U['setup']()
    out={}
    for a in (choice,'solid'):
        d=data('full-'+a)
        assert info('full-'+a)['program']==meta[a]
        s=U['summarize'](groups,base,d)
        assert s==info('full-'+a)['stats']
        for n,rows in d.items():
            for k,t in rows.items():pair(groups[n][k][1],base[n][k],t)
        out[a]=s
    assert out[choice]['chronological']['correct']==8064 and out[choice]['protected']['correct']==552
    for n,t in out[choice].items():
        assert not any(t.get(k)for k in ('lost','new','contacts','extra','exhausted','local','increased_edits','increased_charges'))
    return out
def ledger():
    info1=info('ledger')
    rows=data('ledger')
    raw=(J/'cases-Codex.json.xz').read_bytes()
    assert sha(raw)==info1['cases']
    cases=json.loads(lzma.decompress(raw))
    bad=data('residual')['failures']
    assert len(bad)==len(rows)==len((J/'ledger-Codex.tsv').read_text().splitlines())-1==112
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
    m=sources(A.parent/'agent_v103.py')
    assert info('graph')['source']==m['base103']['sha256']==info('residual')['program']
    ledger()
    assert len(data('first'))==len(info('first')['pairs'])==len(data('residual')['examples'])==6
    assert len(data('path'))==info('path')['examples']>0
    for name,arm in [('legacy','solid'),('products',choice)]:
        assert info(name)['program']==m[arm]
        assert sum(t['stats']['total']for t in info(name)['panels'].values())==6040
        assert not any(data(name).values())
        for n,t in info(name)['panels'].items():
            assert t['control']==t['observed']==read(B/'survival-Codex.json')['panels'][n]['current']
    result=dict(selected=choice,program=m[choice],comparison=comparisons(m),shipping=fees(),stores=screen(m),full=full(m))
    lines=(J/'timing-Codex.tsv').read_text().splitlines()[1:]
    summary=Counter()
    for line in lines:
        n,k,script,issues,op,turn,w,p,allowed,hidden,left=line.split('\t')
        summary[n,op.split('/')[-1],turn]+=1
    assert summary=={('staged','cart','2'):2112,('adverse','cart','2'):144,('adverse','none',''):336,('recovery','none',''):48}
    result['evidence']={p.name:sha(p.read_bytes())for p in J.iterdir()
        if p.suffix in ('.xz','.tsv','.json','.txt')and p.name not in ('verified-Codex.json','gates-Codex.json')}
    return result
if __name__=='__main__':
    r=study()
    f=J/'verified-Codex.json'
    if sys.argv[1:]==['--capture']:f.write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    assert read(f)==r
    print(r['program'],r['stores']['primary'],r['stores']['remaining'])
