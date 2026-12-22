"""Run local controls against the v124 archive. Save complete logs and abort on a failing worker."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import runpy,subprocess as sp,sys,json
K=Path(__file__).resolve().parent
A=K.parent
N,L,P=[A/f'v{i}-plan'for i in (124,123,122)]
def run(t,names):
    q=t/'decision'
    z=t/'checked'
    z.mkdir(exist_ok=True)
    h=t/'subsequent'
    h.mkdir(exist_ok=True)
    def task(n,file,*args):
        with (z/(n+'.log')).open('wb')as out:
            sp.run(['python3','-IB',file,*args],stdout=out,stderr=sp.STDOUT,check=True)
        print(n,flush=True)
    def one(n):
        if n in ('entry','orders','more','edge','transfer','tariffs','validation'):return task(n,__file__,q,z,'--order',n)
        if n=='money':return task(n,K/'money-Codex.py',q,z,'share','terms','hold','reply','exact','combined')
        if n=='relations':return task(n,K/'relations-Codex.py',q,z,'combined','share')
        if n=='mixed':
            task(n,P/'mixed-Codex.py',q,z,'combined','share')
            return task('isolated',K/'isolated-Codex.py',q,z)
        if n in ('air','conditions','joint','omission','transition'):return task(n,P/'panels-Codex.py',q,z,n,'share','combined')
        if n in ('cross','merchants'):return task(n,P/(n+'-Codex.py'),q,z,'share','combined')
        if n=='retry':return task(n,P/'retry-Codex.py',q,z)
        if n=='controls':return task(n,N/'controls-Codex.py',q,z,'stale','timing','expiry','resources')
        if n=='peer':return task(n,A/'v59-build/team-Codex.py',q/'arms/combined.py',t/'private')
        if n in ('full','dialogue','approval','screen','constraints','products','revisions'):
            return task(n,N/'history-Codex.py',q,h,n)
        if n=='watch':return task(n,K/'watch-Codex.py',q,z)
        arms=['share','terms','hold','reply','exact','combined']if n in ('separate','language','shifts','fresh','transfer2','reserve','independent')else['share','combined']
        task(n,K/'replies-Codex.py',q,z,n,*arms)
        if n=='challenge':
            one('joint')
            one('omission')
    if not names or 'prepare'in names:
        ref=json.loads((A/'v124-build/history-Codex.json').read_bytes())['programs']
        ref['selected']=json.loads((q/'meta.json').read_bytes())['combined']
        (h/'arms').mkdir(exist_ok=True)
        for tag,p in [('base',A.parent/'agent_v122.py'),('base110',A.parent/'agent_v110.py'),('selected',q/'arms/combined.py')]:
            (h/f'arms/{tag}.py').write_bytes(p.read_bytes())
        (h/'meta.json').write_text(json.dumps(ref,sort_keys=True,indent=1)+'\n')
        names=[n for n in names if n!='prepare']if names else 'full dialogue mixed relations separate challenge controls independent language shifts fresh transfer2 reserve screen products approval constraints revisions entry tariffs validation more orders transfer edge money extra wording holdout unseen negation ceiling air conditions cross transition merchants retry peer'.split()
    with ThreadPoolExecutor(6)as pool:list(pool.map(one,names))
    if 'mixed'in names and 'shifts'in names and 'watch'not in names:one('watch')
def order(q,z,name):
    x=runpy.run_path(str(N/'entry-Codex.py'))
    r=runpy.run_path(str(K/'replies-Codex.py'))
    x['main'].__globals__.update(cases_for=r['original'],V=r['V'])
    x['main'](q,z,name,'share','combined')
if __name__=='__main__':
    if '--order'in sys.argv:order(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[4])
    else:run(Path(sys.argv[1]),sys.argv[2:])
