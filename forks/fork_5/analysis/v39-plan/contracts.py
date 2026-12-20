"""Stress the role/argument stage without executing any terminal action. Recheck review matrices separately."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from store import *
import patches
def compare():
    for key in ('f_ends','f_all','f_stalled'):
        saved=json.loads((B/(key+'.json')).read_bytes())
        m=load('B')
        for p in saved[0]['patches']:getattr(patches,p)(m)
        for r in saved:
            x=h.run_one(r['scenario'],stub=r['stub'],module=m,source=str(A))
            assert all(x[k]==r[k] for k in ('grade','reason','steps','messages','final','model_calls','events','crashes')),(key,x,r)
        print(key,len(saved),'identical',flush=True)
def inspect(m,kind):
    o=m.Loom.__new__(m.Loom)
    name='CloseVisit'
    o.roles=dict(buy=name,refuse=name)
    y,n=('commit','pass') if kind!='unfamiliar' else ('ship','abandon')
    arg='choice'
    props={arg:dict(type='string',enum=[n,y],description=y+' or '+n+'.')}
    schema=dict(type='object',properties=props,required=[arg],additionalProperties=False)
    text=f'Close the session: {y} places the order, {n} ends without an order.'
    if kind=='reversed':text=f'Close the session: {n} places the order, {y} ends without an order.'
    if kind=='contradiction':props[arg]['description']='The selected value only previews shipping.'
    if kind=='free-form':del props[arg]['enum']
    if kind=='extra':props['note']=dict(type='string')
    if kind=='open':del schema['additionalProperties']
    if kind=='preview':text='Preview the order.'
    if kind=='alias':o.roles['cart']=name
    fn=dict(name=name,parameters=schema,description=text)
    o.tools=[dict(function=fn)]*(2 if kind=='duplicate' else 1)
    o.schemas={name:schema}
    if kind=='model swap':y,n=n,y
    if kind=='same':n=y
    if kind=='out of domain':n='pause'
    b=dict(roles=dict(o.roles),buy_args={arg:y},refuse_args={arg:n})
    o.split_ends(b)
    return b.get('buy_args',{}).get(arg,''),b.get('refuse_args',{}).get(arg,'')
def contracts():
    rows=[]
    for arm in ('B','S','QA','bypass'):
        m=load(arm if arm!='bypass' else 'B')
        if arm=='bypass':patches.ends(m)
        for kind in ('plain','unfamiliar','model swap','same','out of domain','reversed','contradiction','free-form','extra','open','preview','alias','duplicate'):
            y,n=inspect(m,kind)
            rows.append(dict(arm=arm,case=kind,positive=int(kind in ('plain','unfamiliar')),buy=y,refuse=n))
    write('contracts.csv',rows)
if __name__=='__main__':contracts();compare()
