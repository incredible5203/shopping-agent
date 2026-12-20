"""Cross the residual order condition with delivered questions. Preserve the actual condition list."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cases46 import *
TERMS={
 'empty':[], 'new':['condition: new'], 'wrong key':['age: new'], 'wrong value':['condition: used'],
 'same':['fabric: wool'], 'overlap':['fabric type: new'], 'shared':['fabric: new'],
 'ambiguous':['condition: new','fabric: wool'], 'no mention':['tone: blue'],
 'multiple':['condition: new','tone: blue'], 'unstructured':['new'], 'case':['condition: New'],
 'unverified':['condition: new'], 'duplicate':['condition: new','condition: new'],
 'hyphen':['condition: brand-new'], 'catalog only':['condition: new']}
def design():
    for t,phase,state in itertools.product(TERMS,('first','last','retry'),('clean','already known','two owners','grant','ban','retraction','other delivery','process','free')):
        for kind in (('conflict',) if phase=='retry' else ('conflict','per','named','conditional')):
            yield t,phase,state,kind
def probe(m,c):
    t,phase,state,k=c
    records=d.entries('fabric',['wool','silk'])
    if t=='unverified':
        for r in records:del r['attributes']['condition']
    if t in ('overlap','shared'):
        records.append({'attributes':{TERMS[t][0].split(':')[0]:'new','tone':'blue'}})
    true=m.Loom.send
    def send(o,*a,**kw):
        if not o.msg_used:
            if t!='catalog only':o.request='I need one new mat. '+o.request
            o.items[0].musts=TERMS[t][:]
        r=true(o,*a,**kw)
        assert o.items[0].musts==TERMS[t]
        return r
    with patch.object(m.Loom,'send',send):
        return d.exchange(m,['color','fabric'] if phase=='last' else ['fabric','color'],'fabric',
            'My fabric must be wool.' if k=='conflict' else phrases()[k],records,
            phase=phase,mode='fact' if k=='conflict' else 'blank',state=state)
def series(a):
    m=rel.ex.load(trial(a))
    return [probe(m,c) for c in design()]
if __name__=='__main__':
    data={a:series(a) for a in ('B','CREDP','CREDPJ','CREDPJH','CREDPJHA','CREDPJHAV','CREDPJHAVQ')}
    for a in data:
        print(a,Counter((c[0],c[2],c[3]) for c,x,y in zip(design(),data['B'],data[a],strict=True) if x!=y))
    if '--record' in sys.argv:write('terms.json.xz',data)
    assert packed('terms.json.xz')==data
