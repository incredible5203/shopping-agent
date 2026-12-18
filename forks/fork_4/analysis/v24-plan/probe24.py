"""Replay the exact baseline before testing an isolated or combined intervention."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate24 as v
sys.path.insert(0,str(v.HERE.parent/'v23-build'))
import independent23 as b
p=b.p
sys.path.insert(0,str(v.HERE.parent/'v23-plan'))
import fresh23 as f
OLD='CNSELYTFHIK'

def original(name):
    if name.startswith('new-'):
        return v.c.read(v.HERE.parent/'v23-build/out'/(name+'.json'))['source']['rows']
    d=v.c.read(v.HERE.parent/'v23-plan/out'/(name+'.json'))
    base=d['base']['rows'] if name.startswith('fresh-') else p.original(name[6:])
    return base|d[OLD]['changes']

def observe(name,path):
    source,tag=name.split('-',1)
    if source=='final':return p.observe(tag,OLD,path)
    a=(p.x.d.f.load if tag in ('prices','payment') else b.api['load'])(path)
    return getattr(b if source=='new' else f,tag)(a)

def run(name,arms):
    base=original(name)
    report={}
    for code in ('base',*arms):
        path=v.write(code)
        rows=json.loads(json.dumps(observe(name,path)))
        assert rows.keys()==base.keys()
        if code=='base':
            assert rows==base,[(k,[f for f in r if r[f]!=base[k].get(f)]) for k,r in rows.items() if r!=base[k]][:3]
        report[code]=dict(**v.c.info(path.read_text()),**p.compare(rows,base))
    return report

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))
