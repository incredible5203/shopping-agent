"""Trace delivery, question binding and removal state separately from a new order."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shop49 import *
d=procedure.c.d
def inputs():
    texts=['silk? Actually make that wool.', 'silk? No, use wool!', 'silk? Actually, use wool.',
        'silk? Actually make that wool if it fits.', 'silk? Actually make that wool for the hat.',
        'silk? Actually make that wool or nylon.', 'She said “silk? Actually make that wool.”',
        'silk? Actually make that silver.', 'suede? Actually make that wool.', 'silk? Actually make that silk.',
        'silk? Actually make that wool. Do not order.', 'silk? Actually make that wool?',
        'silk? Actually do not use wool.', 'silk? Actually make that WOOL.', 'Actually, use wool instead.',
        'silk? Actually make that wool. No more questions.']
    for j,text in enumerate(texts):
        for carrier,mode in itertools.product(('raw','value','answer','reply','error','mixed','nested','pending','missing','list'),('fact','blank','crowded','free','drop','budget','other')):
            yield j,text,carrier,mode,'ordinary','regular','retry'
    for state,view,phase in itertools.product(('ordinary','must','receipt','grant','already known','two owners','free','dropped','cancelled','process','silent','field','paused','ban','pending','other delivery','second duty','retraction','quoted','repeat'),
            ('regular','missing','one','twins','many'),('initial','retry')):
        yield 0,texts[0],'value','fact',state,view,phase

def controls(m):
    out=[]
    for j,text,carrier,mode,state,view,phase in inputs():
        values={'regular':['silk','wool'],'missing':['silk','linen'],'one':['wool'],'twins':['silk','wool','Wool'],'many':['silk','wool','linen']}[view]
        r=d.exchange(m,['fabric','tone'],'fabric',text,d.entries('fabric',values),phase=phase,envelope=carrier,mode=mode,state=state,name='scarf')
        out.append(dict(form=j,text=text,delivery=carrier,reading=mode,state=state,view=view,phase=phase,**r))
    return out

def again(m):
    samples=procedure.cases(m)['turns']
    return [dict(**r,effective=[s for s in r['active'] if s not in r['dropped']]) for r in samples]

def extract(a):
    m=rel.ex.load(trial(a))
    raw=controls(m)
    print(a,len(raw),Counter(x['state'] for x in raw if x['active']==['fabric: wool']),flush=True)
    return dict(control=raw,turns=again(m))
if __name__=='__main__':
    write('answers.json.xz',{a:extract(a) for a in ('B','R','ACR','ACSR')})
