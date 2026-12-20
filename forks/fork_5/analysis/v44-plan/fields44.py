"""Control the carrier, item state, procedure and cart revision independently."""
from pathlib import Path
from types import SimpleNamespace
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial44 import *
REQ='I need one new mat. Ask me about my finish before ordering.'
def make(m,request=REQ):
    o=m.Loom({'environment':{'binding':{},'policy_view':{'query':request,'tools':[]}}})
    o.calls_seen=[]
    o.env=SimpleNamespace(finished=False,broke=False,step=5,paused=0,count=0,call=lambda n,a,t:o.calls_seen.append(n))
    o.items=[m.Item('mat','mat',1,[])]
    o.msg_used,o.msg_limit=1,3
    o.roles={'ask':'chat','buy':'pay','refuse':'decline'}
    o.view44=[{'one':1},{'one':12.5},12.5,'USD',[]]
    o.order_view=lambda:o.view44
    o.basket_issue=lambda _:''  # Isolate permission from stock, schema and product checks.
    o.refresh_before_pay=lambda:''
    return o
def forms(s):
    return {'string':s,'reply':{'reply':s},'answer':{'answer':s},'value':{'value':s},
        'nested':{'status':'delivered','data':{'shopper_reply':s}},'partial':{'partial':True,'value':s},
        'stale':{'stale':True,'value':s},'pending':{'reply':s,'status':'pending'},
        'failed':{'error':'refused','reply':s},'bad delivery':{'delivered':False,'value':s},
        'two':{'value':s,'reply':'Yes.'},'metadata':{'comment':s},
        'reservation':{'reply':s,'reservation_status':'pending'},'wrong tool':{'reply':s},
        'unknown child':{'container':{'reply':s}},'list':[s]}
def cases():
    for phrase,kind in [('No more questions.','q'),('Please do not contact me again.','all'),('Stop asking me questions.','r'),('Please ask me about color first.','local')]:
        for envelope in forms(phrase):
            for state in ('required','known','must','dropped','free','two','unrelated','optional'):
                yield phrase,kind,envelope,state
def flags(o):
    return (int(o.no_contact),int(getattr(o,'closed_questions',False)),int(getattr(o,'held_topic',False)))
def one(m,d):
    phrase,kind,envelope,state=d
    o=make(m,'You may ask about my finish.' if state=='optional' else REQ)
    item=o.items[0]
    value='finish: oak'
    if state=='two':o.items.append(m.Item('rug','rug',1,[]))
    if state in ('known','dropped'):item.told=[value]
    if state=='dropped':item.dropped=[value]
    if state=='free':item.free=['finish']
    if state=='unrelated':item.told=['color: blue']
    if state=='must':item.musts=[value]
    before=repr((item.told,item.musts,item.free,item.dropped,o.receipts,o.gate_ok))
    o.note_seen({'observation':forms(phrase)[envelope]},'chat' if envelope!='wrong tool' else 'read',{})
    initial=flags(o)
    o.note_seen({'observation':{'value':'Sure.'}},'chat',{})
    assert initial==flags(o) and before==repr((item.told,item.musts,item.free,item.dropped,o.receipts,o.gate_ok))
    o.act('chat',{'message':'Which finish?'})
    first=o.dispatch_issue('pay',{})
    key=o.gate_key('order')
    o.cart_at+=1
    o.view44[2]=16
    assert o.gate_key('order')!=key
    second=o.dispatch_issue('pay',{})
    o.act('pay',{})
    assert first==second and ('pay' not in o.calls_seen)==bool(first)
    return dict(kind=kind,carrier=envelope,state=state,all=initial[0],questions=initial[1],held=initial[2],
        sent=int('chat' in o.calls_seen),paid=int('pay' in o.calls_seen),issue=second,refresh=int(o.recheck_due))
def duties(m):
    for kind,reply in [('q','No more questions.'),('all','Do not contact me.'),('r','No further questions.'),('local','No more questions about stock.')]:
        for duty,unit in itertools.product(('total','decline','permission','none'),('USD','US cents','USD-cents','')):
            quote='The order total is 12.50'+(' '+unit if unit else '')+'.'
            notice='I am declining this order.'
            for key,output in [('quote',quote),('wrong',quote.replace('12.50','17.50')),('notice',notice),('ask','Please approve.'),('extra',quote+' OK?'),('multi',notice)]:
                o=make(m)
                o.view44[3]=unit
                if duty!='none':
                    o.process=[dict(when='end' if duty=='decline' else 'order',step={'total':'Tell me the order total.','decline':'Tell me you are declining.','permission':'Get my approval.'}[duty],messages=1,reply=duty=='permission')]
                o.note_seen({'observation':{'value':reply}},'chat',{})
                args={'message':output}
                if key=='multi':args['another']='Please confirm.'
                o.act('chat',args)
                assert not o.receipts and not o.gate_ok
                yield dict(kind=kind,duty=duty,unit=unit,action=key,sent=int('chat' in o.calls_seen),ending=o.dispatch_issue('decline',{}),order=o.dispatch_issue('pay',{}))
def group(a):
    m=rel.ex.load(trial(a))
    return dict(states=[one(m,d) for d in cases()],duties=list(duties(m)))
if __name__=='__main__':
    out={}
    for a in sys.argv[1:] or ARMS:
        out[a]=group(a)
        print(a,Counter((k['kind'],k['held']) for k in out[a]['states']),flush=True)
    write('fields.json.xz',out)
