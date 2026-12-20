"""Measure unchanged and improved shopping behavior separately for each proposed subset."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
V=runpy.run_path(str(A/'v77-plan/measure-Codex.py'))
panels={k:runpy.run_path(str(p))['run']for k,p in (
    ('camp',A/'v78-build/camping-Codex.py'),('cart',A/'v78-build/cart-Codex.py'),('bills',J/'bills-Codex.py'))}
def run(q,arm):
    path=q/f'arms/{arm}.py'
    for k,f in panels.items():
        data=f(path)
        file=q/f'{k}-{arm}.json'
        file.write_text(json.dumps(data,sort_keys=True))
        d=V['diff'](V['read'](q/f'{k}-v78.json'),V['read'](file))
        print(arm,k,len(data),*(len(d[t])for t in ('gains','losses','new','more','actual_changes')),flush=True)
if __name__=='__main__':
    q=Path(sys.argv[1])
    for arm in sys.argv[2:]:run(q,arm)
