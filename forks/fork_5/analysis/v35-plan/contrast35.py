"""Second catalogue with one and two pages, delayed revisions and independent verdicts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial35 import *
import judges25

SPEC=(('lining','fleece','linen'),('surface','satin','polished'))
FAMILIES=(('Coats','Vests'),('Forks','Spoons'))
CASES=('swap','same','turn','split','unavailable','unknown','alternate','delivery','case','merged','stale','initial',
       'facts','spaced','names','revised','prior','conditional','maybe','quote')
class Shop(stores35.Market):
    def __init__(self,a,k,pages):
        tag,mode,f,n,sh,policy=k.split('/')
        start=dict(names='bothWords',spaced='spaces',case='upperTop',merged='sameKey',stale='stale',facts='properties',
                   quote='quotedEqual',revised='correction',prior='prior',conditional='conditional',initial='partial',maybe='unmarked').get(tag,'detail')
        with patch.object(stores35,'FAMILIES',FAMILIES),patch.object(stores35,'SPEC',SPEC):
            super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}')
        prop,good,bad=SPEC[int(f)]
        if tag in ('swap','same','turn','split','unavailable','unknown','alternate','delivery'):
            self.ok=set()
            for i,r in enumerate(sum(self.groups,[])):
                fit=i<3
                if tag=='swap':fit=i>=3
                if tag=='same':fit=True
                if tag=='turn':fit=i in (1,2,3)
                if tag=='split' and self.owners[r['sku']]==self.wanted[0]:fit=True
                r['detail'][prop]=good if fit else bad
                if tag=='unavailable' and i==0:r['stock']=0
                if tag in ('unknown','alternate') and i==4:r['detail'][prop]='unknown'
                if tag=='alternate' and i==4:fit=True
                if tag=='delivery':
                    r['shipping']=r.pop('detail')
                    fit=True
                if fit:self.ok.add(r['sku'])
        if pages=='single':
            self.kind='flat'
            self.tag='whole'
            self.groups=[sum(self.groups,[])]
        self.first=tag in ('initial','stale') and pages=='single'
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

    def env(self,body):
        out=super().env(body)
        if body['action']['name']!='find_products' or not self.first:return out
        obs=deepcopy(self.received[-1])
        if self.case=='stale':obs['results'][0]['stale']=True
        else:obs['partial']=True
        self.received[-1]=obs
        return stores29.p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))

def run(arm,policy):
    a=fresh(variant(arm))
    d={}
    if policy=='judgment':
        for tag in ('attributes','detail','bothWords'):
            for mode in ('open','yes'):
                for sh in ('one','pair'):
                    for plan in ('revise','rigid','late8'):
                        for vote in judges25.CHECKS:
                            k=f'{tag}/{mode}/1/12/{sh}/{plan}'
                            obj=stores35.Market(a,k)
                            obj.vote=vote
                            with patch.object(stores34,'Market',lambda *_:obj):r=stores34.one(a,'retry35',k)
                            d[k+'/'+vote]=r
        return d
    assert policy in ('single','double')
    for tag in CASES:
        for mode in ('open','yes','no','cancel'):
            for f in (0,1):
                for sh in ('one','pair'):
                    n=4 if f==0 else 10
                    planner='revise' if f==0 else 'late4'
                    k=f'{tag}/{mode}/{f}/{n}/{sh}/{planner}'
                    obj=Shop(a,k,policy)
                    with patch.object(stores34,'Market',lambda *_:obj):r=stores34.one(a,'fields35',k)
                    replies=[o for c,o in zip(r['actions'],r['observations']) if c['name']=='find_products']
                    assert replies
                    assert all(o['total']==6 for o in replies)
                    assert len(replies[0]['results'])==(6 if policy=='single' else 3)
                    if tag in ('initial','stale'):assert not r['complete']
                    d[k]=r
    for k,r in d.items():
        if k.startswith('unknown/'):
            twin=d[k.replace('unknown/','alternate/')]
            assert r['target_cart']!=twin['target_cart']
            for field in ('observations','models','actions','actual','fees','terminal','test_input','contacts'):
                assert r[field]==twin[field],(k,field)
    return d

def task35(pair):
    arm,mode=pair
    data=normalize(run(*pair))
    check(f'cross/{mode}-{arm}.json.xz',data,'--record' in sys.argv)
    return arm,mode,len(data),Counter(v['result'] for v in data.values()),sum(v['bad_edit'] for v in data.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for j in as_completed([pool.submit(task35,(arm,policy)) for arm in sys.argv[1:] if arm!='--record' for policy in ('single','double','judgment')]):
            print(*j.result(),flush=True)
