"""Alternate six panels on one loaded module, then reverse visits and isolate shops."""
import json,sys,runpy
from pathlib import Path
from multiprocessing import get_context
from itertools import zip_longest
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J/'compare-orders-Codex.py'))
T,sha,pack=G['T'],G['sha'],G['pack']
names=('boundary','water','fresh','tape','studio','currency')
def samples(arm):
    tasks={}
    delta=G['unpack'](J/'orders-Codex.json.xz')
    for n in names:
        m,cs,b,p=G['cases'](n)
        rows=b if arm=='base93'else p|delta[n][arm]
        for k in sorted(cs)[::7]:tasks[n+'/'+k]=(m,cs[k],rows[k])
    return tasks
def run(job):
    q,arm=job
    path=q/f'arms/{arm}.py'
    assert path.read_text()==T['build'](arm)
    tasks=samples(arm)
    blocks=[[k for k in tasks if k.startswith(n+'/')]for n in names]
    mixed=[k for pair in zip_longest(*blocks)for k in pair if k]
    assert set(mixed)==tasks.keys()
    digests=[]
    for schedule in ([mixed],[mixed[::-1]],blocks):
        rows={}
        for group in schedule:
            pair=G['pair'](G['M']['W'],q,arm)
            for k in group:
                m,c,b=tasks[k]
                row=json.loads(pack(m['visit'](pair,c)))
                assert row==b,k
                rows[k]=row
        digests.append(sha(pack(rows)))
    assert len(set(digests))==1
    return dict(program=T['meta'](path.read_text()),counts=list(map(len,blocks)),schedules=digests)
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    arms=('base93','linked94')
    f=q/'mix-Codex.json'
    if q!=J:
        with get_context('fork').Pool(2)as pool:out=dict(zip(arms,pool.map(run,[(q,n)for n in arms])))
        f.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    data=json.loads(f.read_bytes())
    for arm in arms:
        tasks=samples(arm)
        d=sha(pack({k:v[2]for k,v in tasks.items()}))
        assert data[arm]==dict(program=T['meta'](T['build'](arm)),counts=[sum(k.startswith(n+'/')for k in tasks)for n in names],schedules=[d]*3)
        print(arm,len(tasks),d)
