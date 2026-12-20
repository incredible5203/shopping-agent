"""Re-use compiled test modules only. Each run creates new agent modules and store instances."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
H=Path(__file__).parent
P=H.parent/'v77-plan'
V=runpy.run_path(str(H/'textiles-Codex.py'))
A=runpy.run_path(str(P/'measure-Codex.py'))
def cross(root,names):
    for name in names:
        data=V['run'](root/f'arms/{name}.py')
        (root/f'textiles-{name}.json').write_text(json.dumps(data,sort_keys=True))
        ref=A['read'](root/'textiles-v76.json')
        d=A['diff'](ref,data)
        print(name,d['errors'],len(d['gains']),len(d['losses']),len(d['more']),sorted({k.split('/')[-1]for k in d['new']}),flush=True)
if __name__=='__main__':cross(Path(sys.argv[1]),sys.argv[2:])
