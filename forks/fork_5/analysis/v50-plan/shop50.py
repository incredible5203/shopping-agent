"""Fixed acceptable item, counterbalanced price and field position, full simulated checkout."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial50 import *
import shop49 as study,contrast49 as extended, answers49 as answers, duties49 as auth
shop=study.shop
digest=study.digest
key=study.key
PRODUCTS=[('apron','fabric','canvas','cotton'),('lamp','finish','pale brass','bronze'),
          ('thermos','capacity','750ml','450ml'),('notebook','cover type','soft suede','linen')]
def init(path):
    shop.f.t,shop.f.reader,shop.f.store=setup(path)
def patterns(field,good,bad):
    return [f'{bad}? Actually, use {good}.',f'Not {bad}. My {field} must be {good}.',
            f'Not {bad}. The {field} must be {good}!',f'Actually, use {good} instead.',
            f'I need {good} for the {field}. No rush.',f'I meant {good} for the {field}.',
            f'I require {good} for my {field}.',f'It has to be {good}, please.']
def cases():
    for z in itertools.product(range(8),range(4),range(2),('low','high'),('blank','conflict')):
        yield (*z,30,4,0)
    for z in itertools.product((0,1),(0,2),range(2),('low','high'),('blank','conflict'),(10,16,20,30),(4,18)):
        yield (*z,0)
    for z in itertools.product((0,1,3,4,5,7),(1,3),range(2),('low','high'),('conflict',)):
        yield (*z,30,4,1)
def one(m,z):
    k,i,j,p,mode,limit,latency,new=z
    _,field,good,bad=PRODUCTS[i]
    text=patterns(field,good,bad)[k]
    base=shop.f.t.h.run_one
    def run(*a,**kw):
        original=kw['edit']
        def edit(s):
            original(s)
            s['shopper']['hidden_needs'][0]['reply']=text
        kw['edit']=edit
        return base(*a,**kw)
    first=study.SPLIT[0] if new else 'One question at a time.'
    with patch.object(shop,'PRODUCTS',PRODUCTS),patch.object(shop.f.t.h,'run_one',run),patch.object(study,'SPLIT',[first]):
        out=study.one(m,('split',0,i,j,p,limit,latency,mode,'direct'))
    r=out['result']
    if r['contacts']:assert ast.literal_eval(r['answer1'])['value']==first
    if r['contacts']==2:assert ast.literal_eval(r['answer2'])['value']==text
    return dict(text=text,**out)
def designs():
    for n,z in enumerate(cases()):
        group='normal' if n<256 else 'short' if not z[-1] else 'new'
        yield group+'/'+key(z),z
def visits(a):
    choices=list(designs())
    sample=[0,5,21,31,32,37,44,55,65,68,84,89,101,132,165,204,217,257,280,316,381,481,512,557]
    ref={i:one(shop.f.store.load(a),choices[i][1]) for i in sample}
    mod=shop.f.store.load(a)
    out={}
    for order,ids in dict(forward=sample,reverse=sample[::-1],mixed=sample[::2]+sample[1::2],repeat=sample[4:8]*3+sample).items():
        out[order]=[]
        for i in ids:
            x=one(mod,choices[i][1])
            assert x==ref[i],(a,order,i)
            out[order].append(dict(case=choices[i][0],sha256=digest(x)))
    return out
def run(job):
    a,group=job
    mod=shop.f.store.load(a)
    if group=='hold':return extended.run(a)
    if group=='old':return extended.full(a)
    if group=='orders':return visits(a)
    if group=='prior':return study.visits(a)
    if group in ('split','pressure'):return study.group((a,group))
    if group=='base':return {k:one(mod,z) for k,z in designs()}
    return {k:one(mod,z) for k,z in designs() if k.startswith(group+'/')}
def jobs():
    return [('B','base'),(FINAL,'base'),(FINAL,'old'),(FINAL,'hold'),(FINAL,'prior'),
            ('B','orders'),(FINAL,'orders')]+[(a,'normal') for a in ('E','F','U','T','EFUT')]+[
        (a,k) for a in ('S','EFS','EFUTS') for k in ('hold','new')]+[('EFUTS',k) for k in ('split','pressure')]
if __name__=='__main__':
    init(Path(sys.argv[1]))
    pairs=jobs()
    if '--test' in sys.argv:
        for a in ('B',FINAL,'EFUTS'):
            m=shop.f.store.load(a)
            for i in (0,1,32,35,47,50,73,111,135,257,512,553):
                k,z=list(designs())[i]
                r=one(m,z)['result']
                print(a,k,r['contacts'],r['grade'],r['answer2'],flush=True)
        sys.exit()
    if len(sys.argv)>2:pairs=[j for j in pairs if j[0] in sys.argv[2:]]
    with ProcessPoolExecutor(4) as pool:
        running={pool.submit(run,j):j for j in pairs}
        for fut in as_completed(running):
            arm,group=running[fut]
            d=fut.result()
            write(f'{group}-{arm}.json.xz',d)
            print(arm,group,len(d),sum(r['result']['grade'] for r in d.values()) if group not in ('orders','prior') else '',flush=True)
