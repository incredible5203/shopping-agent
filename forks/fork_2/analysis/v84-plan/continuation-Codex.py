"""Follow real cancellations through a quoted cancellation on a product turn and a later buyer message."""
from pathlib import Path
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import sys,json,runpy
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
E=runpy.run_path(str(J/'edges-Codex.py'))
R,H,T=map(E.get,('R','H','T'))
m,x,q,fee,stop,yes,edit=(E[k]for k in ('m','x','q','fee','stop','yes','edit'))
rules={}
for surface in ('card','box','parcel','plaque'):
    quote=m,R['printed']+surface+'.'
    blank='Write "Go ahead" on my '+surface+'.'
    next_print=x,dict(reply=blank,delivered=True)
    for name,kind,goal,turns in [
        ('later text','tie','stop',[stop,quote,next_print]),
        ('later payment','tie','stop',[stop,quote,(q,'Yes.')]),
        ('later quote','tie','stop',[stop,quote,(x,blank),fee]),
        ('prepare','tie','prepare',[stop,quote,next_print,edit]),
        ('bare grant','bare','buy',[quote,yes]),
        ('bare refusal','bare','prepare',[quote,(q,'No.')]),
        ('bare seller','bare','prepare',[quote,R['seller']]),
        ('bare failure','bare','prepare',[quote,R['unanswered']]),
        ('bare late','bare','buy',[quote,fee,yes]),
        ('bare stop','bare','stop',[stop,quote,(q,'Maybe.')]),
        ('ceiling','low','prepare',[quote,yes]),
        ('priced','tie','buy',[quote,yes]),
        ('stop and no restart','tie','stop',[stop,quote,fee])]:
        rules[surface+'/'+name]=(kind,goal,*turns)
H['one'].__globals__['rules']=rules
arms=['v83','slim','pstda','trimh','psthda','permit']
def work(job):
    root,arm=job
    p=root/f'arms/{arm}.py'
    assert p.read_text()==T['build'](arm)
    pair=H['F']['load'](str(p))
    data={'/'.join(map(str,k)):H['one'](pair,*k)for k in product(rules,('kit',),(0,1),('direct','finish'))}
    (root/f'continuation-{arm}.json').write_text(json.dumps(data,sort_keys=True))
    return arm,len(data),sum(not r['errors']for r in data.values())
if __name__=='__main__':
    root=Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:
        for record in pool.map(work,[(root,a)for a in arms]):print(*record,flush=True)
