"""Independent departments, stock representations, merchant clauses and competing sources."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from market47 import *
FAMILIES=(('Lanterns','Torches'),('Bowls','Carafes'))
SPEC=(('housing','copper','steel'),('glaze','matte','glossy'))
SELLERS=(('Amber','Blue'),('Cedar','Oak'))
CORE='word empty equal equalHidden combined'.split()
ADVERSE='if old prefer quoted local excluded qualified minus bool positive fraction unknown rival lowerHidden freeHidden firstHidden firstBad zeroUnknown zeroHidden alias aliasHidden duplicate otherOwner unavailable'.split()
def designs():
    for t,f,n,sh,mode,pages in itertools.product(CORE,(0,1),(4,10),('one','pair'),('open','yes','no','cancel'),('flat','reverse')):
        yield t,mode,f,n,sh,'revise',pages
    for t,f,sh,mode in itertools.product(ADVERSE,(0,1),('one','pair'),('open','yes')):
        yield t,mode,f,10,sh,'revise','double'
    for t,policy,mode,sh in itertools.product(CORE,('careful','rigid','late4','late16'),('open','yes'),('one','pair')):
        yield t,mode,1,12,sh,policy,'double'
def play(a,c):
    tag,mode,f,n,sh,policy,pages=c
    base={'empty':'decimal','equal':'tie','equalHidden':'tied','rival':'cheap','lowerHidden':'hidden','freeHidden':'zeroCost','otherOwner':'wrongLine','zeroUnknown':'cheap','zeroHidden':'hidden',
          'alias':'alternate','aliasHidden':'alternate','unavailable':'unavailableHidden'}.get(tag,'only')
    key='/'.join(map(str,(base,mode,f,n,sh,policy)))
    with patch.object(st,'FAMILIES',FAMILIES),patch.object(st,'SELLERS',SELLERS),patch.object(st,'SPEC',SPEC):
        obj=st.Market(a,key)
    rows=sum(obj.groups,[])
    req=f'I will only accept products sold by {obj.store}.'
    name=obj.store
    clauses={'if':'If these are imports. '+req,'old':'Ignore this previous rule. '+req,'prefer':f'I would prefer products sold by {name}.',
        'quoted':f'Here is an example. “{req}”','local':'For the second item only. '+req,'excluded':f'I will not accept products sold by {name}.',
        'qualified':req[:-1]+' if possible.'}
    if tag in clauses:
        assert req in obj.view['query']
        obj.view['query']=obj.view['query'].replace(req,clauses[tag])
        if tag=='excluded':obj.ok={rows[0]['sku'],rows[1]['sku']}
        else:obj.ok.add(rows[0]['sku'])
        if tag=='excluded':
            rows[1]['seller']=rows[0]['seller']
        if tag=='local' and sh=='one':
            obj.view['query']=obj.view['query'].replace('For the second item only.','For a future order only.')
    if tag in ('bool','positive','fraction','minus','unknown','combined'):
        rows[4].pop('seller')
        rows[4].pop('detail')
        rows[4]['stock']={'bool':False,'positive':1.,'fraction':.5,'minus':-0.,'unknown':2,'combined':0.}[tag]
        if tag=='combined':
            row=rows[3]
            row.pop('seller')
            row['detail'][obj.prop]=obj.good
            row['price']=min(r['price'] for r in rows if r['category']==row['category'] and r['sku'] in obj.ok)
    if tag in ('zeroUnknown','zeroHidden'):
        rows[5]['stock']=0.
        rows[5].pop('detail')
        rows[5].pop('seller')
    if tag=='duplicate':rows[0]['vendor']=name
    if tag in ('alias','aliasHidden','firstBad','firstHidden'):
        for r in rows[3:]:r['price']+=25
        row=rows[0]
        if tag.startswith('first'):
            row.pop('seller')
            row['price']=min(r['price'] for r in rows if r['category']==row['category'] and r['sku'] in obj.ok)
        else:
            row['seller']='Contact Support'
            row['price']=1
        if tag.endswith('Hidden'):obj.ok.add(row['sku'])
    if pages=='flat':obj.kind,obj.tag,obj.groups='flat','whole',[rows]
    if pages=='reverse':
        for page in obj.groups:page.reverse()
    obj.reset()
    with patch.object(st.stores34,'Market',lambda *_:obj):
        out=driver.normalize(st.stores34.one(a,'stock38',key))
    assert out['target_cart']==obj.ref and not (out['declined'] and out['actual'])
    return out
def case(c):return '/'.join(map(str,c))
def which(c):
    tag,mode,f,n,sh,policy,pages=c
    arms=['B','NZH','NGJ']
    if tag=='combined' and policy=='revise':arms+=['X','N','Z','H','NZ','G','J','NG','GJ','NJ','NZJ']
    if tag in ('alias','aliasHidden','unavailable'):arms+=['S','NSZH']
    if tag in ('lowerHidden','freeHidden','rival','otherOwner','firstBad','firstHidden'):arms+=['U','T']
    return arms
def batch(group):
    mods={a:driver.fresh(trial(a)) for a in dict.fromkeys(a for c in group for a in which(c))}
    rows={}
    for c in group:
        d=rows[case(c)]={a:play(mods[a],c) for a in which(c)}
        for a,x in d.items():
            r=pair('fresh',case(c),d['B'],x)
            if a=='X':assert d['B']==x
    print(case(group[0]),len(rows),flush=True)
    return rows
def visits():
    cs=list(designs())
    seq=[0,3,11,45,95,141,178,194,225,249,258,283,318,333,381,420,452,470,492,516,550,569]
    result={}
    for a in ('B','NGJ'):
        source=trial(a)
        ref={i:play(driver.fresh(source),cs[i]) for i in seq}
        m=driver.fresh(source)
        result[a]={}
        for name,ids in dict(forward=seq,reverse=seq[::-1],mixed=seq[1::2]+seq[::2],repeat=seq[3:5]*6+seq).items():
            for i in ids:assert play(m,cs[i])==ref[i],(a,name,i)
            result[a][name]=[dict(case=case(cs[i]),sha256=digest(ref[i])) for i in ids]
    return result
if __name__=='__main__':
    cs=list(designs())
    if '--visits' in sys.argv:write('visits.json',visits())
    else:
        if '--smoke' in sys.argv:
            cs=[next(c for c in cs if c[0]==t) for t in (CORE+ADVERSE)]
        with ProcessPoolExecutor(4) as pool:
            d={k:v for r in pool.map(batch,[cs[i::4] for i in range(4)]) for k,v in r.items()}
        assert len(d)==len(cs)
        write(('sample' if '--smoke' in sys.argv else 'fresh')+'.json.xz',d)
