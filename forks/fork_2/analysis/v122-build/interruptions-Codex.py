"""Keep the earlier reference arms unchanged and replace only the tested source for timing and reply comparisons."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
P=J.parent/'v121-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
def main(q,out):
    side=out.parent/'interrupted'
    runpy.run_path(str(P/'bounded-Codex.py'))['T']['build'](side)
    candidate=(q/'arms/combined.py').read_bytes()
    assert I['sha'](candidate)==I['PIN']
    m=I['read'](side/'meta.json')
    m['selected']=I['META']
    (side/'meta.json').write_text(json.dumps(m,indent=1,sort_keys=True)+'\n')
    (side/'arms/selected.py').write_bytes(candidate)
    for name in ('timing','negation','holdout','price'):
        runpy.run_path(str(P/'confirm-Codex.py'))['panel'](side,out,name)
    runpy.run_path(str(P/'extra-Codex.py'))['main'](side,out,['base','previous','selected'])
    sys.argv.append('--plain')
    runpy.run_path(str(P/'expiry-Codex.py'))['main'](side,out)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
