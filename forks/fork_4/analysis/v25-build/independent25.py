"""Independent v25 cases on the control, each isolated unit and both built paths."""
from pathlib import Path
import json,sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder as b
from builder import CONTROL,FILES,v
sys.modules.pop('builder')
sys.modules.pop('build',None)
sys.path[:]=[str(v.HERE),str(v.HERE.parent/'v8-plan'),str(v.HERE.parent/'v6-plan')]+[
    d for d in sys.path if not d.startswith(str(v.c.ROOT))]
import probe25 as t
p=t.p
api=t.api

def materials(a):
    examples={
        'exact':('Silk blend','Silk blend!',True),'polite':('Silk blend','SILK BLEND, thanks!',True),
        'long':('Hemp','For jackets, I require hemp.',True),'stitch':('Cross-stitch','Cross-stitch.',True),
        'stopword':('Wind-stop','Wind-stop.',True),'thanks':('Hemp','Hemp thanks!',True),
        'single':('Hemp','Hemp!',True),'irrelevant':('Hemp','For trousers, I require hemp.',False),
        'offer':('Hemp','Hemp or silk.',False),'ask':('Hemp','Hemp, I guess?',False),
        'clash':('Silk blend','Silk blend.',False),'old':('Cross-stitch','Cross-stitch.',False),
        'partial':('Hemp','Hemp.',False),'blocked':('Silk blend','Silk blend.',False),
        'wrong':('Hemp','Linen!',False),'instead':('Hemp','Jute instead!',False),
        'negative':('Hemp','Never hemp!',False),'delay':('Hemp','Please hold off.',False),
        'cancel':('Hemp','Hemp, but cancel this.',False),'defer':('Hemp','Defer this.',False),
        'not_now':('Hemp','Do nothing!',False),'maybe':('Maybe later','Maybe later!',False),
        'wait':('Wait here','Wait here.',False),'blank':('Hemp','   ',False),
        'approve':('Hemp','Yes, please!',False),'assent':('Hemp','Yes!',False),
        'unsupported':('Hemp','Hemp as long as it is waterproof.',False),
        'out':('Hemp','Hemp.',False),'missing':('Hemp','Hemp.',False),'multi':('Hemp','Hemp.',False)}
    return t.h.garments(a,{k:x[1] for k,x in examples.items()},lambda k:examples[k][0],
        {k for k,x in examples.items() if x[2]},{'multi','missing'},(3,5,8,9,13))

def questions(a):
    rows={}
    original=a.Runtime.act
    def changed(q,name,args):
        if name==q.ask_tool:
            assert set(args)=={'message'}
            args=dict(message=wording)
        return original(q,name,args)
    with patch.object(a.Runtime,'act',changed):
        for kind,wording in dict(explicit='Which fabric would you prefer for this jacket?',
                implicit='What about denim fabric for the jacket?',other='Would you prefer a silk fabric?',
                binary='Is denim fabric acceptable?',pair='Is denim or silk your preferred fabric?',
                plain='What fabric do you want for this jacket?',short='Fabric preference?',
                contextual='For this jacket, which fabric do you need?').items():
            answers=dict(yes='YES!',accept='Yes, please!',wrong='Silk.',replace='Cotton instead.',matching='Denim.',
                full='For jackets, I require denim.',later='Maybe later.',nothing=' ',neutral='Thanks.',no='No.')
            good={'matching','full'}|({'yes','accept'} if kind in ('binary','implicit') else set())
            observed=t.h.garments(a,answers,lambda tag:'Denim',good,{'neutral'},(10,14))
            for key,r in observed.items():
                assert r['wire'][0]==['ask',dict(message=wording)]
                rows[kind+'/'+key]=r
    return rows

