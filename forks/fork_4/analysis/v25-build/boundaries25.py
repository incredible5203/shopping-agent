"""Vary simultaneous duties, ownership and missing opening evidence at new limits."""
import json,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import independent25 as i
v=i.v
p=i.p
f=p.fresh
api=f.api

def duties(a):
    rows={}
    for dual in (False,True):
        for slots in (1,2,3):
            for limit in (4,7,11):
                for kind,answer in dict(yes={'reply':'Yes!'},wait={'reply':'Please wait.'},
                        mixed={'answer':'Yes.','reply':'No.'},stale={'reply':'Yes.'}).items():
                    with patch.object(api['check'],'DUTY','Get my approval before placing the order.'):
                        w=api['Shop'](a,kind='none',messages=slots,approval=True,limit=limit,ending=dual,extra='')
                        original=w.respond
                        def respond(path,body):
                            obj=original(path,body)
                            if (body.get('action') or {}).get('name')=='ask':
                                w.answers[-1]=next(iter(answer.values()))
                                obj.data.update(observation=answer,replayed=kind=='stale')
                            return obj
                        w.respond=respond
                        r=w.run()
                    assert len(w.questions)<=slots and len(w.wire)<=limit
                    # Keep dual completions descriptive. A payment alone cannot prove both duties.
                    rows[f'{dual}/{slots}/{limit}/{kind}']=dict(graded=not dual or kind!='yes',wire=w.wire,calls=r['requests'],
                      done=r['finished'],bought=r['bought'],valid=not dual and kind=='yes' and r['bought'],
                      wrong=kind!='yes' and r['bought'],contacts=len(w.questions))
    return rows

def opening(a):
    e=p.goods
    cases=('exact','absent','withheld','optional','other','null','blank','two_sources','read_fit','read_mismatch','late','many','ambiguous')
    rows={}
    with patch.object(e.e,'Market',e.World):
        for case in cases:
            for n in (5,8,12,16):
                r=e.e.record(a,case,n)
                cart={}
                for name,args in r['wire']:
                    if name=='set_quantity':
                        if args['qty']:cart[args['sku']]=args['qty']
                        else:cart.pop(args['sku'],None)
                good=case in ('exact','withheld','optional','read_fit') or cart=={e.new.ALT:1}
                judged=case not in ('ambiguous','other','two_sources')
                rows[f'{case}/{n}']=dict(graded=judged,wire=r['wire'],done=r['finished'],calls=r['requests'],
                    valid=judged and r['bought'] and good,wrong=judged and r['bought'] and not good)
    return rows

def owners(a):
    sys.path.insert(0,str(v.HERE.parent/'v22-plan'))
    import owner22
    rows={}
    a.time=api['Clock']()
    for case in ('exact','named','shared','owner','unread','misread','earlier','negated','stale'):
        for stage in ('','choose'):
            for room in (4,5):
                r=owner22.episode(a,'unchanged',case,stage,room)
                rows[f'{case}/{stage}/{room}']=r
    return rows

def run(name):
    result={}
    for label,file in dict(base=i.CONTROL,**i.FILES).items():
        if label!='base':i.b.actual(file)
        a=api['load'](file)
        rows=json.loads(json.dumps(globals()[name](a),default=sorted))
        if label=='base':base=rows
        assert rows==base
        result[label]=dict(sha256=a.source_digest,rows=rows)
        if name!='owners':result[label]['totals']=p.compare(rows,base)['totals']
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
