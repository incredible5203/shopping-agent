"""Re-score complete visits using the original fixture contracts, and compare attempts and effort to v120."""
from pathlib import Path
import runpy,sys,json,zipfile,lzma
J=Path(__file__).resolve().parent
P=J.parent/'v120-plan'
R=runpy.run_path(str(J.parent/'v119-plan/panels-Codex.py'))
T=runpy.run_path(str(P/'trials-Codex.py'))
sha,pack,save,raw=[R[k]for k in ('sha','pack','save','raw')]
def prior(key):
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:
        d=json.loads(z.read('scope/'+key+'.json'))
        b=z.read('rows/'+d['archive']+'.xz')
        assert sha(b)==d['archive']
        return json.loads(lzma.decompress(b))
def visits(q,out,arms):
    stores,_=R['E']['groups']()
    old=prior('base-visits')
    reference=old['rows']|prior('selected-visits')['rows']
    assert old['inputs']=={n:g for n,(api,g)in stores.items()}
    for arm in arms:
        current=R['R']['observations'](q,arm,stores,False)
        by=R['R']['score'](stores,reference,current)
        if arm in ('base','split'):assert reference==current
        if arm=='selected' and '--reverse'in sys.argv:
            assert current==R['R']['observations'](q,arm,stores,True)
        diff={k:v for k,v in current.items()if v!=reference[k]}
        save(out,'visits-'+arm,diff,dict(program=json.loads((q/'meta.json').read_bytes())[arm],by=by,digest=sha(pack(current))))
        print(arm,by['all'],flush=True)
def main(q,out,mode,arms):
    out.mkdir(exist_ok=True,parents=True)
    if mode=='visits':visits(q,out,arms)
    elif mode=='challenge':runpy.run_path(str(J/'controls-Codex.py'))['main'](q,out,arms)
    else:raise ValueError(mode)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],[a for a in sys.argv[4:]if not a.startswith('--')])
