"""Replay the bounded candidate on every task. Check every difference against the uncapped run."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fresh47 import *
FINAL='NGJL'
def work(group):
    mod=driver.fresh(trial(FINAL))
    if group.startswith('fresh'):
        ref=packed('fresh.json.xz')
        data={}
        for c in list(designs())[int(group[-1])::4]:
            k=case(c)
            z=play(mod,c)
            assert z==ref[k]['NGJ'],(group,k)
            data[k]=digest(z)
    else:
        want=packed('chosen.json.xz')['NGJ'][group]
        d=run((FINAL,group,False))
        assert want==d,group
        data={k:r['candidate'] for k,r in d.items()}
    print(group,len(data),flush=True)
    return data
def again():
    source=trial(FINAL)
    cs={case(c):c for c in designs()}
    names=read('visits.json')['NGJ']
    ref={e['case']:play(driver.fresh(source),cs[e['case']]) for e in names['forward']}
    mod=driver.fresh(source)
    for k,records in names.items():
        for r in records:
            name=r['case']
            assert play(mod,cs[name])==ref[name] and digest(ref[name])==r['sha256']
    return names
if __name__=='__main__':
    groups=('review','planner38','limits38','double','single','stock38','names38','prices38','fresh0','fresh1','fresh2','fresh3')
    with ProcessPoolExecutor(4) as pool:
        out=dict(zip(groups,pool.map(work,groups)))
    assert sum(map(len,out.values()))==3152
    write('bounded.json.xz',dict(source=sha(trial(FINAL).encode()),groups=out,visits=again()))
