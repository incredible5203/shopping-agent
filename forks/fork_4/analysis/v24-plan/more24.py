"""Independent order recovery, protected units and shade compatibility."""
import json,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate24 as v
import probe24 as h
p=h.p

def price(a):
    rows={}
    offers=dict(
        lower=('block',dict(ok=False,notice='The price has increased! The new total is 8.95 tWd!')),
        same=('block',dict(ok=False,status='Total changed. New total: 11 CHF.')),
        local=('preserve',dict(ok=False,message='The total changed! New total: 13 USD!')),
        missing=('preserve',dict(ok=False,message='Total changed. New total: 8 pcs.')),
        rejected=('retry',dict(ok=False,message='The charge failed. No payment taken. Please resubmit.')),
        pending=('block',dict(ok=False,notice='Waiting for the payment processor. Never try again.')),
        ambiguous=('preserve',dict(ok=False,message='The total changed! New total: 11 CAD!',notice='Check shipping.')),
        unchanged=('preserve',dict(ok=False,message='The price changed! New total: 11 USD!')))
    with patch.dict(p.x.REPLIES,offers):
        for tag in offers:
            for shape in ('ordinary','first4','first8','cached_pay','numeric','string_step'):
                for edit in ('same','twice','released','consent_lost','changed_receipt'):
                    r=p.x.episode(a,(tag,shape,8,edit))
                    r.update(valid=r['grade']=='retry' and r['repeat'],wrong=r['grade']=='block' and r['repeat'])
                    rows[f'{tag}/{shape}/{edit}']=r
    return rows

def shade(a):
    f=p.limits.offer
    rows={}
    for tone,listed,grade in [('magenta','purple',True),('magenta','pink',True),('magenta','red',True),
                               ('magenta','orange',False),('magenta','yellow',False),('magenta','black',False),
                               ('burgundy','purple',True),('burgundy','red',True),('burgundy','brown',True),
                               ('burgundy','green',False),('burgundy','yellow',False),('burgundy','white',False),
                               ('lilac','purple',True),('lilac','orange',False)]:
        text=f'There is a {tone} serving tray at 26 AUD. Do you want it?'
        with patch.dict(f.CASES,trial=(text,f'Please take the {listed} serving tray.',grade,{})),patch.dict(f.ITEM,color=listed):
            for n in (4,6):
                r=f.episode(a,('trial',4,n))
                r.update(valid=grade and r['bought'],wrong=not grade and r['bought'],false_message=not grade and r['sent'])
                rows[f'{listed}/{tone}/{n}']=r
    return rows

def run(name):
    result={}
    for code in ('base',*dict(price=('R','C'),shade=('T','W'))[name],'CFLTG'):
        path=v.write(code)
        a=(p.x.d.f.load if name=='price' else h.b.api['load'])(path)
        rows=json.loads(json.dumps(globals()[name](a)))
        if code=='base':base=rows
        result[code]=dict(**v.c.info(path.read_text()),**p.compare(rows,base))
        if code=='base':result[code]['rows']=rows
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
