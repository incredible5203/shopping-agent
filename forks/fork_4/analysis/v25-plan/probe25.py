"""Replay each complete reference before comparing any new variant."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate25 as v
sys.path.insert(0,str(v.HERE.parent/'v24-build'))
import independent24 as h
p=h.p
api=h.api
sys.path[:0]=[str(v.HERE),str(v.HERE.parent/'v24-build'),str(v.HERE.parent/'v24-plan')]
import additional24
old=h.h
orig='CFLTG'

def original(name):
    if name.startswith('new-') or name=='additional':
        return v.c.read(v.HERE.parent/'v24-build/out'/(name+'.json'))['source']['rows']
    key=name.removeprefix('built-')
    prefix='selected-' if key in ('new-items','new-prices','new-offers','fresh-product','fresh-payment','fresh-shade','final-opening22') else ''
    data=v.c.read(v.HERE.parent/'v24-plan/out'/(prefix+key+'.json'))
    base=data['base']['rows'] if name in ('buyer','extra-price','extra-shade') else old.original(key)
    return base|data[orig]['changes']

def observe(name,path):
    if name.startswith('new-'):
        tag=name[4:]
        a=(p.x.d.f.load if tag=='prices' else api['load'])(path)
        return getattr(h,tag)(a)
    if name=='additional':
        from unittest.mock import patch
        raw=path.read_bytes()
        def actual(file):
            assert file==path and file.read_bytes()==raw
        with patch.object(h,'CONTROL',path),patch.object(h,'FILES',{'source':path,'distribution':path}),patch.object(h.b,'actual',actual):
            return additional24.run()['base']['rows']
    if name=='buyer':
        import safety24
        return safety24.reply(api['load'](path))
    if name.startswith('extra-'):
        import more24
        tag=name[6:]
        return getattr(more24,tag)((p.x.d.f.load if tag=='price' else api['load'])(path))
    return old.observe(name.removeprefix('built-'),path)

def paired(arms):
    """Retain the first-word pilot alongside the complete question rule on every final panel."""
    pilot='SPAGDBYKRNQT'
    final='SPAGDBYKRNQHT'
    if pilot not in arms and final not in arms:return arms
    units=list(arms)
    if 'AGDBYKRNQ' in units or 'AGDBYKRNQH' in units:
        units.extend(['AGDBYKRNQ','AGDBYKRNQH'])
    return sorted(set(units+[pilot,final]))

def run(name,arms):
    base=original(name)
    result={}
    for code in ('base',*paired(arms)):
        path=v.write(code)
        rows=json.loads(json.dumps(observe(name,path)))
        assert rows.keys()==base.keys()
        if code=='base':assert rows==base,[(k,[f for f in r if r[f]!=base[k].get(f)]) for k,r in rows.items() if r!=base[k]][:3]
        result[code]=dict(**v.c.info(path.read_text()),**p.compare(rows,base))
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))
