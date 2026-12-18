"""Compare against the actual observations of the v26 build and its full trial."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate27 as v
sys.path.insert(0,str(v.HERE.parent/'v26-build'))
import independent26 as i
sys.path.insert(0,str(v.HERE.parent/'v26-plan'))
import negative26 as n
t=i.t
OLD='NJSUQPIXHT'
def original(name):
    if name.startswith('build-'):
        return v.c.read(v.HERE.parent/'v26-build/out'/('new-'+name[6:]+'.json'))['source']['rows']
    prior=v.c.read(v.HERE.parent/'v26-plan/out'/(name+'.json'))
    return (prior['base'].get('rows') or t.original(name))|prior[OLD]['changes']

def observe(name,path):
    if name.startswith('build-') or name in ('extra-grants','extra-requests','extra-receipts','extra-tones'):
        tag=name[6:]
        a=(i.p.x.d.f.load if tag in ('payments','receipts') else t.api['load'])(path)
        return getattr(i if name.startswith('build-') else n,tag)(a)
    return t.observe(name,path)

def run(name,arms):
    base=original(name)
    result={}
    for code in ('base',*arms):
        path=v.write(code)
        d=json.loads(json.dumps(observe(name,path),default=sorted))
        assert d.keys()==base.keys()
        if code=='base':assert d==base,[(k,[f for f in r if r[f]!=base[k].get(f)]) for k,r in d.items() if r!=base[k]][:3]
        result[code]=dict(**v.c.info(path.read_text()),**t.compare(name,d,base))
    return result
if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))
