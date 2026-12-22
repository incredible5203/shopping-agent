"""Observe the actual store, including the first wrong write and subsequent payment, on each disposable source."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
P=K.parent/'v121-plan'
J=K.parent/'v121-build'
R=runpy.run_path(str(P/'replay-Codex.py'))
T=R['T']
def main(q,out,title,*arms):
    if title=='transition':
        runpy.run_path(str(J/'transition-Codex.py'))['main'](q,out,'base',*arms)
        return
    if title in ('joint','omission'):
        runpy.run_path(str(P/(title+'-Codex.py')))['main'](q,out,*arms)
        return
    if title=='challenge':
        runpy.run_path(str(P/'controls-Codex.py'))['main'](q,out,('base',*arms))
        return
    assert title in ('conditions','air')
    env=T['adapt'](T['P']/'conditions-Codex.py',[("if old and mode=='base':assert v==old[key],key","assert not old or key in old")])
    for rev in (False,True):env['study'](q,out,list(arms),title=='air',rev)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