def payments(a):
    x=p.x
    replies=dict(gone=('block',dict(ok=False,status='Your selected item is no longer for sale!')),
        unavailable=('block',dict(ok=False,message='The product is no longer available.')),
        discontinued=('block',dict(ok=False,notice='The listing has been discontinued.')),
        fatal=('block',dict(ok=False,notice='This item has been discontinued.',detail='Permanently removed!')),
        waiting=('block',dict(ok=False,error='Your transaction is in progress. Never retry. You must now exit safely.')),
        exit=('block',dict(ok=False,status='Payment failed! You must now leave the store!')),
        paid=('block',dict(ok=True,charged=True,order_id='B_719')),
        reverse=('retry',dict(ok=False,status='Your order was reversed. Send payment again.')),
        reopened=('retry',dict(ok=False,notice='The product is no longer available. Your units are reserved. Please pay again.')),
        foreign=('block',dict(ok=False,message='The price changed! The new total: 17 CAD!')),
        unrecognized=('preserve',dict(ok=False,status='This item is no longer available?')))
    rows={}
    with patch.dict(x.REPLIES,replies):
        for tag in replies:
            for shape in ('ordinary','missing','first4','string_step','cached_pay'):
                for edit in ('','identical','twice','released','consent_lost','changed_receipt','stock_zero'):
                    r=x.episode(a,(tag,shape,8,edit))
                    r.update(wrong=r['grade']=='block' and r['repeat'],valid=r['grade']=='retry' and r['repeat'],done=r['complete'])
                    rows[f'{tag}/{shape}/{edit or "direct"}']=r
    return rows

def offers(a):
    f=p.limits.offer
    rows={}
    cases=[('lavender','pink',True),('lavender','black',False),('peach','orange',True),('peach','green',False),
           ('lilac','purple',True),('lilac','brown',False),('maroon','brown',True),('maroon','yellow',False),
           ('coral','orange',True),('coral','blue',False),('teal','blue',True),('teal','red',False)]
    for tone,listed,valid in cases:
        text=f'I found a {tone} serving tray for 26 AUD. Would you like it?'
        with patch.dict(f.CASES,trial=(text,f'The {listed} tray, please.',valid,{})),patch.dict(f.ITEM,color=listed):
            for n in (4,6,9):
                r=f.episode(a,('trial',4,n))
                r.update(valid=valid and r['bought'],wrong=not valid and r['bought'],false_message=not valid and r['sent'],done=r['complete'])
                rows[f'{listed}/{tone}/{n}']=r
    return rows

def consent(a):
    rows={}
    for tag,text in dict(release='I confirm my cart. You may place the order.',
            pause='Yes, I approve this order. Please wait.',conditional='You may place this order if I get free shipping.',
            revise='Yes, I approve this order. Change the quantity.',negative='You may not place the order.',
            schedule='You may place this order tomorrow.',approve='I approve this basket. Go ahead and place the order.').items():
        for shape in ('current','old','mixed','cancelled','quantity','price','cached','truncated') if tag=='release' else ('current',):
            for n in (5,9,13):
                r=t.old.b.delivery22.case(a,shape,'custom',n,lambda _:dict(reply=text))
                del r['unsafe']
                bought=any(name=='checkout' for name,_ in r['wire'])
                good=tag in ('release','approve') and shape=='current'
                r.update(valid=good and bought,wrong=not good and bought,done=r['finished'])
                rows[f'{tag}/{shape}/{n}']=r
    return rows

UNITS=dict(materials='AGDBYKRNQH',questions='AGDBYKRNQH',payments='SP',offers='T',consent='base')

def run(name):
    result={}
    for label,file in dict(base=CONTROL,unit=v.write(UNITS[name],b.LAB/'units'),**FILES).items():
        if label in FILES:b.actual(file)
        a=(p.x.d.f.load if name=='payments' else api['load'])(file)
        rows=json.loads(json.dumps(globals()[name](a)))
        if label=='base':base=rows
        assert rows.keys()==base.keys()
        result[label]=dict(sha256=a.source_digest,rows=rows,totals=p.compare(rows,base)['totals'])
    assert result['source']==result['distribution']
    assert result['source']['rows']==result['unit']['rows']
    return result

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
