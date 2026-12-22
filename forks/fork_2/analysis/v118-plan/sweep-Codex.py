"""One source per case set. Reuse only immutable inputs and separate all program instances."""
from pathlib import Path
from multiprocessing import get_context
import runpy,sys,json
J=Path(__file__).resolve().parent
P=runpy.run_path(str(J/'panels-Codex.py'))
R=runpy.run_path(str(J/'revisions-Codex.py'))
def evaluate(arm):
    P['run'](q,J,arm)
    if arm!='base':R['run'](q,J,arm)
if __name__=='__main__':
    q=Path(sys.argv[1])
    record=P['E']['groups']()
    P['E']['groups']=lambda:record
    arms=sys.argv[2:]or [a for a in json.loads((q/'meta.json').read_bytes())if a not in ('base110','selected')]
    if 'base'in arms:evaluate('base')
    with get_context('fork').Pool(5)as pool:pool.map(evaluate,[a for a in arms if a!='base'],chunksize=1)
