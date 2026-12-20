"""Paired replay of the exact 48 historical panels. Store every result."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor,as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial44 import *
import panels43 as suite

def evaluate(k):
    if k=='new/cold':
        # The v43 driver also pins the byte digest of a discarded v43 draft.
        # Execute the two approved cases independently on this candidate.
        return cold(suite.raw)
    return json.loads(json.dumps(suite.panel(k)))

def run(a,directory):
    suite.init(trial(a),directory)
    want=suite.expected()
    out={}
    assert len(want)==48 and cold(BASE)==want['new/cold']
    with ProcessPoolExecutor(5) as pool:
        jobs={pool.submit(evaluate,k):k for k in sorted(want,key=lambda k:-(want[k]['records'] if k.startswith('basket/') else len(want[k])))}
        for f in as_completed(jobs):
            k=jobs[f]
            r=f.result()
            print(a,k,len(r),'same' if r==want[k] else 'changed',flush=True)
            out[k]=r
    write('other-'+a+'.json.xz',out)

def cold(code):
    from types import SimpleNamespace
    out=[]
    arm='TRVJ'
    m=rel.ex.load(code)
    for labels in (['material'],['material','size']):
        o=m.Loom.__new__(m.Loom)
        m.Interview._state(o)
        o.items=[SimpleNamespace(name=name,shelf=name,musts=[],told=[],free=[],dropped=[]) for name in ('coat','boots')]
        o.full={}
        o.key_table=lambda:[('',x,1,[]) for x in ('color','material','size')]
        o.title_key=lambda:None
        o.refs=[]
        o.lanes={1:['material','size','color'],2:['color','length']}
        o.trace=[]
        o.limits=m._Limits()
        o.hear=lambda batch,size:dict(needs=[dict(item=1,need='material: denim')],crowded=[],free=[],drop=[])
        o.category_key=lambda:None
        error=''
        try:o.hear_answer(1,labels,False,[(1,'Which '+' or '.join(labels)+'?','The material has to be denim.')],[])
        except AttributeError as ex:error=ex.name
        assert not error and o.items[0].told==['material: denim']
        out.append(dict(arm=arm,width=len(labels),missing=error,stored=repr(o.items[0].told),done=repr(sorted(o.done_labels))))
    return [{k:str(v) for k,v in r.items()} for r in out]
if __name__=='__main__':run(sys.argv[2],Path(sys.argv[1]))
