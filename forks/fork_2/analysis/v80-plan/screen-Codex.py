"""Fresh buyer and actual checkout histories plus paired tests of all five mechanisms."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
N=A/'v79-plan'
H=A/'v79-build'
M=runpy.run_path(str(N/'measure-Codex.py'))
files={'counter':J/'counter-Codex.py','music':H/'music-Codex.py','receipts':H/'receipts-Codex.py',
       'bills':N/'bills-Codex.py','awards':N/'awards-Codex.py','continuity':N/'continuity-Codex.py',
       'camp':A/'v78-build/camping-Codex.py','cart':A/'v78-build/cart-Codex.py'}
def run(q,scope,arms):
    names=scope.split(',')
    for arm in arms:
        for name in names:
            runner=runpy.run_path(str(files[name]))['run']
            data=runner(q/f'arms/{arm}.py')
            dest=q/f'{name}-{arm}.json'
            dest.write_text(json.dumps(data,sort_keys=True))
            d=M['diff'](M['read'](q/f'{name}-v79.json'),M['read'](dest))
            print(name,arm,len(data),*(len(d[k])for k in ('gains','losses','new','more','actual_changes')),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2],sys.argv[3:])
