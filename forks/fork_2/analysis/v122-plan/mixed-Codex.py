"""Compare every observable in mixed visits with the locked v121 treatment."""
from pathlib import Path
import runpy,sys,json,lzma,zipfile
K=Path(__file__).resolve().parent
P=K.parent/'v121-plan'
R=runpy.run_path(str(P/'replay-Codex.py'))
def main(q,out,*arms):
    old=R['prior']('base-visits')['rows']|R['prior']('selected-visits')['rows']
    with zipfile.ZipFile(P/'observations-Codex.zip')as z:
        card=json.loads(z.read('bounded/visits-selected.json'))
        data=z.read('rows/'+card['archive']+'.xz')
        assert R['sha'](data)==card['archive']
        control=old|json.loads(lzma.decompress(data))
    assert len(control)==3880 and R['sha'](R['pack'](control))==card['digest']
    stores,_=R['R']['E']['groups']()
    for arm in arms:
        current=R['R']['R']['observations'](q,arm,stores,arm=='joined')
        by=R['R']['R']['score'](stores,control,current)
        diff={k:v for k,v in current.items()if v!=control[k]}
        R['save'](out,'mixed-'+arm,diff,dict(program=json.loads((q/'meta.json').read_bytes())[arm],by=by,digest=R['sha'](R['pack'](current))))
        print(arm,by['all'],flush=True)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
