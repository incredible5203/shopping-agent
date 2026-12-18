"""Preserve original tests and expose any strict old comparator failures."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core13 import *
from variants13 import variant, FINAL, PREFINAL, INTERMEDIATE

def measure(task):
    arm,k=task
    code=variant(arm)
    if k=='study':
        with patch.object(plan.study,'variant',lambda _:code):
            _,rows=plan.study.study(SELECTED)
        control=plan.read('study.json.xz')[SELECTED]
        for group,v in rows.items():
            changed=[key for key,row in v.items() if row!=control[group][key]]
            if changed:print(arm,group,len(changed),changed[:25],flush=True)
        if arm=='v12':assert rows==control
    elif k=='independent':
        rows=independent.run(code)
        rows['mixed-offer']=independent.mixed_offer(code)['v12']
        saved=read('../v12/independent.json')
        control={name:r['v12'] for name,r in saved['cases'].items()}
        control['mixed-offer']=saved['mixed']['v12']
        print(arm,'independent changes',[key for key,r in rows.items() if r!=control[key]],flush=True)
        if arm=='v12':assert rows==control
    elif k=='tail':
        with patch.object(plan.projection,'variant',lambda _:code):
            rows=plan.projection.independent_tail()
        control=read('../v12/behavior.json')['tail']
        if arm=='v12':assert rows==control
        assert rows['matched']==1079
    elif k.startswith('panel/'):
        lane=k.split('/')[1]
        with patch.object(plan.panels,'variant',lambda _:code):
            _,_,rows=plan.panels.panel((SELECTED,lane))
        control=plan.read('panels.json.xz')[lane][SELECTED]
        changed=[key for key,v in rows.items() if v!=control[key]]
        print(arm,k,'changed',len(changed),flush=True)
        if arm=='v12':assert not changed
    else:
        with patch.object(plan.history,'variant',lambda _:code):
            _,rows=plan.history.history((SELECTED,k))
        control=read('../v12/behavior.json')['history'][k]
        if arm=='v12':assert rows==control
    print('done',arm,k,flush=True)
    return (arm,k),rows

def run(arms):
    lanes=list(plan.read('panels.json.xz'))
    old=read('../v12/behavior.json')['history']
    jobs=['restored','study','tail','panel','independent',*('panel/'+l for l in lanes),
          *(k for k in old if k not in ('restored','panel'))]
    tasks=[(arm,k) for k in jobs for arm in arms]
    if 'v12' in arms:tasks.extend([('T','panel/told'),('T','panel/both')])
    output={k:{} for k in [*arms,'T']}
    with ProcessPoolExecutor(max_workers=5) as pool:
        for (arm,k),rows in pool.map(measure,tasks):
            output[arm][k]=rows
    return output
if __name__=='__main__':
    assert __debug__
    write('regression.json.xz',run(['v12',FINAL]))
