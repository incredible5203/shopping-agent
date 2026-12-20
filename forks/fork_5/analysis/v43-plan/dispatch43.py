"""Real dispatch and hearing with explicit fixtures for the reader, receipt and question envelope."""
from pathlib import Path
from types import SimpleNamespace
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial43 import *
def exchange(m,topics,requested,words,records,*,phase='initial',envelope='value',mode='blank',state='ordinary',name='mat'):
    item=SimpleNamespace(name=name,shelf=name,told=[],musts=[],free=[],dropped=[])
    o=m.Loom.__new__(m.Loom)
    m.Interview._state(o)
    o.env=SimpleNamespace(finished=False,step=2,broke=False)
    o.items=[item]
    if state=='two owners':o.items.append(SimpleNamespace(name='rug',shelf='rug',told=[],musts=[],free=[],dropped=[]))
    o.left=lambda:24
    o.rushed=lambda:state=='rushed'
    o.scope=[]
    o.full=dict(enumerate(records))
    o.said_texts=set()
    o.limits=m._Limits()
    o.trace=[];o.done_log=[];o.done_steps=[];o.refs=[]
    o.cart_mark=lambda:''
    o.key_table=lambda:[('',x,1,[]) for x in dict.fromkeys(topics+[requested])]
    o.title_key=lambda:None
    o.category_key=lambda:None
    o.roles={'ask':'message'}
    o.set_lanes({1:topics[:]})
    o.msg_limit={'one contact':1,'more contacts':3}.get(state,2)
    o.msg_used=o.held=o.gate_msgs=0
    o.reserve=int(state=='reserved')
    o.asked=state!='routine'
    o.late_asked=state=='late'
    o.process=[1] if state=='process' else []
    o.no_contact=state=='ban'
    o.silent_order=state=='silent'
    o.before_silent=False
    o.order_paused=state=='paused'
    o.gate_ok=state=='grant'
    o.order_cancelled=state=='cancelled'
    o.purchase_pending=state=='pending'
    o.receipts={1:((),{'confirmation'})} if state=='receipt' else {}
    o.field_questions={(1,requested):1} if state=='field' else {}
    o.request=f'Ask me about my {requested} before ordering.'
    if state=='retraction':o.request+=' Forget that and do not ask me.'
    if state=='quoted':o.request='For example. '+o.request
    if state=='repeat':o.request+=' '+o.request
    if state=='second duty':o.request+=' Check with me before payment.'
    if state=='already known':item.told.append(requested+': prior')
    if state=='must':item.musts.append(requested+': prior')
    if state=='dropped':item.dropped.append(requested+': prior')
    if state=='free':item.free.append(requested)
    obs={'raw':words,'status':{'status':words},'error':{'error':words},'reply':{'reply':words},'answer':{'answer':words},
         'mixed':{'value':words,'error':True},'nested':{'payload':{'value':words}},'list':[words],
         'missing':None,'pending':{'reply':words,'pending':True}}.get(envelope,{'value':words})
    o.message_args=lambda t:{'text':t}
    o.gate_key=lambda k:()
    o.act=lambda tool,args:dict(observation={'value':'One question at a time.'} if phase=='retry' and not o.msg_used else obs)
    o.keep_receipt=o.bind_field=o.revise_total=o.reply_pushes=lambda *args:None
    def fact(f,v):return dict(needs=[dict(item=1,need=f+': '+v)])
    result={'crowded':dict(crowded=[1]),'fact':fact(requested,'silk'),'other':fact('color','green'),
            'malformed':dict(needs=[None]),'free':dict(free=[dict(item=1,property=requested)]),
            'drop':dict(drop=[dict(item=1,property=requested)]),'budget':dict(budget=100),
            'contradiction':dict(crowded=[1],needs=[dict(item=1,need='color: red')])}.get(mode,{})
    o.hear=lambda batch,size:{} if phase=='retry' and size>1 else result
    said=[]
    for keys in ([topics,[requested]] if phase=='retry' else [topics]):
        q='What '+' or '.join(keys)+' would you like for the '+name+'?'
        batch=o.send([(1,keys[0],q)])
        assert batch
        if state=='other delivery':batch=[(1,'What material now?',batch[0][2])]
        o.hear_answer(1,keys,state=='apart',batch,said)
    return dict(active=list(item.told),kind=o.reply_kind,queue=repr(o.follow_up),done=repr(sorted(o.done_labels)),
                remaining=o.msgs_free(),free=list(item.free),added=said)
def entries(k,values):
    return [{'attributes':{k:v,'condition':'new','tone':'blue'}} for v in values]
