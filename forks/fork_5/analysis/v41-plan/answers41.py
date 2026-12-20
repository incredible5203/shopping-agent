"""Replay actual send and hearing transitions against controlled payload and delivery variants."""
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial41 import *
TEXTS={
    'standard':'One question at a time.',
    'equivalent':'JUST ONE THING AT A TIME, PLEASE!',
    'other':'Could you take those separately?',
    'turns':'Please ask the questions in turn.',
    'split':'Split them up for me, please.',
    'first':'One question at a time, please. Ask me the first one on its own.',
    'paraphrase':'Let me deal with these in sequence.',
    'not a reply':'Your example was “one question at a time.”',
    'negative':'Do not ask the questions in turn.',
    'withdraw':'One question at a time. Cancel my order.',
    'answer':'One question at a time. I want silk.',
    'free':'No preference, you decide.',
    'ambiguous':'What are you asking?',
    'approval':'I approve that amount.',
    'item':'Split them up for me, please. I need two packages.',
    'questions':'Split the questions up.',
    'separate answer':"Please split those up, I'd rather answer them separately.",
    'priority':'Could we take your questions in turn, with just the first now?',
    'package':'Please split them up.',
    'code':'ONE',
    'rejection':'Ask no more questions.',
}
def variants():
    for key in TEXTS:yield key,'value','blank','normal'
    for envelope in ('string','answer','reply','error','status','partial','list','failure','metadata','nested','pending','empty'):
        yield 'standard',envelope,'blank','normal'
    for mode in ('fact','other','crowded','free','budget','drop','malformed','contradiction'):
        yield 'standard','value',mode,'normal'
    for k in ('late','routine','reserved','silent','contact','cancelled','field','spent','one','three','first single','multi','different label','denial','revoked','example','condition','pressure','pending','buyer grant','second duty','condition late','relative','earlier reply','duplicate','paused','receipt','approved','delivery'):
        yield 'standard','value','blank',k

def send(m,text,envelope='value',mode='blank',state='normal'):
    o=m.Loom.__new__(m.Loom)
    m.Interview._state(o)
    o.env=SimpleNamespace(finished=False,step=2,broke=False)
    o.items=[SimpleNamespace(name=x,shelf=x,told=[],musts=[],free=[],dropped=[]) for x in (['mat','rug'] if state=='multi' else ['mat'])]
    o.left=lambda:24
    o.rushed=lambda:state=='pressure'
    o.scope=[]
    o.full={}
    o.said_texts=set()
    o.limits=m._Limits()
    o.trace=[];o.done_log=[];o.done_steps=[];o.refs=[]
    o.cart_mark=lambda:''
    o.key_table=lambda:[('',x,1,[]) for x in ('material','color','size')]
    o.title_key=lambda:None
    o.roles={'ask':'message'}
    o.set_lanes({1:['material','color']})
    o.msg_limit={'one':1,'three':3}.get(state,2)
    o.msg_used=int(state=='spent')
    o.reserve=int(state=='reserved');o.held=o.gate_msgs=0
    o.asked=state!='routine';o.late_asked=state=='late'
    o.process=[1] if state=='buyer grant' else []
    o.no_contact=state=='contact';o.silent_order=state=='silent';o.before_silent=False
    o.order_paused=state=='paused';o.gate_ok=state=='approved';o.receipts={1:((),{'approval'})} if state=='receipt' else {1:((),set())} if state=='delivery' else {}
    o.order_cancelled=state=='cancelled';o.purchase_pending=state=='pending'
    o.field_questions={(1,'material'):1} if state=='field' else {}
    o.request='Ask me about my material before ordering.'
    o.request={'different label':'Ask me about color.','denial':o.request+' Do not ask me about material.',
               'revoked':o.request+' I meant color instead.','example':'Example. '+o.request,
               'second duty':o.request+' I want a reply about hue.','condition late':o.request+' If necessary.',
               'relative':o.request+' Ask me about color first.', 'earlier reply':o.request+' I already told you.',
               'duplicate':o.request+' '+o.request,'condition':'Only if necessary. '+o.request}.get(state,o.request)
    answer={'value':text}
    obs={'string':text,'answer':{'answer':text},'reply':{'reply':text},'error':{'error':text},
        'status':{'status':text},'partial':{'ok':False,'reply':text},'list':[text],
        'failure':{'error':True,'value':text},'metadata':{'note':text},'nested':{'data':answer},
        'pending':{'pending':True,'answer':text},'empty':None}.get(envelope,answer)
    o.message_args=lambda t:{'text':t}
    o.gate_key=lambda k:()
    o.act=lambda tool,args:dict(observation=obs)
    o.keep_receipt=o.bind_field=o.revise_total=o.reply_pushes=lambda *args:None
    labels=['material'] if state=='first single' else ['material','color']
    q='What '+' or '.join(labels)+' would you like for the mat?'
    batch=o.send([(1,labels[0],q)])
    assert len(batch)==1
    fact=dict(item=1,need='material: silk')
    d={'fact':dict(needs=[fact]),'other':dict(needs=[dict(item=1,need='size: L')]),
       'crowded':dict(crowded=[1]),'free':dict(free=[dict(item=1,property='color')]),
       'budget':dict(budget=200),'drop':dict(drop=[dict(item=1,property='color')]),
       'malformed':dict(crowded=[None]),'contradiction':dict(needs=[fact],crowded=[1])}.get(mode,{})
    o.hear=lambda batch,size:d
    o.hear_answer(1,labels,False,batch,[])
    return dict(status=o.reply_kind,queue=repr(o.follow_up),done=repr(sorted(o.done_labels)),active=repr(o.items[0].told),
           proof=o.lists_proved,remaining=o.msgs_free(),solo=o.one_by_one)

def verify_legacy(m):
    # The same v40 input classes must be unchanged. Only direct dispatch can produce a new typed reply.
    sys.path.insert(0,str(J))
    with patch.object(sys,'argv',['semantic',sys.argv[1]]):
        import semantics as sem, state40, answers40
    with patch.object(sem,'m',m):
        state40.sem=answers40.sem=sem
        answers40.m=m
        old=lambda name,data: [{k:str(v) for k,v in x.items()} for x in data]==rows('../v40-plan/'+name)
        def compare(name,data):assert old(name,data)
        compare('state.csv',state40.measure())
        with patch.object(answers40,'save',compare):answers40.run()
        def compare_first(name,data):
            assert [{k:str(v) for k,v in x.items()} for x in data]==rows('../v39-plan/'+name)
        with patch.object(sem,'write',compare_first):sem.run()
if __name__=='__main__':
    scope,store=setup(Path(sys.argv[1]))
    data=[]
    for arm in ['B','V','H','J','P','Z','Y']:
        m=store.load(arm)
        if arm in ('B','P','Z','Y'):verify_legacy(m)
        for k,t,p,c in variants():
            data.append(dict(arm=arm,reply=k,envelope=t,parser=p,context=c,**send(m,TEXTS[k],t,p,c)))
    write('responses.csv',table(data))
    print(len(data),Counter((r['arm'],r['status']) for r in data))
