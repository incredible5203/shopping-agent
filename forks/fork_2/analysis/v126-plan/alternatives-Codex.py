"""Probe cache refresh and the payment consequences of two independent restart policies."""
from pathlib import Path
import runpy,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
K=Path(__file__).resolve().parent
A=K.parent
T=runpy.run_path(str(K/'trials-Codex.py'))
R=runpy.run_path(str(K/'replay-Codex.py'))
P=A/'v122-plan'
def build(q,out):
    base=(q/'arms/base.py').read_bytes()
    assert T['V']['sha'](base)==T['PIN']
    s=T['compact'](base.decode())
    once=T['once']
    renew=once(s," and':'not in req and not self.need():self.renewed=tn",":self.renewed=tn")
    local=once(s,"        self.rows_rev+=1\n","        self.rows_rev+=1\n        self.read_cache.clear()\n")
    proof=once(renew,"if pay and msg!='go ahead':self.renewed=tn","if pay and msg!='go ahead' and(':'not in req or self.need()):self.renewed=tn")
    line="        reason=self.spending_hold(lines,payable=True)"
    check="""        if _ga(self,'renewed',-1)==self.msg_used and self.need():
            if not self.one() or _n(lines)!=1 or not all(n==1 and need in self.request and (a:=self.observed_attrs.get(i))and a==_g(self.record(i))and a.get(need.partition(': ')[0])==need.partition(': ')[2]for i in lines for n,need in self.need()):return UNPROVEN
"""
    proved=once(proof,line,check+line)
    return T['T']['write'](out,dict(base=base.decode(),flush=local,renew=renew,proved=proved))
def main(t):
    q=t/'alternative'
    out=t/'probes'
    out.mkdir(exist_ok=True)
    build(t/'proposed',q)
    def task(n):
        if n in ('joint','omission'):file,args=P/'panels-Codex.py',[n,'renew','proved']
        elif n=='mixed':file,args=P/'mixed-Codex.py',['flush','proved']
        else:file,args=__file__,[n]
        with (out/(n+'.log')).open('wb')as f:
            subprocess.run(['python3','-IB',file,q,out,*args],stdout=f,stderr=subprocess.STDOUT,check=True)
        print(n,flush=True)
    task('challenge')
    with ThreadPoolExecutor(2)as pool:list(pool.map(task,['joint','omission','extra','mixed']))
if __name__=='__main__':
    if len(sys.argv)==2:main(Path(sys.argv[1]))
    else:
        t=runpy.run_path(str(A/'v123-plan/trials-Codex.py'))['T']
        x=t['adapt'](A/'v123-plan/replies-Codex.py',[("cases,check=(fresh(),None)if name=='fresh'else prior(name)","cases,check=reference")])
        x['reference']=R['original'](sys.argv[3])
        x['run'](Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],'renew','proved')
