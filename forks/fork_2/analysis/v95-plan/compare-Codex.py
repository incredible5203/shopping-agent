"""Replay paired controls. Retain every departure from the pinned visit, including state-only changes."""
from pathlib import Path
from collections import Counter
from multiprocessing import get_context
from itertools import zip_longest
import sys,json,lzma,runpy,time
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
K=runpy.run_path(str(J/'contracts-Codex.py'))
G=K['G']
pack,sha,read=G['pack'],G['sha'],G['unpack']
primary=['scheduled','nursery','replies','ceilings','conditions','between']
panels=primary+G['panels']
def arms(n):
    if n in primary:return T['names']
    return ('compact','combined')
def module(q,arm):
    path=q/'arms'/(arm+'.py')
    assert path.read_text()==T['build'](arm)
    return K['N']['H']['FIX']['load'](str(path))
def visit(m,p,c):
    return json.loads(pack(m(p,c)))
def run(job):
    q,n,arm=job
    m,cs,b=K['panel'](n)
    pair=module(q,arm)
    start=time.process_time()
    data={}
    for k,c in cs.items():
        row=visit(m,pair,c)
        if b is None or row!=b[k]:data[k]=row
    for k in sorted(cs)[::-113]:
        assert visit(m,pair,cs[k])==(data[k]if k in data else b[k])
    print(n,arm,len(cs),len(data),round(time.process_time()-start,2),flush=True)
    (q/(n+'-'+arm+'.xz')).write_bytes(lzma.compress(pack(data),preset=1))
def score(n,cs,base,delta):
    assert set(base)==set(cs)
    res={}
    for arm in ('base94',*[a for a in arms(n)if a!='base94']):
        assert delta.get(arm,{}).keys()<=cs.keys()
        groups=res[arm]={}
        for k,c in cs.items():
            a=base[k]
            r=delta.get(arm,{}).get(k,a)
            metrics=G['count'](c,a,r)
            if 'checkouts'in r['result']:
                assert r['result']['checkouts']==sum(e['role']=='buy'for e in r['actions'])
            else:
                assert n not in primary and r['actions']==a['actions']and r['result']==a['result']
            if n in primary:
                assert r['contacts']==c['prompts']
                assert r['result']['writes']==[e['args']for e in r['actions']if e['role']=='cart']
            if 'opening'in r:
                metrics.update(cap=int(bool(r['opening']['amount'])),scheduled=int(bool(r['opening']['scheduled'])))
            tag='/'.join(k.split('/')[:4])if n=='scheduled'else c['script']
            for cat in ['all','script/'+tag]+[t+'/'+str(c[t])for t in ('route','shape','mode','ending','kind','sparse','tight','answer','gap','delivery')if t in c]:
                groups.setdefault(cat,Counter()).update(metrics)
    return dict(cases=sha(pack(cs)),baseline=sha(pack(base)),scores=res)
def collate(q,write):
    f=J/'outcomes-Codex.json.xz'
    data={}if write else read(f)
    results={}
    for n in panels:
        m,cs,b=K['panel'](n)
        if write:
            obs={a:read(q/(n+'-'+a+'.xz'))for a in arms(n)}
            if b is None:
                b=obs.pop('base94')
                for a,d in obs.items():
                    assert d.keys()==cs.keys()
                    obs[a]={k:v for k,v in d.items()if v!=b[k]}
                obs['base94']=b
            elif 'base94'in obs:assert not obs['base94']
            data[n]=obs
        elif b is None:b=data[n]['base94']
        assert set(data[n])==set(arms(n))
        assert not data[n]['compact']
        changes={k:v for k,v in data[n].items()if k!='base94'}
        results[n]=score(n,cs,b,changes)
        print(n,[(a,x['all']['correct'],x['all']['lost'],x['all']['new'],x['all']['charges'])for a,x in results[n]['scores'].items()],flush=True)
    if write:f.write_bytes(lzma.compress(pack(data),preset=3))
    record=dict(archive=sha(f.read_bytes()),sources=T['report'](),results=results)
    if write:f.with_suffix('').write_text(json.dumps(record,sort_keys=True,indent=1)+'\n')
    assert T['read'](f.with_suffix(''))==record
def mixed(job):
    q,arm=job
    data=read(J/'outcomes-Codex.json.xz')
    groups=[]
    for n in panels:
        m,cs,b=K['panel'](n)
        if b is None:b=data[n]['base94']
        if arm!='base94':b=b|data[n][arm]
        keys=set(sorted(cs)[::83])
        keys.update(next(k for k in sorted(cs)if cs[k]['script']==s)for s in {c['script']for c in cs.values()})
        if n in primary:keys.update(sorted(data[n]['combined'])[::13])
        groups.append([(n+'/'+k,m,cs[k],b[k])for k in sorted(keys)])
    order=[r for row in zip_longest(*groups)for r in row if r]
    expected=sha(pack({k:b for k,m,c,b in order}))
    for seq in [order,order[::-1]]:
        pair=module(q,arm)
        results={k:visit(m,pair,c)for k,m,c,b in seq}
        assert sha(pack(results))==expected
    return dict(rows=len(order),digest=expected,per_panel=dict(zip(panels,map(len,groups))))
if __name__=='__main__':
    if sys.argv[1]=='--check':collate(None,False)
    else:
        q=Path(sys.argv[1])
        if '--mixed'in sys.argv:
            with get_context('fork').Pool(2)as pool:res=pool.map(mixed,[(q,a)for a in ('base94','combined')])
            print(json.dumps(res,indent=1,sort_keys=True))
        else:
            if '--score'not in sys.argv:
                jobs=[(q,n,a)for a in T['names']for n in panels if a in arms(n)and not (q/(n+'-'+a+'.xz')).exists()]
                with get_context('fork').Pool(8,maxtasksperchild=3)as pool:pool.map(run,jobs,chunksize=1)
            collate(q,True)
