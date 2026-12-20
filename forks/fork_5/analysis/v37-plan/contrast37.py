"""Independent product families, seller formats, page counts and reviewer schedules."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial37 import *
import judges25

FAMILIES=(('Vases','Bowls'),('Folders','Notebooks'))
SPEC=(('surface','polished','frosted'),('cover','linen','vinyl'))
SELLERS=(('Amber','Olive'),('Robin','Falcon'))
KINDS=('absent','blank','unknown','other','direct','shop','alternate','sole','opening','combined','missing','hidden',
       'null','concealed','supplier','supplierHidden','suffix','placeholder','placeholderHidden','conditional')
ARMS=('v36','M','D','E','R','T','XPSF',FINAL)

class Shop(stores37.Market):
    def __init__(self,a,k,pages):
        with patch.object(stores37,'FAMILIES',FAMILIES),patch.object(stores37,'SPEC',SPEC),patch.object(stores37,'SELLERS',SELLERS):
            super().__init__(a,k)
        if pages=='single':
            self.kind,self.tag,self.groups='flat','whole',[sum(self.groups,[])]
        self.input_before=sha(encode(normalize([self.view,self.brief])).encode())

def run(arm,policy):
    a=fresh(variant(arm))
    d={}
    if policy in ('judgment','delayed'):
        for tag in (('standard','absent','sole','direct') if policy=='judgment' else ('standard',)):
            for mode in ('open','yes'):
                for sh in ('one','pair'):
                    for plan in (('revise','rigid','late16') if policy=='judgment' else ('late17','late18','late20','late24','late30')):
                        for vote in judges25.CHECKS:
                            k=f'{tag}/{mode}/1/12/{sh}/{plan}'
                            obj=Shop(a,k,'double')
                            obj.vote=vote
                            with patch.object(stores34,'Market',lambda *_:obj):r=stores34.one(a,'planner37',k)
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
                    with patch.object(stores34,'Market',lambda *_:obj):r=stores34.one(a,'facts37',k)
                    replies=[o for o in r['observations'] if isinstance(o,dict) and 'results' in o]
                    assert replies and len(replies[0]['results'])==(6 if policy=='single' else 3)
                    d[k]=r
    return d

def record(pair):
    arm,mode=pair
    data=normalize(run(*pair))
    check(f'cross/{mode}-{arm}.json.xz',data,'--record' in sys.argv)
    return arm,mode,len(data),Counter(v['result'] for v in data.values()),sum(v['bad_edit'] for v in data.values())
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    pinned()
    todo=[(arm,policy) for arm in ARMS for policy in ('single','double','judgment')
          if (arm not in ('R','T') or policy=='judgment') and (arm not in ('M','D','E') or policy!='judgment')]
    todo.extend((arm,'delayed') for arm in ('v36','T',FINAL))
    with ProcessPoolExecutor(max_workers=4) as pool:
        for j in as_completed([pool.submit(record,pair) for pair in todo]):
            print(*j.result(),flush=True)
