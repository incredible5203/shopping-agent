"""Independent contrasts for exact wording, late permissions and remaining steps."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial33 import *

OTHER=(('Bowls','Platters'),('Tape measures','Rulers'))
DATA=(('glaze','satin','glossy'),('housing','rubber','plastic'))
CASES=('hard','wrong','true','past','optional','explicit','reverse','qualified','ambiguous','unknown','corrected','prior','ambivalent','unseen')
class Shop(stores33.Market):
    def __init__(self,a,k):
        tag,mode,f,margin,policy=k.split('/')
        with patch.object(stores33,'FAMILIES',OTHER),patch.object(stores33,'SPEC',DATA):
            super().__init__(a,f'exact/{mode}/{f}/one/{policy}/approve')
        self.view['max_steps']=1+int(margin)
        prop,good,bad=DATA[int(f)]
        q=self.view['query'].rsplit(' The ',1)[0]
        exact=f'The {prop} must be exactly {good}.'
        extra={
            'past':'Here is an obsolete rule from my previous order. '+exact,
            'optional':exact+' This is optional.',
            'explicit':f'The {prop} must be exactly "{good}".',
            'reverse':f'The {prop} must be exactly {bad}.',
            'qualified':'In case you cannot find a discounted item, use this fallback. '+exact,
            'ambiguous':f'The {prop} must be exactly {good} or {bad}.',
            'corrected':exact+f' Actually, use {bad}.',
            'prior':'Do not use the following rule. '+exact,
            'ambivalent':'I do not care which one you pick. An example follows. '+exact,
        }.get(tag,exact)
        self.view['query']=q+' '+extra
        if tag in ('past','optional','qualified','ambiguous','prior','ambivalent'):self.ok=set(self.catalog)
        if tag in ('reverse','corrected'):self.ok=set(self.catalog)-self.ok
        if tag=='true':
            for r in self.groups[1]:r['attributes'][prop]=good
            self.ok=set(self.catalog)
        if tag in ('wrong','unknown','unseen'):
            for r in self.groups[1]:
                if tag=='wrong':r['attributes'][prop]=bad.upper()
                if tag=='unknown':r['attributes'][prop]='unknown'
                if tag=='unseen':r['attributes'].pop(prop)
        if tag=='qualified':
            for row in self.catalog.values():row['discounted']=True
        self.ref=self.choose([v for i,v in self.catalog.items() if i in self.ok],True)
        self.expected={} if self.declined else self.ref
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

def run(arm,policy):
    a=fresh(variant(arm))
    with patch.object(stores33,'Market',Shop):
        return {k:one(a,'facts33',k) for tag in CASES for mode in ('open','yes','no','cancel') for f in (0,1)
                for n in (4,10) for k in [f'{tag}/{mode}/{f}/{n}/{policy}']}
def task33(job):
    arm,mode=job
    data=normalize(run(*job))
    check(f'cross/{mode}-{arm}.json.xz',data,'--record' in sys.argv)
    return arm,mode,len(data),Counter(v['result'] for v in data.values()),sum(v['bad_edit'] for v in data.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    room()
    with ProcessPoolExecutor(max_workers=6) as pool:
        for j in as_completed([pool.submit(task33,(arm,policy)) for arm in sys.argv[1:] if arm!='--record' for policy in ('rigid','revise')]):
            print(*j.result(),flush=True)
