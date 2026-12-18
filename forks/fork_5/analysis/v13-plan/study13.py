"""Per-run observations with independent interventions and the original schedules."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probes13 import *
from variants13 import variant
PILOT='v12 U C UC A UCA F G P W N R S NS RS NRS T X UCAPNRS'.split()
def study(arm):
    code=variant(arm)
    print('start',arm,len(code.encode()),flush=True)
    a=ex.load(code)
    rows={}
    if arm=='v12' or set(arm)&set('UCAFGDK'):
        rows['approval']=approval(a)
        rows['guidance']={k+'/'+str(b):check.edges11.guide(a,k,b) for k in (
            'ordinary-price','ordinary-wrong','ordinary-conditional','itemized','ordinary','withdraw','no','name','costs','terms','held','content','sold','two-left') for b in (True,False)}
    if arm=='v12' or set(arm)&set('PNWL'):
        rows['material']=material(a)
        rows['extra-field']=lab.fresh_fields(a)
    if arm=='v12' or set(arm)&set('PNRSWTXLB'):
        rows['advice']=reviews(a)
        rows['terms']=terms.sweep(a)
    rows=normalize(rows)
    print(arm,{k:dict(Counter(r.get('result',r.get('outcome')) for r in v.values())) for k,v in rows.items()},flush=True)
    return arm,rows
def run(arms):
    with ProcessPoolExecutor(max_workers=4) as pool:
        return dict(pool.map(study,arms))
if __name__=='__main__':
    assert __debug__
    write('pilot.json.xz',run(PILOT))
