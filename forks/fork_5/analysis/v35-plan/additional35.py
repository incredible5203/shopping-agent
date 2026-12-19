"""Additional requirements outside an incomplete structured brief."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial35 import *

RULES={'seller':('Choose only products from the North store.','seller','North','West'),
       'certified':('Select certified products only.','certification','certified','pending'),
       'extra':('I also require a red label.','label','red','blue'),
       'origin':('I need goods made locally.','origin','local','imported')}
class Compound(stores35.Market):
    def __init__(self,a,k):
        group,rule,mode,n,sh,policy=k.split('/')
        super().__init__(a,f'{group}/{mode}/0/{n}/{sh}/{policy}')
        text,key,good,bad=RULES[rule]
        self.extra_rule=key,good
        q=self.view['query']
        i=q.index(' For both items,' if sh=='pair' else ' The '+self.prop)
        self.view['query']=q[:i]+' '+text+q[i:]
        for j,r in enumerate(sum(self.groups,[])):
            r[key]=bad if j==0 else good
            if j==0:self.ok.discard(r['sku'])
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref and not self.brief['items'][0]['musts']
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

    def choose(self,rows,truth=False):
        if not truth and hasattr(self,'extra_rule') and (self.policy34=='careful' or self.observed):
            key,good=self.extra_rule
            rows=[r for r in rows if r.get(key)==good]
        return super().choose(rows,truth)

def run(arm):
    a=fresh(variant(arm))
    d={}
    for group in ('attributes','detail','padded'):
        for rule in RULES:
            for mode in ('open','yes','no'):
                for n,plan in ((4,'revise'),(12,'careful'),(12,'revise'),(12,'late8'),(12,'rigid')):
                    for sh in ('one','pair'):
                        k=f'{group}/{rule}/{mode}/{n}/{sh}/{plan}'
                        obj=Compound(a,k)
                        with patch.object(stores34,'Market',lambda *_:obj):r=stores34.one(a,'retry35',k)
                        assert obj.view['query'].count(RULES[rule][0])==1
                        assert r['target_cart'] and obj.groups[0][0]['sku'] not in r['target_cart']
                        d[k]=r
    return d

def record(arm):
    d=normalize(run(arm))
    check(f'cross/extra-{arm}.json.xz',d,'--record' in sys.argv)
    return arm,len(d),Counter(v['result'] for v in d.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    with ProcessPoolExecutor(max_workers=4) as pool:
        for report in pool.map(record,[a for a in sys.argv[1:] if a!='--record']):print(*report,flush=True)
