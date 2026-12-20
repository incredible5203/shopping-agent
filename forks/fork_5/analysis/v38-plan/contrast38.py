"""Independent product families, ending crossover and factual objections."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial38 import *
import judges25

FAMILIES=(('Pouches','Satchels'),('Plates','Mugs'))
SPEC=(('lining','fleece','canvas'),('glaze','matte','glossy'))
SELLERS=(('Reed','Pine'),('Palm','Spruce'))
KINDS=('gone','missing','two','first','free','highFirst','higher','eligible','rival','unknown','sole','multiZero','alternate','cheap','hidden','scarce','scarceHidden','placeholder','placeholderHidden','wrongLine')
ARMS=('v37',FINAL)
POLICIES=('single','double','review','ending')

def one(a,g,k):
    if g=='ending':
        tag,mode,f,n,sh,policy,spelling,vote=k.split('/')
        obj=stores36.Market(a,'/'.join(k.split('/')[:6]))
        if spelling=='full':obj.store+=' Direct'
        obj.vote=vote
    else:
        with patch.object(stores38,'FAMILIES',FAMILIES),patch.object(stores38,'SPEC',SPEC),patch.object(stores38,'SELLERS',SELLERS):
            obj=stores38.Market(a,'/'.join(k.split('/')[:6]))
        if g=='single':obj.kind,obj.tag,obj.groups='flat','whole',[sum(obj.groups,[])]
        if g=='review':obj.vote=k.split('/')[-1]
    with patch.object(stores34,'Market',lambda *_:obj):
        out=stores34.one(a,'guards36' if g=='ending' else 'stock38',k)
    if g in ('single','double'):
        replies=[o for o in out['observations'] if isinstance(o,dict) and 'results' in o]
        assert replies and len(replies[0]['results'])==(6 if g=='single' else 3)
    return out

def labels(g):
    if g=='ending':
        return [f'foreign/{mode}/{f}/{n}/{sh}/revise/{spelling}/{vote}'
            for mode in ('open','yes','no','cancel') for f in (0,1) for n in (4,10) for sh in ('one','pair')
            for spelling in ('short','full') for vote in judges25.CHECKS]
    if g=='review':
        return [f'{tag}/{mode}/1/12/{sh}/{policy}/{vote}' for tag in ('gone','higher','sole','hidden')
            for mode in ('open','yes') for sh in ('one','pair') for policy in ('revise','late16','rigid')
            for vote in judges25.CHECKS]
    assert g in ('single','double')
    return [f'{tag}/{mode}/{f}/{n}/{sh}/{plan}' for tag in KINDS for mode in ('open','yes','no','cancel')
            for f,n,plan in ((0,4,'revise'),(1,10,'late4')) for sh in ('one','pair')]

def run(arm,g):
    a=fresh(variant(arm))
    return {k:one(a,g,k) for k in labels(g)}
def record(job):
    arm,g=job
    data=normalize(run(*job))
    check(f'cross/{g}-{arm}.json.xz',data,'--record' in sys.argv)
    return arm,g,len(data),Counter(x['result'] for x in data.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    todo=[(a,g) for a in ARMS for g in POLICIES]+[(a,g) for a in ('M','D','B') for g in ('single','double')]
    todo.extend((a,g) for a in ('H','J') for g in ('ending','review'))
    with ProcessPoolExecutor(max_workers=4) as pool:
        for j in as_completed([pool.submit(record,pair) for pair in todo]):print(*j.result(),flush=True)
