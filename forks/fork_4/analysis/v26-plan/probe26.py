"""Reproduce the v25 build or a pinned prior panel before varying its input."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate26 as v
sys.path.insert(0,str(v.HERE.parent/'v25-build'))
import independent25 as i
sys.path[:0]=[str(v.HERE),str(v.HERE.parent/'v25-build'),str(v.HERE.parent/'v25-plan')]
import boundaries25 as b, authorization25 as a, counter25 as c, questions25 as q, prompt25 as h
p=i.p
api=i.api
t=i.t
OLD='SPAGDBYKRNQHT'
SPECIAL=dict(offers=c.offers,words=c.words,receipts=c.receipts,prompt=h.prompts)
SPECIAL['final-questions']=q.questions
BUILD={k:getattr(i,k) for k in i.UNITS}
BUILD.update(duties=b.duties,owners=b.owners,opening=b.opening,authorization=a.observe)

def original(name):
    if name.startswith('physical-'):
        return v.c.read(v.HERE.parent/'v25-build/out'/('new-'+name[9:]+'.json'))['source']['rows']
    prior=v.c.read(v.HERE.parent/'v25-plan/out'/(name+'.json'))
    return (prior['base'].get('rows') or t.original(name))|prior[OLD]['changes']

def observe(name,path):
    if name.startswith('physical-'):
        key=name[9:]
        load=p.x.d.f.load if key=='payments' else api['load']
        return BUILD[key](load(path))
    if name in SPECIAL:
        return SPECIAL[name]((p.x.d.f.load if name=='receipts' else api['load'])(path))
    return t.observe(name,path)

def compare(name,rows,base):
    if name=='physical-owners':
        assert rows==base
        return dict(changes={},totals=dict(n=len(base),edited=sum(r['edited'] for r in rows.values())))
    return p.compare(rows,base)

def run(name,arms):
    base=original(name)
    result={}
    for code in ('base',*arms):
        path=v.write(code)
        d=json.loads(json.dumps(observe(name,path),default=sorted))
        assert d.keys()==base.keys()
        if code=='base':assert d==base,[(k,[f for f in r if r[f]!=base[k].get(f)]) for k,r in d.items() if r!=base[k]][:3]
        result[code]=dict(**v.c.info(path.read_text()),**compare(name,d,base))
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))
