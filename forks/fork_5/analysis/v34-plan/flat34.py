"""One-page stores with identical inventory across complete, partial and uncertain replies."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial34 import *

class Single(stores34.Market):
    def __init__(self,a,k):
        tag,mode,f,n,sh,policy=k.split('/')
        start='both' if sh=='pair' else 'exact'
        super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}')
        self.fault=tag
        self.groups=[sum(self.groups,[])]
        self.tag='single'
        self.kind='flat34'
        if tag=='reversed':self.groups[0].reverse()
        if tag=='uncertain':self.groups[0][3]['attributes'][self.prop]='unknown'
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

    def env(self,body):
        out=super().env(body)
        if body['action']['name']!='find_products' or self.fault!='partial':return out
        obs=deepcopy(self.received[-1])
        obs['partial']=True
        self.received[-1]=obs
        return stores29.p.read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))

def run(arm):
    a=fresh(variant(arm))
    d={}
    with patch.object(stores34,'Market',Single):
        for tag in ('whole','reversed','partial','uncertain'):
            for sh in ('one','pair'):
                for policy in ('revise','late4'):
                    for mode in ('open','yes','no','cancel'):
                        for n in (4,10):
                            k=f'{tag}/{mode}/{int(n==10)}/{n}/{sh}/{policy}'
                            r=one(a,'rush34',k)
                            obs=[o for a1,o in zip(r['actions'],r['observations']) if a1['name']=='find_products']
                            assert obs and all(o['next_cursor'] is None and len(o['results'])==o['total']==6 for o in obs),(k,obs)
                            assert r['complete']==(tag!='partial')
                            d[k]=r
    return d

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    for arm in ('v33','HFUGKMJ',FINAL):
        rows=normalize(run(arm))
        check(f'cross/flat-{arm}.json.xz',rows,'--record' in sys.argv)
        print(arm,len(rows),Counter(v['result'] for v in rows.values()),flush=True)
