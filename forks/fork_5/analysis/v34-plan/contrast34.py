"""Separate scopes, observations and purchase permissions using different catalogues."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial34 import *

FAMILIES=(('Coats','Vests'),('Forks','Spoons'))
SPEC=(('lining','fleece','cotton'),('surface','satin','polished'))
CASES=('shift','first','silent','scope','one','later','known','unknown','hidden','sparse','old','second','split',
       'qualified','stale','partial','drift','method','expired','counter')
class Shop(stores34.Market):
    def __init__(self,a,k):
        tag,mode,f,n,sh,policy=k.split('/')
        start='both' if sh=='pair' else 'exact'
        with patch.object(stores34,'FAMILIES',FAMILIES),patch.object(stores34,'SPEC',SPEC):
            super().__init__(a,f'{start}/{mode}/{f}/{n}/{sh}/{policy}')
        prop,good,bad=SPEC[int(f)]
        self.check34=tag
        q=self.view['query']
        if tag=='old':q=q.replace('For both items,','Ignore this previous condition. For both items,')
        if tag=='qualified':q=q.replace('For both items,','If these are gifts, apply a rule. For both items,')
        if tag=='counter':q+=f' Correction, I now require {bad} instead.'
        if tag=='silent':q=q[:q.index(' The '+prop)]+' Choose freely.'
        if tag=='scope':q=q.replace('For both items, the ',f'For the {self.wanted[0]} only, the ')
        if tag=='one':q=q.replace('For both items, the ','The ')
        self.view['query']=q
        if tag in ('stale','partial','drift'):self.case=tag
        self.ok=set()
        for i,row in enumerate(sum(self.groups,[])):
            own=self.owners[row['sku']]
            fit=i<3
            if tag=='shift':fit=i in (2,4,5)
            if tag=='first':fit=i in (0,1,3)
            if tag=='later':fit=i>=3
            if tag=='known':fit=i!=4
            if tag=='second' and own==self.wanted[0]:fit=True
            if tag=='split' and own==self.wanted[1]:fit=True
            if tag in ('one','scope') and own==self.wanted[0]:fit=True
            if tag=='expired' and i==0:row['stock']=0
            row['attributes'][prop]=good if fit else bad
            if tag in ('unknown','hidden') and i==3:row['attributes'][prop]='unknown'
            if tag=='sparse' and i==3:row['attributes'].pop(prop)
            if tag=='method':row['detail']=row.pop('attributes')
            if tag=='hidden' and i==3:fit=True
            if tag in ('one','scope','silent','old','qualified'):fit=True
            if tag=='counter':fit=i>=3
            if fit:self.ok.add(row['sku'])
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        assert self.ref
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

def run(arm,policy):
    a=fresh(variant(arm))
    with patch.object(stores34,'Market',Shop):
        return {k:one(a,'rush34',k) for tag in CASES for mode in ('open','yes','no','cancel') for f in (0,1) for n in (4,10)
            for sh in [('pair' if tag in ('first','shift','scope','one','old','second','split','qualified') else 'one')]
            for k in [f'{tag}/{mode}/{f}/{n}/{sh}/{policy}']}
def task34(job):
    arm,mode=job
    data=normalize(run(*job))
    check(f'cross/{mode}-{arm}.json.xz',data,'--record' in sys.argv)
    return arm,mode,len(data),Counter(v['result'] for v in data.values()),sum(v['bad_edit'] for v in data.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    with ProcessPoolExecutor(max_workers=6) as pool:
        for j in as_completed([pool.submit(task34,(arm,policy)) for arm in sys.argv[1:] if arm!='--record' for policy in ('late4','revise')]):
            print(*j.result(),flush=True)
