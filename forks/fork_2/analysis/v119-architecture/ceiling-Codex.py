"""Use the old 192-case scorer unchanged with the new reference as the treatment."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
def main(q,out):
    d=q.parent/'price'
    (d/'arms').mkdir(parents=True,exist_ok=True)
    data=json.loads((q/'meta.json').read_text())
    for slot,arm in [('base','base'),('joined','selected')]:
        (d/'arms'/f'{slot}.py').write_bytes((q/'arms'/f'{arm}.py').read_bytes())
    (d/'meta.json').write_text(json.dumps(dict(base=data['base'],joined=data['selected'])))
    runpy.run_path(str(K.parent/'v119-plan/ceiling-Codex.py'))['main'](d,out)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
