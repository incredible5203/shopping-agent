"""Additional seller evidence with different products, aliases, pages and review schedules."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial36 import *
import judges25

FAMILIES=(('Aprons','Gloves'),('Tumblers','Flasks'))
SPEC=(('fabric','canvas','denim'),('finish','brushed','glazed'))
SELLERS=(('Willow','Laurel'),('Fjord','Spruce'))
KINDS=('direct','all','known','wrongStore','storeName','nestedName','origin','code','noSeller','hidden',
       'unavailable','absent','later','different','partial','stale','free','preference','change','unrelated')

class Shop(stores36.Market):
    def __init__(self,a,k,pages):
        tag,mode,f,n,sh,policy=k.split('/')
        start=dict(later='later',partial='partial',stale='stale',direct='sold',free='combined',
                   preference='standard',change='standard',unrelated='standard').get(tag,'store')
        with patch.object(stores36,'FAMILIES',FAMILIES),patch.object(stores36,'SPEC',SPEC),patch.object(stores36,'SELLERS',SELLERS):
            super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}')
        rows=sum(self.groups,[])
        good,bad=SELLERS[int(f)]
        q=self.view['query']
        if tag in ('preference','change','unrelated'):
            t={'preference':f'Choose products from the {good} store if possible.',
               'change':f'Only my previous order was for the {good} store.',
               'unrelated':f'Gift labels are available from the {good} store.'}[tag]
            pos=q.index(' For both items,' if sh=='pair' else ' The '+self.prop)
            q=q[:pos]+' '+t+q[pos:]
        self.view['query']=q
        if tag not in ('later','partial','stale'):
            self.ok=set()
            for i,r in enumerate(rows):
                fit=i<3
                source=i!=0
                if tag=='all':source=True
                if tag=='known':source=i<3
                if tag=='different':source=i in (0,1,3)
                if tag=='absent':source=False
                r['seller']=good if source else bad
                if tag in ('preference','change','unrelated'):source=True
                if tag in ('storeName','wrongStore','nestedName','code','origin'):
                    if tag=='nestedName':r['detail']['merchantName']=good
                    else:r[{'wrongStore':'store','storeName':'store_name','code':'sellerId','origin':'origin'}[tag]]=good
                    if tag!='origin':source=True
                if i==0 and tag in ('noSeller','hidden','unavailable'):
                    r.pop('seller')
                    if tag=='unavailable':r['seller']='unavailable'
                    if tag=='hidden':source=True
                if fit and source:self.ok.add(r['sku'])
        if pages=='single':
            self.kind='flat'
            self.tag='whole'
            self.groups=[rows]
        self.incomplete=tag if pages=='single' and tag in ('partial','stale') else ''
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert bool(self.ref)==(tag!='absent')
        if not self.ref:self.tag34='none'
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

    def env(self,body):
        out=super().env(body)
        if body['action']['name']!='find_products' or not self.incomplete:return out
        obs=deepcopy(self.received[-1])
        if self.incomplete=='stale':obs['results'][0]['stale']=True
        else:obs['partial']=True
        self.received[-1]=obs
        return stores29.p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))

def run(arm,policy):
    a=fresh(variant(arm))
    d={}
    if policy=='judgment':
        for tag in ('store','sold','least','combined'):
            for mode in ('open','yes'):
                for sh in ('one','pair'):
                    for plan in ('revise','rigid','late16'):
                        for vote in judges25.CHECKS:
                            k=f'{tag}/{mode}/1/12/{sh}/{plan}'
                            obj=stores36.Market(a,k)
                            obj.vote=vote
                            with patch.object(stores34,'Market',lambda *_:obj):r=stores34.one(a,'planner36',k)
                            d[k+'/'+vote]=r
        return d
    assert policy in ('single','double')
    for tag in KINDS:
        for mode in ('open','yes','no','cancel'):
            for f in (0,1):
                for sh in ('one','pair'):
                    n=4 if f==0 else 10
                    planner='revise' if f==0 else 'late4'
                    k=f'{tag}/{mode}/{f}/{n}/{sh}/{planner}'
                    obj=Shop(a,k,policy)
                    with patch.object(stores34,'Market',lambda *_:obj):r=stores34.one(a,'sources36',k)
                    replies=[o for c,o in zip(r['actions'],r['observations']) if c['name']=='find_products']
                    assert replies and all(o['total']==6 for o in replies)
                    assert len(replies[0]['results'])==(6 if policy=='single' else 3)
                    if tag in ('partial','stale'):assert not r['complete']
                    d[k]=r
    for k,r in d.items():
        if k.startswith('noSeller/'):
            twin=d[k.replace('noSeller/','hidden/')]
            assert r['target_cart']!=twin['target_cart']
            for field in ('observations','models','actions','actual','fees','terminal','test_input','contacts'):
                assert r[field]==twin[field],(k,field)
    return d

def record(pair):
    arm,mode=pair
    data=normalize(run(*pair))
    check(f'cross/{mode}-{arm}.json.xz',data,'--record' in sys.argv)
    return arm,mode,len(data),Counter(v['result'] for v in data.values()),sum(v['bad_edit'] for v in data.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    with ProcessPoolExecutor(max_workers=5) as pool:
        for j in as_completed([pool.submit(record,(arm,policy)) for arm in sys.argv[1:] if arm!='--record' for policy in ('single','double','judgment')]):
            print(*j.result(),flush=True)
