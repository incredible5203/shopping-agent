"""Fresh imports per store, plus the same independent numeric, schema, revision and relationship controls."""
from pathlib import Path
import runpy,sys,json,lzma,zipfile
K=Path(__file__).resolve().parent
P=K.parent/'v121-plan'
R=runpy.run_path(str(P/'replay-Codex.py'))
T=R['T']
def main(q,out):
    expected=R['prior']('base-visits')['rows']|R['prior']('selected-visits')['rows']
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:
        a=json.loads(z.read('bounded/visits-selected.json'))
        expected.update(json.loads(lzma.decompress(z.read('rows/'+a['archive']+'.xz'))))
    assert R['sha'](R['pack'](expected))==a['digest']
    scores={}
    path=q/'arms/combined.py'
    arm=json.loads((q/'meta.json').read_bytes())['combined']
    assert R['sha'](path.read_bytes())==arm['sha256']
    env=T['adapt'](R['P']/'dispatch-Codex.py',[("('base',movement(q),'dialogue','selected')","('base','combined')")])
    env['merchant'](q,out)
    for name,(api,cases)in R['R']['E']['groups']()[0].items():
        pair=api['FIX']['load'](str(path))
        observed={}
        for k,c in cases.items():
            value=json.loads(R['pack'](api['visit'](pair,c)))
            key=name+'/'+k
            observed[key]=dict(visit=value,errors=sorted(set(api['errors'](c,value))))
            assert observed[key]==expected[key],key
        scores[name]=dict(n=len(observed),digest=R['sha'](R['pack'](observed)))
        print(name,len(observed),flush=True)
    assert sum(i['n']for i in scores.values())==3880
    R['save'](out,'isolated',scores,dict(program=arm,groups=len(scores),cases=3880))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
