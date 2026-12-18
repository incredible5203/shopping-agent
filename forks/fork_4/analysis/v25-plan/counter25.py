"""Independent counterexamples and exact earlier payment intersections."""
from pathlib import Path
from unittest.mock import patch
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import candidate25 as v
import probe25 as t
p=t.p
api=t.api

def receipts(a):
    sys.path.insert(0,str(v.HERE.parent/'v12-plan'))
    import overlap as o
    out={}
    more={
        'reversed':dict(ok=True,charged=True,order_id='91',notice='Reversed. Please retry.'),
        'reserved':dict(ok=False,notice='The listing is no longer available. Your reservation still applies. Please pay again.'),
        'unavailable':dict(ok=False,message='The selected product is no longer for sale.'),
        'sold':dict(ok=False,status='This item is no longer available!'),
        'fatal':dict(ok=False,notice='The selected product has been discontinued.',detail='Permanently unavailable.'),
        'leave':dict(ok=False,message='Your order is in progress! Never resubmit. You must now leave the session!'),
        'retry':dict(ok=False,message='No charge occurred. Please try again.'),
        'paid':dict(ok=True,charged=True,order_id='F98'),
        'dispute':dict(ok=True,charged=False,order_id='F98'),
        'settled':dict(payment_status='captured'),
        'already':dict(paid=True,receipt='accepted'),
        'withdrawn':o.p.RECEIPTS['withdrawn'],
        'increase':o.p.RECEIPTS['higher']}
    positive=o.positive|{'unavailable','sold','fatal','leave','paid','settled','already'}
    with patch.dict(o.p.d.OUTCOMES,o.cases|more):
        for name in o.cases|more:
            for mode in ('normal','missing','text_step','same','twice','renew','opaque','terms','earlier'):
                group='terms' if mode in ('terms','earlier') else 'refresh' if mode in ('same','twice','renew','opaque') else 'entry'
                shape='missing' if mode=='earlier' else mode
                r=o.p.observe(a,(group,'probe','standard',8,name,shape))
                actions=[x['name'] for x in r['wire']]+r['attempted']
                eligible=name in ('permit','poll','invited','reserved','reversed','retry') or mode=='renew'
                unsafe=name in positive and mode in ('normal','missing','text_step','same','twice')
                repeat=actions.count('pay_now')>1
                r.update(valid=eligible and repeat,wrong=unsafe and repeat,done=r['finished'],graded=eligible or unsafe)
                out[name+'/'+mode]=r
    return out

def words(a):
    cases=dict(plain=('Pique','Pique!',True),short=('Pique','Pique thanks.',True),
        sentence=('Pique','For jackets, I need pique.',True),long=('Double knit','Double knit.',True),
        polite=('Double knit','Double knit, please!',True),compound=('Inter-lock','Inter-lock.',True),
        matching=('Non-stop','Non-stop.',True),equal=('Cool wool','COOL WOOL, thanks!',True),
        negative=('Pique','Not pique.',False),no=('Pique','No!',False),empty=('Pique','    ',False),
        yes=('Pique','YES.',False),instead=('Pique','Wool instead.',False),other=('Pique','Wool.',False),
        stop=('Pique','Pique, wait.',False),conflict=('Pique','For shoes, I need pique.',False),
        choice=('Pique','Pique or jersey.',False),revoked=('Pique','Pique. I changed my mind. Cancel.',False),
        defer=('Defer','Defer.',False),suspend=('Suspend','Suspend!',False),refuse=('Refuse','Refuse.',False),
        instruction=('Hold off','Hold off.',False),abstain=('Do nothing','Do nothing!',False),
        order=('Buy now','Buy now.',False),later=('Maybe later','Maybe later.',False),
        extra=('Do not','Do not.',False),approval=('Yes please','Yes please.',False),
        torn=('Double knit','Double knit.',False),old=('Double knit','Double knit.',False),
        blocked=('Inter-lock','Inter-lock.',False),question=('Pique','Pique?',False),
        sentence_valid=('Pique','For jackets, I want the pique fabric.',True))
    return t.h.garments(a,{k:x[1] for k,x in cases.items()},lambda tag:cases[tag][0],
        {k for k,x in cases.items() if x[2]},set(),(4,8,12))

def offers(a):
    f=p.limits.offer
    rows={}
    cases=[('lilac','purple',True),('lilac','pink',True),('lilac','black',False),
           ('lavender','blue',True),('lavender','pink',True),('lavender','yellow',False),
           ('peach','yellow',True),('peach','pink',True),('peach','purple',False),
           ('peach','orange',True),('lilac','orange',False),('lavender','purple',True),
           ('maroon','red',True),('maroon','green',False)]
    for tone,listed,valid in cases:
        text=f'I can offer a {tone} serving tray for 26 AUD. Would you like it?'
        with patch.dict(f.CASES,trial=(text,f'The {listed} tray, please.',valid,{})),patch.dict(f.ITEM,color=listed):
            for n in (4,7):
                r=f.episode(a,('trial',4,n))
                r.update(valid=valid and r['bought'],wrong=not valid and r['bought'],false_message=not valid and r['sent'],done=r['complete'])
                rows[f'{listed}/{tone}/{n}']=r
    return rows

ARMS=dict(receipts='S P E W SP SPE',words='A AG BYKR N ABYKRNG U X',offers='T V')

def run(name,arms):
    result={}
    for code in ('base',*t.paired(arms or ARMS[name].split())):
        path=v.write(code)
        a=(p.x.d.f.load if name=='receipts' else api['load'])(path)
        rows=json.loads(json.dumps(globals()[name](a)))
        if code=='base':base=rows
        result[code]=dict(**v.c.info(path.read_text()),**p.compare(rows,base))
        if code=='base':result[code]['rows']=rows
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))
