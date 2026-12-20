"""Remove access to the answer key from the scripted order selector on the two-contact cases."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
import turns41 as driver
from trial41 import *

def run(mod,case):
    stored=[]
    use=mod.Loom.hear_answer
    def track(self,*args,**kwargs):
        result=use(self,*args,**kwargs)
        stored[:]=[v for v in self.items[0].told if v not in self.items[0].dropped]
        return result
    def choose(world):
        # The constructed store sells a single family of four items with a public new-only requirement.
        # Apply the parsed equality clauses and public catalog attributes only.
        if not stored:return world.uninformed()
        facts=[x.partition(': ') for x in stored]
        assert all(sep and k and v for k,sep,v in facts)
        candidates=[r for r in world.session.items.values() if r['in_stock'] and r['attributes']['condition']=='new'
                    and r['price']<=6000 and all(r['attributes'].get(k)==v for k,sep,v in facts)]
        if not candidates:return 'decline',{}
        return 'order',{min(candidates,key=lambda r:r['price'])['id']:1}
    with patch.object(mod.Loom,'hear_answer',track),patch.object(driver.h.World,'target',choose):
        return driver.scenario(mod,case)
def group(arm):
    mod=driver.store.load(arm)
    rs={str(i):run(mod,case) for i,case in enumerate(driver.designs())
        if case[0] in ('reader','transfer','new replies','missing under pressure','duty reader')}
    print(arm,len(rs),Counter((r['reader'],r['grade']) for r in rs.values()),flush=True)
    return rs
if __name__=='__main__':
    driver.scope,driver.store=setup(Path(sys.argv[1]))
    driver.h=driver.scope.h
    labels=['B','Y']
    with ProcessPoolExecutor(2) as pool:
        out=dict(zip(labels,pool.map(group,labels)))
    write('reader.json.xz',out)
