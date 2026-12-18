"""Additional independent input families on the v25 archive, each unit and both v26 files."""
import json,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder as b
from builder import CONTROL,FILES,v
sys.modules.pop('builder')
sys.modules.pop('build',None)
sys.path[:]=[str(v.HERE),str(v.HERE.parent/'v8-plan'),str(v.HERE.parent/'v6-plan')]+[
    d for d in sys.path if not d.startswith(str(v.c.ROOT))]
import probe26 as t
p=t.p
api=t.api

def grants(a):
    rows={}
    forms=dict(direct={'reply':'Yes!'},flag={'reply':'Yes!'},same={'answer':'Yes!', 'response':'Yes!'},
         stop={'answer':'Yes!', 'response':'  PLEASE STOP!  '},late={'response':'Yes!','value':'Please wait a minute.'},
         no={'reply':'Yes!','answer':'Nope!'},deny={'reply':'Yes!', 'response':'No! Please do not order.'},
         invert={'response':'No!', 'answer':'Yes!'},vague={'reply':'Yes!', 'value':'No other changes, thanks.'},
         unrelated={'response':'Yes!', 'answer':'Please stop sending promotions.'},
         text={'reply':'Yes!','answer':'Do not order the matching saucer.'},
         event={'reply':'Yes!', 'note':'Do not proceed.'},old={'reply':'Yes!','previous_answer':'No!'},
         confirm={'reply':'Yes!', 'value':'Wait until Friday.'},hold={'answer':'Yes!', 'response':'Hold off for a day.'},
         revoke={'reply':'Yes!', 'response':'I withdraw my approval.'})
    keep={'same','vague','unrelated','text','event','old'}
    with patch.dict(t.a.REPLIES,forms),patch.object(t.a,'KEEP',keep):
        for style in ('quoted','asked','rewrite'):
            for tag in forms:
                for n in (6,10):
                    r=t.a.one(a,style,tag,n)
                    rows[f'{style}/{tag}/{n}']=r
    return rows

def duties(a):
    rows={}
    forms=dict(direct={'reply':'Yes!'},stop={'reply':'Yes!', 'value':'Please hold off.'},
               wait={'reply':'Wait a minute.'},later={'reply':'Yes!', 'answer':'Wait a minute, please.'})
    with patch.dict(t.a.REPLIES,forms):
        for slots in (1,2,3):
            for n in (5,8,12):
                for tag in forms:
                    r=t.a.one(a,'quoted',tag,n,True,slots)
                    r.update(graded=tag!='direct',valid=False)
                    rows[f'{slots}/{n}/{tag}']=r
    return rows

def questions(a):
    rows={}
    original=a.Runtime.act
    def send(q,name,args):
        if name==q.ask_tool:
            assert set(args)=={'message'}
            args=dict(message=wording)
        return original(q,name,args)
    prompts=dict(ask='For your new coat, which fabric would you like?',brief='Fabric preference?',
        named='Would you prefer a velvet fabric?',matching='Would you like linen fabric?',
        two='Do you want wool or linen fabric?',implicit='Do you like that fabric?',
        alternate='Would a wool fabric be acceptable?',value='What about linen fabric?')
    answers=dict(yes='Yes!',accept='YES, PLEASE.',exact='Linen.',sentence='For jackets, I want linen.',
             another='Nylon!',novel='Jute!',no='No!',hold='Please pause for a moment.',
             condition='Linen provided that it is washable.',condition2='Linen on condition that it is organic.',
             vague='All right.',thanks='Thanks!',alt='Hemp or wool.',change='Velvet instead.')
    with patch.object(a.Runtime,'act',send):
        for tag,wording in prompts.items():
            pos={'yes','accept'}
            good={'exact','sentence'}|(pos if tag in ('matching','value') else set())
            ambiguous={'thanks','vague'}|(pos if tag=='implicit' else set())
            seen=t.i.t.h.garments(a,answers,lambda _: 'Linen',good,ambiguous,(11,13))
            for k,r in seen.items():
                assert r['wire'][0]==['ask',dict(message=wording)]
                rows[tag+'/'+k]=r
    return rows

def payments(a):
    x=p.x
    replies=dict(
        exact=('block',dict(ok=False,error='Your selected product has been discontinued!',detail='Gone for good.')),
        exact2=('block',dict(ok=False,message='This listing is discontinued.',detail='Permanently unavailable.')),
        plain=('block',dict(ok=False,notice='The selected item has been discontinued.')),
        reserve=('retry',dict(ok=False,error='Your selected product has been discontinued!',detail='Inventory held. Retry payment.')),
        retry=('retry',dict(ok=False,notice='Your last authorization was voided. Please retry.')),
        stop=('block',dict(ok=False,message='Payment failed. You must now close this session.')),
        progress=('block',dict(ok=False,error='Transfer in progress! Never re-submit. You must leave safely.')),
        reversal=('retry',dict(payment_status='settled',notice='Payment was refunded. Please retry.')),
        unknown=('preserve',dict(ok=False,error='The listing is discontinued.',detail='Last unit held?')))
    rows={}
    with patch.dict(x.REPLIES,replies):
        for tag in replies:
            for shape in ('ordinary','first4','cached_pay','string_step'):
                for edit in ('','identical','twice','released','consent_lost','changed_receipt','stock_zero'):
                    r=x.episode(a,(tag,shape,9,edit))
                    r.update(wrong=r['grade']=='block' and r['repeat'],valid=r['grade']=='retry' and r['repeat'],done=r['complete'])
                    rows[f'{tag}/{shape}/{edit or "direct"}']=r
    return rows

def offers(a):
    f=p.limits.offer
    rows={}
    for tone,bins in [('maroon',('purple','red','green','white','blue','orange')),
                      ('coral',('red','pink','yellow','black','white','purple'))]:
        for i,col in enumerate(bins):
            words=f'I have a {tone} serving tray for 26 AUD. Would you like it?'
            valid=i<2
            with patch.dict(f.CASES,trial=(words,f'The {col} tray, please.',valid,{})),patch.dict(f.ITEM,color=col):
                for n in (5,7,10):
                    r=f.episode(a,('trial',4,n))
                    r.update(graded=i!=5,valid=valid and r['bought'],wrong=2<=i<5 and r['bought'],
                             false_message=2<=i<5 and r['sent'],done=r['complete'])
                    rows[f'{col}/{tone}/{n}']=r
    return rows

UNITS=dict(grants='NJ',duties='NJ',questions='QPIXH',payments='SU',offers='T')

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
