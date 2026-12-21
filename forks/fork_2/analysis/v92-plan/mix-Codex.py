"""Alternate three distinct shops on one loaded module, then reverse visits and isolate shops."""
import json,sys,runpy
from pathlib import Path
from multiprocessing import get_context
from itertools import zip_longest
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J/'dialogue-Codex.py'))
T,sha,pack=G['T'],G['sha'],G['pack']
def samples(arm):
    tasks={}
    for n in ('currency','studio','paper'):
        m,cs=G['cases'](n)
        data=G['unpack'](J/('dialogue-'+n+'-Codex.json.xz'))
        b=G['control'](n)or data['base']
        rows=b|data['delta'][arm]
        keyed=sorted(cs) if n=='currency' else sorted(cs)[::5]
        for k in keyed:tasks[n+'/'+k]=(m,cs[k],rows[k])
    return tasks
def run(job):
    q,arm=job
    path=q/f'arms/{arm}.py'
    assert path.read_text()==T['build'](arm)
    tasks=samples(arm)
    names=('currency','studio','paper')
    blocks=[[k for k in tasks if k.startswith(n+'/')]for n in names]
    mixed=[k for pair in zip_longest(*blocks)for k in pair if k]
    assert set(mixed)==tasks.keys()
    digests=[]
    for schedule in ([mixed],[mixed[::-1]],blocks):
        rows={}
        for group in schedule:
            pair=G['H']['H']['FIX']['load'](str(path))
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
    arms=('base91','terms92')
    f=q/'mix-Codex.json'
    if q!=J:
        with get_context('fork').Pool(2)as pool:out=dict(zip(arms,pool.map(run,[(q,n)for n in arms])))
        f.write_text(json.dumps(out,indent=1,sort_keys=True)+'\n')
    data=json.loads(f.read_bytes())
    for arm in arms:
        tasks=samples(arm)
        d=sha(pack({k:v[2]for k,v in tasks.items()}))
        assert data[arm]==dict(program=T['meta'](T['build'](arm)),counts=[576,509,832],schedules=[d]*3)
        print(arm,len(tasks),d)
