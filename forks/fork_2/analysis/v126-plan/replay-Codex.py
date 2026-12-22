"""Exercise all entry, conversation, product, cost and seller controls against the v125 baseline."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import runpy,subprocess as sp,sys,json,zipfile
K=Path(__file__).resolve().parent
A=K.parent
P,N,L,B=[A/f'v{i}-plan'for i in (125,124,123,122)]
V=runpy.run_path(str(P/'evidence-Codex.py'))
def original(name):
    with zipfile.ZipFile(V['archive'])as z:d=V['rows'](z,'final/'+name)
    return d['inputs'],d['rows']['base']|d['rows']['combined']
orders='entry orders more edge transfer tariffs validation'.split()
answers='challenge extra ceiling wording holdout unseen separate language independent shifts reserve fresh transfer2 negation'.split()
history='full dialogue screen products approval constraints revisions'.split()
def single(q,z,n):
    if n=='watch':
        x=runpy.run_path(str(P/'watch-Codex.py'))
        x['R']['original']=original
        x['main'](q,z)
    elif n in orders:
        x=runpy.run_path(str(N/'entry-Codex.py'))
        x['main'].__globals__.update(cases_for=original,V=V)
        x['main'](q,z,n,'share','combined')
    elif n in answers:
        t=runpy.run_path(str(L/'trials-Codex.py'))['T']
        x=t['adapt'](L/'replies-Codex.py',[("cases,check=(fresh(),None)if name=='fresh'else prior(name)","cases,check=reference")])
        x['reference']=original(n)
        x['run'](q,z,n,'share','combined')
    else:raise KeyError(n)
def run(t,names):
    q=t/'proposed'
    z=t/'new'
    h=t/'history'
    for d in (z,h):d.mkdir(exist_ok=True)
    def task(n,file,*args):
        with (z/(n+'.log')).open('wb')as out:
            sp.run(['python3','-IB',file,*args],stdout=out,stderr=sp.STDOUT,check=True)
        print(n,flush=True)
    if not names or 'prepare'in names:
        ref=json.loads((A/'v125-build/history-Codex.json'if (A/'v125-build/history-Codex.json').exists()else A/'v124-build/history-Codex.json').read_bytes())['programs']
        ref['selected']=json.loads((q/'meta.json').read_bytes())['combined']
        (h/'arms').mkdir(exist_ok=True)
        for tag,p in [('base',A.parent/'agent_v122.py'),('base110',A.parent/'agent_v110.py'),('selected',q/'arms/combined.py')]:
            data=p.read_bytes()
            assert V['sha'](data)==ref[tag]['sha256']
            (h/f'arms/{tag}.py').write_bytes(data)
        (h/'meta.json').write_bytes(V['pack'](ref))
        names=[n for n in names if n!='prepare']if names else ['full','dialogue','mixed','challenge','merchants','cross',*history[2:],*orders,*answers[1:],'controls','money','retry','air','conditions','transition','watch','changes','relations','peer','direction']
    def one(n):
        if n in history:return task(n,N/'history-Codex.py',q,h,n)
        if n in ('merchants','cross','direction'):
            return task(n,(K if n=='direction'else B)/(n+'-Codex.py'),q,z,'share','blind','empty','stock','growth','case','combined')
        if n in ('air','conditions','joint','omission','transition'):return task(n,B/'panels-Codex.py',q,z,n,'share','combined')
        if n=='retry':return task(n,B/'retry-Codex.py',q,z)
        if n=='controls':return task(n,N/'controls-Codex.py',q,z,'stale','timing','expiry','resources')
        if n=='peer':return task(n,A/'v59-build/team-Codex.py',q/'arms/combined.py',t/'private')
        if n=='money':return task(n,P/'money-Codex.py',q,z,'share','combined')
        if n=='changes':return task(n,P/'revisions-Codex.py',q,z)
        if n=='relations':return task(n,K/'relations-Codex.py',q,z,'combined','share','case','growth')
        if n=='mixed':
            task(n,B/'mixed-Codex.py',q,z,'combined','share')
            return task('isolated',K/'isolated-Codex.py',q,z)
        task(n,__file__,q,z,'--single',n)
        if n=='challenge':
            one('joint')
            one('omission')
    with ThreadPoolExecutor(5)as pool:list(pool.map(one,names))
if __name__=='__main__':
    if '--single'in sys.argv:single(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[4])
    else:run(Path(sys.argv[1]),sys.argv[2:])
