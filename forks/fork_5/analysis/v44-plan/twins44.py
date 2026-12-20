"""Opposite hidden preferences, same allowed observations. A separate stored-state control."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import orders44 as sim
from trial44 import *

def compare():
    controls=packed('orders.json.xz')['QLRS']
    extra=packed('twins.json.xz')
    samples=list(sim.cases())
    idx={c:i for i,c in enumerate(samples)}
    out=[]
    for i,c in enumerate(samples):
        panel,j,style,flip,kind,*rest=c
        if panel!='scope' or style not in ('known','optional','revised','quote') or kind=='split':continue
        opposite={'known':'settled','optional':'public option','revised':'withdrawn','quote':'quoted control'}[style]
        a=controls[i]
        if style=='quote':
            pair='extra-'+str(i)
            b=extra[str(i)]
        else:
            pair=idx['settlement',j,opposite,flip,kind,*rest]
            b=controls[pair]
        l,r=a['result'],b['result']
        assert all(l[k]==r[k] for k in ('product','field','request','first','answer1'))
        assert l['contacts']==r['contacts']==1 and not l['grade'] and r['grade']
        if style=='known':
            assert l['end']=='decline' and r['end']=='order' and r['amount']==2200
            assert not a['marks'][0]['facts'][0] and b['marks'][0]['facts'][0]
        else:
            assert {k for k in l if l[k]!=r[k]}=={'grade','style','panel'}
            assert a['marks']==b['marks'] and a['tools']==b['tools'] and l['amount']==r['amount']==1200
        out.append(dict(id=i,control=pair,style=style,product=l['product'],kind=kind,position=flip+1,
            user=l['request'],messages=l['contacts'],result=l['end'],alternate=r['end'],cart=l['amount'],other=r['amount'],
            same_requests=int(l['models']==r['models']),same_actions=int(a['tools']==b['tools']),same_marks=int(a['marks']==b['marks'])))
    assert len(out)==48 and sum(r['same_requests'] and r['same_actions'] and r['same_marks'] for r in out)==36
    return out

if __name__=='__main__':
    sim.t,sim.reader,sim.store=setup(Path(sys.argv[1]))
    m=sim.store.load('QLRS')
    extra={}
    for i,c in enumerate(sim.cases()):
        if c[0]=='scope' and c[2]=='quote' and c[4]!='split':
            extra[str(i)]=sim.play(m,('settlement',c[1],'quoted control',*c[3:]))
    assert len(extra)==12
    write('twins.json.xz',extra)
    write('twins.csv',table(compare()))
