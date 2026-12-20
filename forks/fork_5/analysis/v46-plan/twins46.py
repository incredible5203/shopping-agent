"""Vary only which property is hidden. Compare identical observable decisions before the last contact."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from orders46 import *
ARM='CREDPJHAV'
def design():
    return itertools.product((0,1,2,3),('direct','preference'),(0,1),('plain','named','first'),('good','empty first'))
def one(m,c,which):
    product,style,flip,cue,mode=c
    case=('other need' if which=='color' else 'core',product,style,flip,cue,1,mode,30,4)
    real=f.t.h.run_one
    start=[]
    def record(*a,**kw):
        base=kw['edit']
        def edit(s):
            base(s)
            start.append(s['query'])
        kw['edit']=edit
        z=real(*a,**kw)
        for e in z['log']:
            start.append([e['tool'],e['args'],e['observation']])
            if e['tool']=='ShopperMessage':break
        return z
    with patch.object(f.t.h,'run_one',record):
        r=f.reader.run(m,case)
    j=next(j for j,(k,x) in enumerate(r['models']) if k=='hear')
    start.append(r['models'][:j+1])
    start.append([x for x in r['events'] if x['step']=='hear_answer'][0])
    return dict(prefix=sha(json.dumps(start,sort_keys=True).encode()),result=r)
def series(a):
    s=trial(ARM if a=='keep' else a)
    if a=='keep':
        key='        if (paired and not new and not any(heard.get(k)'
        s=sub(s,key,key.replace('paired and','paired and not (pending_topic and field!=labels[0]) and'))
    if a=='keep':assert s==trial(ARM+'Q')
    m=rel.ex.load(s)
    out=[]
    for c in design():
        r=[one(m,c,k) for k in ('stated','color')]
        assert r[0]['prefix']==r[1]['prefix'] and r[0]['result']['second']==r[1]['result']['second'],c
        out.append(r)
    print(a,len(out),[sum(v[j]['result']['grade'] for v in out) for j in (0,1)],flush=True)
    return dict(sha256=sha(s.encode()),records=out)
if __name__=='__main__':
    setup_env(Path(sys.argv[1]))
    keys=['B','keep',ARM]
    with ProcessPoolExecutor(3) as pool:
        out=json.loads(json.dumps(dict(zip(keys,pool.map(series,keys)))))
    if '--record' in sys.argv:write('twins.json.xz',out)
    assert packed('twins.json.xz')==out
