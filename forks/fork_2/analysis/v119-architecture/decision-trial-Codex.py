"""Keep payment authorization distinct from preparation, literal text and product proof."""
from pathlib import Path
import runpy,sys,json,hashlib
from multiprocessing import get_context
K=Path(__file__).resolve().parent
S=runpy.run_path(str(K/'effects-Codex.py'))
one,P=S['one'],S['P']
def source(s,features):
    s=S['source'](s,features)
    if 'duty'in features:
        s=one(s,r"\. wait for my approval\.?',' '.join(self.request.lower().split())):",r"\. (wait for my approval|i must sign off first)\.?',' '.join(self.request.lower().split())):")
    if 'explicit' in features:
        a="            context=self.approval_context()\n            permission=_ga(self,PERMIT,None)"
        s=one(s,a,"            explicit=explicit or _s(r'\\. i must sign off first\\.?$',self.request,_i)\n"+a)
    if 'pause' in features:
        s=S['S']['source'](s,['stop'])
        s=one(s,"                self.cancelled_order=txt[:300]\n                self.cart_pause=True\n            waived=", "                self.mandate='stop'\n                self.cart_pause=True\n            waived=")
    return s
ARMS=['explicit','both_duty','explicit_duty','explicit_duty_check','pause','explicit_duty_pause','joined_explicit_duty']
def generate(q):
    meta=json.loads((q/'meta.json').read_text())
    for arm in ARMS:
        b=source((q/'arms'/('joined.py' if 'joined'in arm else 'compact.py')).read_text(),arm.split('_')).encode()
        compile(b,'trial.py','exec')
        (q/'arms'/f'{arm}.py').write_bytes(b)
        meta[arm]=dict(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b),room=899999-len(b))
        print(arm,meta[arm],flush=True)
    (q/'meta.json').write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
def run(arm):
    M['run'](q,out,arm)
    R['run'](q,out,arm)
if __name__=='__main__':
    q,out=map(Path,sys.argv[1:3])
    generate(q)
    M=runpy.run_path(str(P/'panels-Codex.py'))
    R=runpy.run_path(str(P/'revisions-Codex.py'))
    records=M['E']['groups']()
    M['E']['groups']=lambda:records
    with get_context('fork').Pool(4)as pool:pool.map(run,ARMS,chunksize=1)
    runpy.run_path(str(P/'timing-Codex.py'))['main'](q,out,*ARMS)
