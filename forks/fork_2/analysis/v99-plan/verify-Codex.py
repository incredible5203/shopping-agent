"""Recount decisions from individual observations and require equivalence of the controls."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v98-build'
U=runpy.run_path(str(J/'full-Codex.py'))
C,G,H,D,sha,read,pack,P=[U[k] for k in ('C','G','H','D','sha','read','pack','P')]
T=C['T']
choice='carry'
pin='c4ddbfdb924d19cc1cebcd6d3849eb3ec95219ed0f210c8263ab26975b653311'
def info(n):return read(J/(n+'-Codex.json'))
def data(n):
    f=J/(n+'-Codex.json.xz')
    assert sha(f.read_bytes())==info(n)['archive'],n
    return D['unpack'](f)
def sources():
    base=(A.parent/'agent_v98.py').read_bytes()
    meta={}
    for name,s in T['variants'](base).items():
        raw=s.encode()
        compile(raw,'trial.py','exec')
        assert len(raw)<900000
        meta[name]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
    assert meta==info('contrast')['programs']
    assert meta[choice]==dict(bytes=899824,sha256=pin,room=175)
    assert meta['base98']==T['I']['META']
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
    reports={}
    for name in ('contrast','challenge'):
        r=info(name)
        d=data(name)
        cases,b,delta=[d[k] for k in ('inputs','base','changes')]
        assert r['programs']=={a:meta[a]for a in delta}
        assert delta['scan']==delta['quote']and delta['joint']==delta['narrow']
        for arm,changes in delta.items():
            assert changes.keys()==cases.keys()==b.keys()
            stats=C['score'](cases,b,changes)
            if name=='challenge':stats={k:v for k,v in stats.items()if k.count('/')<=1}
            else:
                digest=sha(pack({n:rows|changes[n]for n,rows in b.items()}))
                assert set(r['orders'][arm].values())=={digest}
                if arm in ('base98','carry','joint','pair','narrow'):assert len(r['orders'][arm])==3
            assert stats==r['stats'][arm]
        for n,g in cases.items():
            assert g.keys()==b[n].keys()
            for k,c in g.items():pair(c,b[n][k],delta[choice][n].get(k,b[n][k]))
        reports[name]={k:v['all']for k,v in r['stats'].items()}
    assert reports['contrast']['rename']['changed']==0
    assert all(reports['contrast'][a]['new']==52 and reports['contrast'][a]['extra']==14 for a in ('coupled','sticky'))
    assert reports['challenge'][choice]['correct']==1104
    return reports
def screen(meta):
    v=read(B/'physical-Codex.json')
    category=runpy.run_path(str(A/'v96-plan/overlap-Codex.py'))['category']
    classes=Counter(info('residual')['classes'])
    total=Counter(v['primary'])
    bad={(n,k):g for n,k,g in data('residual')['failures']}
    assert len(bad)==1016
    raw=data('screen-carry')
    for arm in ('narrow','joint','carry'):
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
    assert total['n']==34640 and total['correct']==33832 and total['valid']==10656
    assert total['charges']==656 and total['forbidden']==144 and total['missed']==16
    assert totals['all']['lost']==0 and sum(classes.values())==34640
    return dict(primary=total,remaining=classes,changes=totals,panels=len(v['panels']),observations=sum(r['visits']for r in v['panels'].values()))
def full(meta):
    groups,base=U['setup']()
    out={}
    for a in ('joint','narrow','carry'):
        d=data('full-'+a)
        assert info('full-'+a)['program']==meta[a]
        s=U['summarize'](groups,base,d)
        assert s==info('full-'+a)['stats']
        for n,rows in d.items():
            for k,t in rows.items():pair(groups[n][k][1],base[n][k],t)
        out[a]=s
    assert out['carry']['chronological']['correct']==6672 and out['carry']['protected']['correct']==424
    assert out['joint']==out['narrow']
    old=D['unpack'](P/'interactions-Codex.json.xz')
    retained=info('retained-carry')
    assert retained['program']==meta[choice]and retained['probe']==read(B/'authority-Codex.json')['probe']
    assert retained['intervals']==dict(read(B/'interval-Codex.json'),program=pin)
    for n,obs in data('retained-carry').items():
        s=Counter()
        for k,c in old['inputs'][n].items():
            b=old['observed']['joint'].get(n,{}).get(k,old['observed']['base97'][n][k])
            t=obs.get(k,b)
            pair(c,b,t)
            s.update(C['X']['evaluate'](c,b,t))
        assert not s['effect'] and s==retained['stats'][n]
    return out
def study():
    m=sources()
    assert info('graph')['source']==m['base98']['sha256']==info('residual')['program']
    assert len(data('first'))==len(info('first')['pairs'])==35
    assert len(data('path'))==info('path')['examples']==114
    result=dict(selected=choice,program=m[choice],comparison=comparisons(m),stores=screen(m),full=full(m))
    result['evidence']={p.name:sha(p.read_bytes())for p in sorted(J.glob('*-Codex.*'))
        if p.suffix in ('.xz','.tsv','.json','.txt')and p.name not in ('verified-Codex.json','gates-Codex.json')}
    return result
if __name__=='__main__':
    r=study()
    f=J/'verified-Codex.json'
    if sys.argv[1:]==['--capture']:f.write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    assert read(f)==r
    print(r['program'],r['stores']['primary'],r['stores']['remaining'])
