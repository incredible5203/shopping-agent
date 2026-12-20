"""Reapply the exact commercial and intermediate tests to the corrected source, one suite at a time."""
from pathlib import Path
from functools import lru_cache
import runpy,sys,json
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
H=Path(__file__).parent
P=H.parent/'v77-plan'
def main(q,arm):
    path=q/f'arms/{arm}.py'
    C=runpy.run_path(str(P/'compare-Codex.py'))
    C['main'](q,arm,['routes','conversations','optics','facts'])
    for name in ('refresh','revisions','lifecycle','edits','cache'):
        f=runpy.run_path(str(P/f'{name}-Codex.py'))['run']
        rows={m:f(path,m)for m in ('control','carry','keywords','scope')}if name=='edits'else f(path)
        (q/f'{name}-{arm}.json').write_text(json.dumps(rows,sort_keys=True))
        print(arm,name,flush=True)
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2])
