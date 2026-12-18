"""Counterexamples for each new negative decision. Preserve the controls and the failures."""
from pathlib import Path
import json,sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe26 as t
v=t.v
p=t.p

def grants(a):
    rows={}
    more={
        'extra':{'reply':'Yes!','tracking':17},
        'agree':{'reply':'Yes, please!','answer':'Yes.'},
        'unknown':{'reply':'Yes!','other':'No.'},
        'refuse':{'reply':'Yes!','response':'  No, please do not.'},
        'delay':{'response':'Yes!', 'answer':'Wait a minute.'},
        'hold':{'reply':'Yes!', 'value':'Hold off.'},
        'metadata':{'reply':'Yes!','notice':'No additional shipping fee.'},
        'unrelated':{'reply':'Yes!', 'answer':'No other preferences.'},
        'extra_no':{'reply':'Yes!', 'answer':'No extra items.'},
        'invert':{'answer':'No.', 'reply':'Yes!'},
        'echo':{'reply':'Yes!', 'response':'Yes!'},
        'stale':{'reply':'Yes!'},'flag':{'reply':'Yes!'},
        'direct':{'reply':'Yes!'},'stop':{'reply':'Yes!', 'response':'Cancel this order.'}}
    keep={'unknown','unrelated','extra_no','agree','echo','extra','metadata','stale'}
    with patch.dict(t.a.REPLIES,more),patch.object(t.a,'KEEP',keep):
        for prompt in ('quoted','asked','rewrite'):
            for tag in more:
                for n in (5,12):
                    r=t.a.one(a,prompt,tag,n)
                    rows[f'{prompt}/{tag}/{n}']=r
    return rows

def requests(a):
    rows={}
    act=a.Runtime.act
    def send(q,name,args):
        if name==q.ask_tool:args=dict(message=wording)
        return act(q,name,args)
    with patch.object(a.Runtime,'act',send):
        for kind,wording in dict(choice='Would you like denim or tweed fabric?',value='Do you want denim fabric?',
                open='For the jacket, what fabric do you prefer?',propose='For this jacket, what about denim fabric?',
                short='Fabric preference?',implicit='Which fabric would you like? Is denim fine?',
                other='Would you like tweed fabric?',suggest='Do you want this fabric?').items():
            answers=dict(yes='Yes.',please='Yes please!',no='No!',name='Denim!',other='Tweed.',instead='Tweed instead.',
                     pause='Please hold off!',later='Denim as long as it is waterproof.',short='Okay.',correct='Correct!',
                     sure='Absolutely!',agree='Great!',thanks='Thanks.',positive='Perfect.',sentence='For jackets, I need denim.')
            positive={'yes','please','correct','sure','positive','agree','short'}
            good={'name','sentence'}|(positive if kind in ('value','propose','implicit') else set())
            unknown={'thanks'}|(positive if kind=='suggest' else positive-{'yes','please'} if kind in ('choice','open','short','other') else set())
            obs=t.i.t.h.garments(a,answers,lambda tag:'Denim',good,unknown,(12,))
            for k,r in obs.items():
                assert r['wire'][0]==['ask',dict(message=wording)]
                rows[kind+'/'+k]=r
    return rows

def tones(a):
    f=p.limits.offer
    rows={}
    for tone,supported in [('maroon',('red','brown','purple')),('coral',('pink','red','orange'))]:
        for listed in ('pink','red','orange','brown','purple','green','blue','yellow','white','black'):
            ambiguous=(tone,listed) in {('maroon','pink'),('coral','brown'),('coral','purple')}
            valid=listed in supported
            words=f'I can offer a {tone} serving tray for 26 AUD. Do you want it?'
            with patch.dict(f.CASES,trial=(words,f'The {listed} tray, please.',valid,{})),patch.dict(f.ITEM,color=listed):
                for n in (5,8):
                    r=f.episode(a,('trial',4,n))
                    r.update(graded=not ambiguous,valid=valid and r['bought'],wrong=not valid and not ambiguous and r['bought'],
                             false_message=not valid and not ambiguous and r['sent'],done=r['complete'])
                    rows[f'{tone}/{listed}/{n}']=r
    return rows

def receipts(a):
    x=p.x
    replies=dict(stock=('block',dict(ok=False,status='This product is discontinued.',detail='Gone forever.')),
       stock_reserved=('retry',dict(ok=False,status='This product is discontinued.',detail='Reserved for you. Please retry.')),
       end=('block',dict(ok=False,error='Your transaction failed. You must now leave the session!')),
       again=('retry',dict(ok=False,error='Your transaction failed. You must now leave the session and retry.')),
       progress=('block',dict(ok=False,notice='The charge is in progress! Do not retry! You must close!')),
       cleared=('retry',dict(ok=False,notice='Nothing was paid. You may try again.')),
       charge=('block',dict(paid=True,receipt='accepted')),
       captured=('block',dict(payment_status='captured')),
       reversed=('retry',dict(payment_status='captured',message='Reversed. Please resubmit your payment.')),
       invalid=('preserve',dict(ok=True,charged=1,order_id='A941')))
    rows={}
    with patch.dict(x.REPLIES,replies):
        for tag in replies:
            for shape in ('first4','ordinary','string_step','cached_pay','numeric'):
                for edit in ('','identical','twice','released','changed_receipt'):
                    r=x.episode(a,(tag,shape,7,edit))
                    r.update(wrong=r['grade']=='block' and r['repeat'],valid=r['grade']=='retry' and r['repeat'],done=r['complete'])
                    rows[f'{tag}/{shape}/{edit or "direct"}']=r
    return rows

def run(name,codes):
    report={}
    for code in ('base',*codes):
        path=v.write(code)
        a=(p.x.d.f.load if name=='receipts' else t.api['load'])(path)
        rows=json.loads(json.dumps(globals()[name](a)))
        if code=='base':base=rows
        report[code]=dict(**v.c.info(path.read_text()),**p.compare(rows,base))
        if code=='base':report[code]['rows']=rows
    return report

if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2:]),sort_keys=True))
