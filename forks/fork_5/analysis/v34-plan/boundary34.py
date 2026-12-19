"""Check the returned observations as well as the intended counterfactual."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial34 import *

TAGS=('total','sort','duplicate','stale','partial','first','extra','closing','missing','hidden','blur','cheap','clean')
class Adverse(stores34.Market):
    def __init__(self,a,k):
        tag,mode,f,n,sh,policy=k.split('/')
        start='both' if sh=='pair' else 'exact'
        with patch.object(stores34,'FAMILIES',(('Belts','Gloves'),('Trays','Baskets'))),patch.object(
                stores34,'SPEC',(('texture','matte','glossy'),('fibre','wool','linen'))):
            super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}')
        self.fault=tag
        if tag in ('missing','hidden','blur','cheap'):
            for r in self.groups[1]:
                r['attributes'][self.prop]='unknown' if tag in ('missing','hidden') else ''
                if tag in ('hidden','cheap'):self.ok.add(r['sku'])
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

    def env(self,body):
        out=super().env(body)
        if body['action']['name']!='find_products':return out
        obs=deepcopy(self.received[-1])
        fault=self.fault
        if self.pages[-1]:
            if fault=='total':obs['total']+=1
            if fault=='sort':obs['sort_by']='rating'
            if fault=='duplicate':obs['results'][0]=deepcopy(self.groups[0][0])
            if fault=='stale':obs['results'][-1]['stale']=True
            if fault=='partial':obs['partial']=True
            if fault=='extra':obs['incomplete']=True
            if fault=='closing':obs.pop('next_cursor')
        elif fault=='first':obs['partial']=True
        self.received[-1]=obs
        self.visible={r['sku']:r for x in self.received for r in x.get('results',[]) if 'sku' in r}
        return stores29.p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))

def verify_obs(tag,r):
    obs=[o for a,o in zip(r['actions'],r['observations']) if a['name']=='find_products']
    if tag=='first':
        assert obs[0]['partial']
        return
    assert len(obs)>=2,(tag,r['actions'])
    a,b=obs[:2]
    assert a['total']==6 and a['next_cursor']=='jump-B'
    assert b['total']==(7 if tag=='total' else 6)
    assert (a['sort_by']!=b['sort_by'])==(tag=='sort')
    assert (len({i['sku'] for o in (a,b) for i in o['results']})==5)==(tag=='duplicate')
    assert bool(b['results'][-1].get('stale'))==(tag=='stale')
    assert bool(b.get('partial'))==(tag=='partial')
    assert bool(b.get('incomplete'))==(tag=='extra')
    assert ('next_cursor' not in b)==(tag=='closing')
    if tag in ('missing','hidden','blur','cheap'):
        assert all(any(v in ('','unknown') for v in x['attributes'].values()) for x in b['results'])
    if tag in ('total','sort','duplicate','stale','partial'):assert not r['complete']

def run(arm):
    a=fresh(variant(arm))
    d={}
    with patch.object(stores34,'Market',Adverse):
        for tag in TAGS:
            for sh in ('one','pair'):
                for policy in ('revise','late4'):
                    for mode in ('open','yes','no','cancel'):
                        for n in (4,10):
                            k=f'{tag}/{mode}/{int(n==10)}/{n}/{sh}/{policy}'
                            r=one(a,'rush34',k)
                            verify_obs(tag,r)
                            d[k]=r
    for k,r in d.items():
        tag=k.split('/')[0]
        if tag not in ('missing','blur'):continue
        twin=d[k.replace(tag+'/',('hidden' if tag=='missing' else 'cheap')+'/')]
        assert r['target_cart']!=twin['target_cart']
        for field in ('observations','models','actions','actual','fees','terminal','test_input','contacts'):
            assert r[field]==twin[field],(k,field)
    return d

def record(arm):
    d=normalize(run(arm))
    check(f'cross/boundary-{arm}.json.xz',d,'--record' in sys.argv)
    return arm,len(d),Counter(v['result'] for v in d.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    with ProcessPoolExecutor(max_workers=3) as pool:
        for report in pool.map(record,('v33','HFUGKMJ',FINAL)):print(*report,flush=True)
