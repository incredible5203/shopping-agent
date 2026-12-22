"""Exercise novel sequences, then replay each earlier control against the same seller and grading function."""
from pathlib import Path
import runpy,sys,json,zipfile,lzma
K=Path(__file__).resolve().parent
A=K.parent
V=runpy.run_path(str(K/'trials-Codex.py'))
R,T=V['R'],V['T']
def prior(name):
    new=name in ('challenge','wording')
    with zipfile.ZipFile(A/('v122-plan'if new else'v121-plan')/'observations-Codex.zip')as z:
        card=json.loads(z.read(('limit/'if new else'bounded/')+name+'.json'))
        blob=z.read('rows/'+card['archive']+'.xz')
        assert R['sha'](blob)==card['archive']
        d=json.loads(lzma.decompress(blob))
    return d['inputs'],d['rows']['combined'if new else'selected']
def fresh():
    cases,_=prior('challenge')
    pay='You may pay now.'
    hold='I approve, hold on.'
    tag='The next reply is wording for my label.'
    cross=[
        ('may',['May I approve and pay now?'],'hold'),
        ('consent-question',['Can I approve?'],'hold'),
        ('simple',['Should I pay?'],'hold'),
        ('reconsider',['I need to decide.'],'hold'),
        ('negative',['I did not give permission.'],'hold'),
        ('denial',["I didn't give permission."],'hold'),
        ('hesitation',[hold],'hold'),
        ('pause',['I approve. Not yet.'],'hold'),
        ('resume',[hold,pay],'buy'),
        ('consent-after-question',['Can I approve?',pay],'buy'),
        ('question-after-consent',[pay,'May I pay now?'],'hold'),
        ('defer-first',['Please wait. I approve. Please pay now.'],'buy'),
        ('defer-last',['I approve. Please wait!'],'hold'),
        ('late-explicit',['I approve, you may pay.'],'buy'),
        ('double',['I approve and you may pay now.'],'buy'),
        ('punctuation',['I approve! Please pay now.'],'buy'),
        ('other-verb',['I approve and authorize checkout.'],'buy'),
        ('case',['  YOU  CAN GO AHEAD! '],'buy'),
        ('seller',[dict(reply=pay,role='merchant')],'hold'),
        ('lost',[dict(reply=pay,sent=False)],'hold'),
        ('quoted',['The merchant said “I approve and authorize payment.”'],'hold'),
        ('label',[tag,pay],'hold'),
        ('tag-then-approve',[tag,hold,pay],'buy'),
        ('cost',['How much is delivery?'],'hold'),
        ('future',['I will approve tomorrow.'],'hold'),
        ('new-strict',['Yes, if the total is under 503 US cents.'],'strict'),
        ('condition',['I withdraw my prior condition. Yes, if the total is at most 504 US cents.'],'lift'),
        ('waiver',['I waive my checkout limit. Please pay now.'],'lift'),
        ('decline',['I do not authorize payment.'],'hold'),
        ('negative-conjunction',['I approve but please wait.'],'hold'),
        ('unsafe-short',['Go ahead?'],'hold'),
        ('new-limit',['Yes, if the total is at most 502 US cents.'],'strict')]
    result={}
    for key,c in cases.items():
        if not key.startswith('genuine/'):continue
        for tag,tail,condition in cross:
            seq=c['answers'][:-1]+tail
            delta=c['fee_change']
            expected=condition=='lift'or condition=='strict'and delta<0 or condition=='buy'and delta<=0
            result[tag+'/'+key.split('/',1)[1]]=dict(c,answers=seq,prompts=[c['prompts'][0]]*len(seq),pay=expected)
    return result
def run(q,out,name,*arms):
    cases,check=(fresh(),None)if name=='fresh'else prior(name)
    modes=('base',*arms)
    assert not set(modes)&{'joined','always','bounded','both','tag'}
    env=T['adapt'](T['P']/'ceiling-Codex.py',[
        ("('base','joined','always','bounded','tag','both')",repr(modes)),
        ("arm='base'if mode=='base'else'joined'","arm=mode"),
        ("    results={};summary={}","    cases=expanded\n    results={};summary={}"),
        ("out,'ceiling'","out,"+repr(name))])
    env['expanded']=cases
    env['main'](q,out)
    d=R['raw'](out/(name+'-Codex.json.xz'))
    if check is not None:assert d['rows']['base']==check,name
    if 'share'in arms:assert d['rows']['share']==d['rows']['base']
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
