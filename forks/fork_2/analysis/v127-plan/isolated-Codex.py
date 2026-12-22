"""Re-import each store separately. Independently replay the trial on the old approval and cost decks."""
from pathlib import Path
import runpy,sys,json,lzma,zipfile
K=Path(__file__).resolve().parent
A=K.parent
N=runpy.run_path(str(A/'v126-plan/evidence-Codex.py'))
R=runpy.run_path(str(A/'v121-plan/replay-Codex.py'))
V=runpy.run_path(str(A/'v124-plan/entry-Codex.py'))
def original(panel):
    with zipfile.ZipFile(N['archive'])as z:d=N['rows'](z,'final/'+panel)
    return d['inputs'],d['rows']['base']|d['rows']['combined']
def main(q,z):
    label='clause'
    meta=json.loads((q/'meta.json').read_bytes())
    path=q/'arms/clause.py'
    assert R['sha'](path.read_bytes())==meta[label]['sha256']
    with zipfile.ZipFile(N['archive'])as a:d=json.loads(a.read('final/mixed-combined.json'))
    scores={}
    allrows={}
    for name,(api,cases)in R['R']['E']['groups']()[0].items():
        pair=api['FIX']['load'](str(path))
        observed={}
        for k,c in reversed(list(cases.items())):
            value=json.loads(R['pack'](api['visit'](pair,c)))
            key=name+'/'+k
            observed[key]=dict(visit=value,errors=sorted(set(api['errors'](c,value))))
        scores[name]=dict(n=len(observed),digest=R['sha'](R['pack'](observed)))
        allrows.update(observed)
    digest=R['sha'](R['pack'](allrows))
    assert len(allrows)==3880 and digest==d['digest']
    R['save'](z,'isolated',scores,dict(program=meta[label],groups=len(scores),cases=len(allrows),digest=digest))
if __name__=='__main__':
    q,z=map(Path,sys.argv[1:3])
    if len(sys.argv)==3:main(q,z)
    else:
        V['main'].__globals__.update(cases_for=original,V=N)
        for panel in sys.argv[3:]:V['main'](q,z,panel,'clause')
