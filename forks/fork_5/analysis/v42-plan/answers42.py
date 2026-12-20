"""Two real send/hear transitions with an injected model object and transport. No order inference."""
from pathlib import Path
from types import SimpleNamespace
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial42 import *
CASES={
    'standard':'I need cotton for the material.', 'inverted':'For my material, I need cotton!',
    'need':'The material must be cotton.', 'two words':'My material has to be combed cotton, please.',
    'soft':'I prefer cotton.', 'negated':'I do not need cotton for my material.',
    'exception':'Anything except cotton.', 'bare':'cotton', 'free':'No preference, even cotton is fine.',
    'unknown':'I need velvet for the material.','case':'My material must be COTTON.',
    'mixed':'My material must be cotton. Do not buy it yet.', 'ask':'Does the material have to be cotton?',
    'other':'I need cotton for my lining.', 'withdraw':'I no longer want cotton.',
    'reverse':'I need cotton for the material. Actually, something else.',
    'alternatives':'I need cotton or silk for the material.', 'conditional':'I need cotton for the material if it is cheap.',
    'quote':'You asked if I need cotton for my material.', 'denial':'Do not order cotton.',
    'note':'My material has to be cotton. Ask first.', 'applies elsewhere':'For the other one, I need cotton for my material.',
    'space':'I need cotton for the material.'+' '*900+'but change it to silk.',
}
def variants():
    for k in CASES:yield k,'value','empty','clean'
    for k in ('string','reply','answer','nested','status','partial','error','reason','failure','metadata','array','pending','missing','number'):
        yield 'standard',k,'empty','clean'
    for k in ('crowd first','first free','first budget','first fact','first invalid','same','different','other field','free','budget','grant','withdraw','malformed'):
        yield 'standard','value',k,'clean'
    for k in ('absent','one option','collision','missing key','not a field','case key','previous','must','relaxed','dropped','gate','paused','cancel','reserve','receipt','process','approval','payment','discount code','price','quantity','no contact','outside','different label','different answer','sequence','different item','different audience','apart'):
        yield 'standard','value','empty',k
    for v in ('any','anything','another','no preference','none','not cotton','cotton only','yes','unknown','maybe','first','cheaper','cancel','approve','under ten','both'):
        yield 'standard','value','empty','sentinel '+v

def simulate(m,case):
    style,envelope,mode,state=case
    field=state if state in ('approval','payment','discount code','price','quantity') else 'material'
    value=state[9:] if state.startswith('sentinel ') else 'combed cotton' if style=='two words' else 'cotton'
    second=CASES[style].replace('material',field)
    if state.startswith('sentinel '):second=f'My material must be {value}.'
    o=m.Loom.__new__(m.Loom)
    m.Interview._state(o)
    o.env=SimpleNamespace(finished=False,step=2,broke=False)
    item=SimpleNamespace(name='mat',shelf='mat',told=[],musts=[],free=[],dropped=[])
    o.items=[item]
    o.left=lambda:24
    o.rushed=lambda:False
    o.scope=[]
    o.full={j:{'attributes':{field:v,'color':'blue'}} for j,v in enumerate([value,'silk'])}
    if state=='absent':o.full={}
    if state=='one option':o.full.pop(1)
    if state=='collision':o.full[2]={'attributes':{field:value.upper(),'color':'blue'}}
    if state in ('missing key','case key','not a field'):
        o.full={j:{'attributes':{field.upper() if state=='case key' else 'lining':v,'color':'blue'},'description':value} for j,v in enumerate([value,'silk'])}
    o.said_texts=set()
    o.limits=m._Limits()
    o.trace=[];o.done_log=[];o.done_steps=[];o.refs=[]
    o.cart_mark=lambda:''
    o.key_table=lambda:[('',x,1,[]) for x in (field,'color','size')]
    o.title_key=lambda:None
    o.roles={'ask':'message'}
    o.set_lanes({1:[field,'color']})
    o.msg_limit=2
    o.msg_used=o.reserve=o.held=o.gate_msgs=0
    o.asked=True
    o.late_asked=False
    o.process=[]
    o.no_contact=o.silent_order=o.before_silent=o.order_paused=o.gate_ok=o.order_cancelled=o.purchase_pending=False
    o.receipts={}
    o.field_questions={}
    o.request=f'Ask me about my {field} before ordering.'
    if state=='outside':o.request+=' Wait for my confirmation.'
    first={'sequence':'Could you take those separately for me?','different item':'Ask me about the other one first.',
           'different audience':'One question at a time for my colleague.'}.get(state,'One question at a time.')
    obs={'string':second,'answer':{'answer':second},'reply':{'reply':second},'error':{'error':second},
        'status':{'status':second},'partial':{'ok':False,'reply':second},'array':[second],'reason':{'reason':second},
        'failure':{'error':True,'value':second},'metadata':{'note':second},'nested':{'data':{'value':second}},
        'pending':{'pending':True,'answer':second},'missing':None,'number':{'reply':1}}.get(envelope,{'value':second})
    o.message_args=lambda t:{'text':t}
    o.gate_key=lambda k:()
    o.act=lambda tool,args:dict(observation=obs if o.msg_used else {'value':first})
    o.keep_receipt=o.bind_field=o.revise_total=o.reply_pushes=lambda *args:None
    def fact(x):return dict(needs=[dict(item=1,need=x)])
    before={'crowd first':{'crowded':[1]},'first free':{'free':[{'item':1,'property':'color'}]},'first budget':{'budget':10},
        'first fact':fact('color: red'),'first invalid':{'crowded':[None]}}.get(mode,{})
    after={'same':fact('material: cotton'),'different':fact('material: silk'),'other field':fact('color: red'),
        'free':{'free':[{'item':1,'property':field}]},'budget':{'budget':10},'grant':{'approve':[1]},
        'withdraw':{'drop':[{'item':1,'property':field}]},'malformed':{'needs':[None]}}.get(mode,{})
    o.hear=lambda batch,size:before if size==2 else after
    q=f'What {field} or color would you like for the mat?'
    batch=o.send([(1,field,q)])
    o.hear_answer(1,[field,'color'],False,batch,[])
    status=o.reply_kind
    if state=='previous':item.told.append(field+': silk')
    if state=='must':item.musts.append(field+': silk')
    if state=='relaxed':item.free.append(field)
    if state=='dropped':item.dropped.append(field+': silk')
    if state=='process':o.process=[1]
    if state=='gate':o.gate_ok=True
    if state=='paused':o.order_paused=True
    if state=='cancel':o.order_cancelled=True
    if state=='reserve':o.purchase_pending=True
    if state=='receipt':o.receipts={1:((),{'approval'})}
    if state=='no contact':o.no_contact=True
    label='color' if state=='different label' else field
    batch=o.send([(1,label,f'What {label} would you like for the mat?')])
    if state=='different answer':batch=[(1,batch[0][1],'The material must be silk.')]
    o.hear_answer(1,[label],state=='apart',batch,[])
    assert o.msg_used==2
    return dict(first=status,last=o.reply_kind,active=repr(item.told),free=repr(item.free),done=repr(sorted(o.done_labels)),queue=repr(o.follow_up))
def run(a):
    m=store.load(a)
    return [dict(arm=a,reply=x,envelope=y,parser=z,state=w,**simulate(m,(x,y,z,w))) for x,y,z,w in variants()]
if __name__=='__main__':
    t,reader,store=setup(Path(sys.argv[1]))
    data=[]
    for arm in ARMS:
        part=run(arm)
        print(arm,len(part),Counter(x['active'] for x in part),flush=True)
        data+=part
    write('responses.csv',table(data))
