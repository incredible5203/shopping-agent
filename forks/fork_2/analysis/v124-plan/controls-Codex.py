"""Replay both archived reply sets with the original graders and verified v123 rows."""
from pathlib import Path
import runpy,sys,zipfile
K=Path(__file__).resolve().parent
X=runpy.run_path(str(K/'entry-Codex.py'))
V=X['V']
P=K.parent/'v123-plan'
D=runpy.run_path(str(P/'replies-Codex.py'))
T=D['T']
def main(q,out,*names):
    for name in names:
        if name=='stale':
            runpy.run_path(str(P/'diagnostics-Codex.py'))['witnesses'](q,out)
            continue
        if name=='timing':
            env=T['adapt'](T['P']/'timing-Codex.py',[("P['raw'](K.parent/f'v118-plan/final/{title}-Codex.json.xz')","expected(title)"),("prev['rows']['selected']","prev['rows']['combined']")])
            env['expected']=X['original']
            env['main'](q,out,'share','combined')
            continue
        if name in ('resources','expiry'):
            runpy.run_path(str(P/'controls-Codex.py'))['main'](q,out,'entry'if name=='resources'else name)
            continue
        section='last' if name=='separate'else'choice'
        key=section+'/'+('fresh'if name=='separate'else name)
        with zipfile.ZipFile(V['archive'])as z:d=V['raw'](z,key)
        env=T['adapt'](P/'replies-Codex.py',[("cases,check=(fresh(),None)if name=='fresh'else prior(name)","cases,check=reference")])
        env['reference']=d['inputs'],d['rows']['combined']
        env['run'](q,out,name,'share','combined')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
