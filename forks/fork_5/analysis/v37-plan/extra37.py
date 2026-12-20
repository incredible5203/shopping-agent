"""Independent hidden-value pairs and stock counterexamples after the first pilot."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial37 import *
from contrast37 import Shop
ARMS=('v36','XPSF','XPSV','PS','O','XPSO','P','S','PO','SO')
TAGS=('opaque','concealed','repeated','hidden','inactive','empty','reserve','zero','multi','statement','restocked','unknown','decimal','conflict','partial','stale')
class Extra(Shop):
    def __init__(self,a,k,pages):
        tag,mode,f,n,sh,policy=k.split('/')
        start=dict(multi='shop',statement='sole',stale='stale',partial='partial').get(tag,'store')
        super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}',pages)
        rows=sum(self.groups,[])
        hidden=tag in ('concealed','hidden')
        for i,row in enumerate(rows):
            prop=next(v for v in row.values() if isinstance(v,dict))
            if tag in ('opaque','concealed','repeated','hidden'):
                if i==4 or i>=3 and tag in ('repeated','hidden'):
                    prop[self.prop]='pending'
                    row.pop('seller',None)
                if i==4 and hidden:self.ok.add(row['sku'])
                continue
            if i==(0 if tag in ('inactive','reserve','restocked','conflict') else 4):
                row.pop('seller',None)
                row['stock']=1 if tag in ('restocked','unknown') else 0
                if tag=='decimal':row['stock']=0.0
                if tag=='reserve':row['seller']='unavailable'
                if tag=='conflict':row.update(seller='One',merchant='Other')
                if tag=='empty':prop[self.prop]='unknown'
                if tag=='zero':row['price']=0
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref,k
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

def one(a,g,k):
    tag,mode,f,n,sh,policy=k.split('/')
    obj=Extra(a,k,'double' if int(f) or tag in ('partial','stale') else 'single')
    with patch.object(stores34,'Market',lambda *_:obj):return stores34.one(a,g,k)

def run(arm):
    a=fresh(variant(arm))
    d={}
    for tag in TAGS:
        for mode in ('open','yes','no','cancel'):
            for f in (0,1):
                for sh in ('one','pair'):
                    k=f'{tag}/{mode}/{f}/4/{sh}/revise'
                    d[k]=one(a,'facts37',k)
    return d

def record(arm):
    data=normalize(run(arm))
    check(f'cross/extra-{arm}.json.xz',data,'--record' in sys.argv)
    return arm,len(data),Counter(x['result'] for x in data.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    with ProcessPoolExecutor(max_workers=4) as pool:
        for j in as_completed([pool.submit(record,a) for a in ARMS]):print(*j.result(),flush=True)
