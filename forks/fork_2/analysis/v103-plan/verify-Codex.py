"""Recount decisions from individual observations and require equivalence of the controls."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
B=A/'v102-build'
U=runpy.run_path(str(J/'full-Codex.py'))
C,G,H,D,sha,read,pack,P=[U[k] for k in ('C','G','H','D','sha','read','pack','P')]
T=runpy.run_path(str(J/'trials-Codex.py'))
choice='scoped'
pin='84ec3c63fffe21fa7c0d53134e0b56d2d48e41fb2948c246c3425b963f5c4b47'
def info(n):return read(J/(n+'-Codex.json'))
def data(n):
    f=J/(n+'-Codex.json.xz')
    assert sha(f.read_bytes())==info(n)['archive'],n
    return D['unpack'](f)
def sources():
    base=(A.parent/'agent_v102.py').read_bytes()
    meta={}
    for name,s in T['variants'](base).items():
        raw=s.encode()
        compile(raw,'trial.py','exec')
        assert len(raw)<900000
        meta[name]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
    assert meta==info('contrast')['programs']
    assert meta[choice]==dict(bytes=898869,sha256=pin,room=1130)
    assert meta['base102']==T['I']['META']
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
    assert {n:{k:c for k,(m,c)in g.items()}for n,g in w['decks']().items()}==d['inputs']
    cases,b,delta=[d[k]for k in ('inputs','base','changes')]
    assert r['programs']==meta and set(delta)==set(meta)
    for arm,changes in delta.items():
        assert changes.keys()==cases.keys()==b.keys()
        stats=C['score'](cases,b,changes)
        digest=sha(pack({n:rows|changes[n]for n,rows in b.items()}))
        assert set(r['orders'][arm].values())=={digest}
        if arm in ('base102','core','combined','wide',choice):assert len(r['orders'][arm])==3
        assert stats==r['stats'][arm]
    for n,g in cases.items():
        assert g.keys()==b[n].keys()
        for k,c in g.items():
            pair(c,b[n][k],delta[choice][n].get(k,b[n][k]))
    reports={k:v['all']for k,v in r['stats'].items()}
    assert reports['rename']['changed']==0 and reports['pause']['new']==41 and reports['defer']['new']==35
    assert reports['units']['lost']==reports['combined']['lost']==reports['wide']['lost']==2
    assert reports[choice]['correct']==1868 and reports[choice]['gains']==239 and not reports[choice]['new']
    assert info('follow')['program']==meta[choice] and not info('follow')['stats']['adverse']
    assert info('follow')['total']==528 and len(data('follow'))==info('follow')['changed']
    prior=A/'v102-plan'
    rerun=runpy.run_path(str(prior/'separate-Codex.py'))
    orig=D['unpack'](prior/'separate-Codex.json.xz')
    assert orig['cases']==cases['withdrawal'] and orig['combined']==b['withdrawal']
    obs=b['withdrawal']|delta[choice]['withdrawal']
    table=rerun['summarize'](dict(cases=orig['cases'],base101=orig['combined'],combined=obs))
    assert [table['all'][k] for k in ('n','control','trial','new','lost','extra')]==[480,320,480,0,0,0]
    for k,c in orig['cases'].items():
        assert all(obs[k]['result'][f]==c['expected'][f] for f in ('cart','paid','receipt','end','writes','checkouts'))
    legacy=info('legacy')
    assert legacy['program']==meta[choice]and sum(t['stats']['total']for t in legacy['panels'].values())==6040
    delta=data('legacy')
    for n,r in legacy['panels'].items():
        assert len(delta[n])==r['stats']['changed']and not(r['stats']['new']or r['stats']['lost'])
        assert r['control']==read(B/'survival-Codex.json')['panels'][n]['current']
    fee=data('shipping')
    guard=fee['rows']['base102']
    assert guard==fee['rows'][choice]
    for arm,rows in fee['rows'].items():
        scores=C['score']({'fee':fee['cases']},{'fee':guard},{'fee':rows})
        assert scores==info('shipping')['stats'][arm]
        if arm in ('wide','shipping'):assert scores['fee/conditional-free']['lost']==16
    timing=info('runtime')
    assert timing['summary']==runpy.run_path(str(J/'runtime-Codex.py'))['summary'](timing)
    assert timing['programs']=={a:meta[a]for a in ('base102',choice)}
    assert {(n,k)for n,k,*_ in timing['paired_ns']}=={(n,k)for n,g in cases.items()for k in g}
    ancillary=info('preserved')
    assert ancillary['program']==meta[choice]
    assert set(ancillary['reports'])=={'wording','headroom','shipping','retained'}
    for n,h in ancillary['reports'].items():
        orig=read(A/'v100-plan'/(n+('-reply'if n=='retained'else '')+'-Codex.json'))
        if 'program'in orig:orig['program']=meta[choice]
        if 'intervals'in orig:orig['intervals']['program']=pin
        assert sha((json.dumps(orig,indent=1,sort_keys=True)+'\n').encode())==h
    return reports
def screen(meta):
    v=read(B/'physical-Codex.json')
    category=runpy.run_path(str(A/'v96-plan/overlap-Codex.py'))['category']
    classes=Counter(info('residual')['classes'])
    total=Counter(v['primary'])
    bad={(n,k):g for n,k,g in data('residual')['failures']}
    assert len(bad)==280
    rejected=data('screen-combined')
    assert info('screen-combined')['program']==meta['combined']
    losses=[(n,k) for n,g in rejected.items() for k,(c,b,r) in g.items()
        if not G['errors'](c,b) and G['errors'](c,r)]
    assert len(losses)==8 and all(n=='tape'and k.startswith('no-opening-lock/')for n,k in losses)
    raw=data('screen-'+choice)
    assert all(not G['errors'](raw[n][k][0],raw[n][k][2])for n,k in losses if k in raw.get(n,{}))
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
    assert total['n']==34640 and total['correct']==34528 and total['valid']==10672
    assert total['charges']==72 and total['forbidden']==48 and total['missed']==0
    assert totals['all']['lost']==0 and sum(classes.values())==34640
    return dict(primary=total,remaining=classes,changes=totals,panels=len(v['panels']),observations=sum(r['visits']for r in v['panels'].values()))
def full(meta):
    groups,base=U['setup']()
    out={}
    for a in (choice,'combined'):
        d=data('full-'+a)
        assert info('full-'+a)['program']==meta[a]
        s=U['summarize'](groups,base,d)
        assert s==info('full-'+a)['stats']
        for n,rows in d.items():
            for k,t in rows.items():pair(groups[n][k][1],base[n][k],t)
        out[a]=s
    assert out[choice]['chronological']['correct']==8064 and out[choice]['protected']['correct']==520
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
    assert len(bad)==len(rows)==len((J/'ledger-Codex.tsv').read_text().splitlines())-1==280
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
    print('Verified 280 instrumented visits',flush=True)
    m=sources()
    assert info('graph')['source']==m['base102']['sha256']==info('residual')['program']
    assert len(data('first'))==len(info('first')['pairs'])==len(data('residual')['examples'])
    assert len(data('path'))==info('path')['examples']>0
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
