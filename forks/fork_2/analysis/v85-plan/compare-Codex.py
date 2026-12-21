"""Use the unmodified earlier visit specifications with the frozen v84 and disposable programs."""
from pathlib import Path
from itertools import product
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
V=A/'v84-plan'
T=runpy.run_path(str(J/'trials-Codex.py'))
def prior(n):return runpy.run_path(str(V/(n+'-Codex.py')))
def work(q,a,k):
    path=q/f'arms/{a}.py'
    assert path.read_text()==T['build'](a)
    if k in ('objects','garden','medals','cancellation','slice','evidence','stages'):
        f=prior('panels')['evaluate']
        f.__globals__['T']=T
        print(*f((q,a,k)),flush=True)
        return
    if k in ('edges','continuation'):
        f=prior(k)['work']
        f.__globals__['T']=T
        print(k,*f((q,a)),flush=True)
        return
    if k in ('contracts','terms','recipient'):
        h=prior(k)
        pair=h['H']['F']['load'](str(path))
        data={'/'.join(map(str,key)):h['H']['one'](pair,*key)for key in product(h['rules'],h['R']['forms'],(0,1),('direct','finish'))}
    elif k=='refusal':
        h=runpy.run_path(str(A/'v84-build/journals-Codex.py'))
        pair=h['H']['F']['load'](str(path))
        data={'/'.join(key):h['event'](pair,*key)for key in product(('sold','revised'),('pay','personal','cancel'),('direct','finish'))}
    elif k=='journals':
        data=runpy.run_path(str(A/'v84-build/journals-Codex.py'))['run'](path)
        assert data['refusal']==json.loads((q/f'refusal-{a}.json').read_bytes())
    else:
        assert k in ('ribbons','dialogue','trace')
        data=runpy.run_path(str(J/(k+'-Codex.py')))['run'](path)
    (q/f'{k}-{a}.json').write_text(json.dumps(data,sort_keys=True))
    print(k,a,len(data),sum(not r['errors']for r in data.values())if k not in ('journals','trace')else '-',flush=True)
if __name__=='__main__':
    for a in sys.argv[3:]:
        for k in sys.argv[2].split(','):work(Path(sys.argv[1]),a,k)
