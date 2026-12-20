"""Distinguish plain messages, delivery evidence, the absence of a ceiling and a real prior stop."""
from pathlib import Path
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import runpy,inspect,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J/'medals-Codex.py'))
H=R['H']
m,x,q,fee,stop,yes,edit=(R[k]for k in ('m','x','q','fee','stop','yes','prepare'))
scope=H['one'].__globals__
s=inspect.getsource(H['start'])
assert s.count('    ep.chat=')==1
s=s.replace('    ep.chat=', '''    if kind=='bare':ep.request=ep.request.split(' Do not check out if')[0]
    ep.chat=''')
exec(compile(s,'<follow-up contracts>','exec'),scope)
rules={}
for surface in ('card','plaque','box'):
    phrase=R['printed']+surface+'.'
    tag=R['shown']+surface+'.'
    for mode in ('plain','delivered'):
        def words(prompt,body):return prompt,body if mode=='plain'else dict(reply=body,delivered=True)
        for label,kind,goal,turns in [
              ('same','tie','stop',[stop,words(x,tag)]),
              ('literal','tie','stop',[stop,words(x,phrase)]),
              ('later','tie','stop',[stop,words(x,phrase),fee]),
              ('detail','tie','stop',[stop,words(m,phrase),fee]),
              ('renew','tie','prepare',[stop,words(x,phrase),edit]),
              ('new','tie','buy',[words(x,phrase),yes]),
              ('cheap','low','prepare',[words(x,phrase),yes]),
              ('no price','bare','buy',[words(m,phrase),yes]),
              ('no consent','bare','prepare',[words(m,phrase),fee]),
              ('failed','bare','prepare',[words(m,phrase),R['unanswered']]),
              ('real stop','bare','stop',[words(m,tag+' Cancel my purchase.'),fee]),
              ('outside','tie','stop',[words(x,'Cancel my purchase. '+tag),fee])]:
            rules[surface+'/'+mode+'/'+label]=(kind,goal,*turns)
scope.update(rules=rules,forms=R['forms'])
arms=['v83','p','h','f','k','b','grant','slim','psthda','pstda','trimh','permit']
def work(job):
    qpath,a=job
    path=qpath/f'arms/{a}.py'
    if a in ('trimh','permit'):path.write_text(T['build'](a))
    assert path.read_text()==T['build'](a)
    pair=H['F']['load'](str(path))
    data={'/'.join(map(str,k)):H['one'](pair,*k)for k in product(rules,('kit',),(0,1),('direct','finish'))}
    (qpath/f'edges-{a}.json').write_text(json.dumps(data,sort_keys=True))
    return a,len(data),sum(not r['errors']for r in data.values())
if __name__=='__main__':
    root=Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:
        for report in pool.map(work,[(root,a)for a in (sys.argv[2:]or arms)]):print(*report,flush=True)
