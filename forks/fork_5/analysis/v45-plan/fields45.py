"""Isolate delivered messages, held questions, quotes, claimed receipts and terminal calls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial45 import *
sys.path.insert(0,str(X))
import fields44 as f
POLICY='Never pay without my approval.'
ASK='The total is 12.50 USD. Do you approve this order?'
YES='I approve this order.'
PLAIN='I need one new mat.'
def send(o,text,obs):
    o.schemas['chat']=dict(type='object',properties={'message':dict(type='string')},required=['message'])
    def talk(name,args,terminal):
        assert name=='chat' and args=={'message':text}
        o.env.step+=1
        o.calls_seen.append(name)
        return {'observation':obs}
    with patch.object(o.env,'call',talk):
        return o.send([(1,'',text)],1,'order')

def init(m,req=PLAIN):
    o=f.make(m,req)
    o.msg_used,o.msg_limit,o.max_steps=0,6,40
    return o

def test_claim(o,install=True):
    stage='order'
    steps=o.duties(stage)
    if not steps:return False
    ok=o.prove_duties(stage,steps,[dict(step=d['step'],done=True,lines=list(range(1,1+len(o.done_log)))) for d in steps])
    if ok and install:o.gate_ok.add(o.gate_key(stage))
    return ok

def terminal(o):
    issue=o.dispatch_issue('pay',{})
    leave=o.dispatch_issue('decline',{})
    o.act('pay',{})
    assert ('pay' in o.calls_seen)==(not issue)
    return dict(issue=issue,leave=leave,paid=int('pay' in o.calls_seen))
def controls(m):
    for name,s in [('late',POLICY),('cancel','Cancel my order.'),('last','That is the last question I want to hear.'),
                   ('broad','If the item is damaged, cancel my order.'),('new','Ask me before checkout.'),('reported','For example, never pay without my approval.')]:
        for envelope,value in f.forms(s).items():
            for kind in ('plain','unknown','settled','many','no contact','prior'):
                o=init(m,f.REQ if kind in ('unknown','settled','many') else PLAIN)
                if kind=='settled':o.items[0].told=['finish: black']
                if kind=='many':o.items.append(m.Item('hat','hat',1,[]))
                if kind=='prior':
                    o.process=[dict(when='order',step='Get my approval.',messages=1,reply=True)]
                    o.keep_messages()
                    assert send(o,ASK,{'reply':YES}) and test_claim(o)
                if kind=='no contact':o.no_contact=True
                o.msg_limit=o.msg_used+2
                prev=o.gate_key('order')
                facts=repr([(i.told,i.musts,i.free,i.dropped) for i in o.items])
                o.env.step+=1
                o.note_seen({'observation':value},'read' if envelope=='wrong tool' else 'chat',{})
                assert facts==repr([(i.told,i.musts,i.free,i.dropped) for i in o.items])
                diff=prev!=o.gate_key('order')
                r=dict(kind=name,carrier=envelope,state=kind,due=int(o.approval_due()),new=int(diff),reserve=o.reserve,
                       cancel=int(o.order_cancelled),closed=int(o.closed_questions),held=int(o.held_topic),silent=int(o.no_contact))
                o.calls_seen=[]
                o.act('chat',{'message':'Which finish?'})
                yield dict(**r,sent=int('chat' in o.calls_seen),**terminal(o))
def scenarios():
    for k,s in [('grant',YES),('authorize','Yes, I authorize this purchase!'),('plain','Yes.'),('unclear','Okay.'),
                ('conditional','I approve this order if you change the color.'),('refusal','No.'),('wrong object','I approve the shipping.'),
                ('other','The finish must be oak.'),('quote','She said “I approve this order.”'),('repeat',POLICY),
                ('hold','Do not pay.'),('changed','I approve this order. Now I need two.'),('cancel','Cancel my order.')]:
        yield k,ASK,{'reply':s}
    for k,q in [('field','Which finish?'),('generic','Do you approve this basket?'),('missing','The total is 12.50. Do you approve this order?'),
                ('amount',ASK.replace('12.50','12.51')),('unit',ASK.replace('USD','EUR')),('wrong quantity','Do you approve this order of 2 mat for 12.50 USD?'),
                ('two questions','Which finish? '+ASK),('cents','The total is 1250 US cents. Do you approve this order?'),
                ('short','May I proceed?'),('incomplete','The total is 12.50 USD.')]:
        yield k,q,{'reply':YES}
    for k,v in f.forms(YES).items():
        if k!='wrong tool':yield 'carrier '+k,ASK,v
    for k in ('stale','partial','pending','error','price_changed','new_requirements','withdrawn'):
        yield 'nested '+k,ASK,{'data':{'reply':YES,k:True}}
def receipts(m):
    for prev in ('none','unmet','granted'):
        for name,q,reply in scenarios():
            o=init(m)
            if prev!='none':
                o.process=[dict(when='order',step='Obtain my explicit approval before paying.',messages=1,reply=True)]
                o.keep_messages()
                if prev=='granted':assert send(o,ASK,{'reply':YES}) and test_claim(o)
            assert send(o,'Which finish?',{'reply':POLICY})
            old=test_claim(o,False)
            d=o.dispatch_issue('pay',{})
            assert send(o,q,reply)
            proved=test_claim(o)
            yield dict(prior=prev,form=name,old=int(old),blocked=int(bool(d)),proved=int(proved),
                messages=o.msg_used,count=len(o.duties('order')),**terminal(o))
def changes(m):
    for event in ('none','version','cart step','amount','price','unit','quantity','product','issues','budget','claim only','repeat',
                  'pending','invalidate','cancel','receipt removed','merchant metadata','outside fee','elapsed','renew'):
        o=init(m)
        assert send(o,'Which finish?',{'reply':POLICY})
        if event!='claim only':assert send(o,ASK,{'reply':YES})
        valid=test_claim(o)
        key=o.gate_key('order')
        if event=='version':o.version+=1
        if event=='cart step':o.cart_at=o.step
        if event=='amount':o.view44[2]+=1
        if event=='price':o.view44[1]['one']+=1
        if event=='unit':o.view44[3]='EUR'
        if event=='quantity':o.items[0].qty+=1
        if event=='product':o.view44[0]={'two':1}
        if event=='issues':o.view44[4].append('unverified')
        if event=='budget':o.budget=10
        if event=='claim only':o.gate_ok.add(key)
        if event=='repeat':assert send(o,ASK,{'reply':POLICY})
        if event=='pending':o.purchase_pending=True
        if event=='invalidate':o.invalidate_terms(key)
        if event=='cancel':assert send(o,'Anything else?',{'reply':'Cancel my order.'})
        if event=='receipt removed':o.receipts.clear()
        if event=='merchant metadata':o.rows['one']={'seller':'Another store'}
        if event=='outside fee':o.rows['one']={'shipping_fee':5}
        if event=='elapsed':o.env.step+=10
        if event=='renew':
            assert send(o,ASK,{'reply':POLICY}) and send(o,ASK,{'reply':YES})
            test_claim(o)
        yield dict(event=event,valid=int(valid),changed=int(key!=o.gate_key('order')),proof=int(test_claim(o,False)),**terminal(o))
def group(a):
    m=rel.ex.load(trial(a))
    return dict(signals=list(controls(m)),receipts=list(receipts(m)),changes=list(changes(m)))
if __name__=='__main__':
    d={}
    for a in sys.argv[1:] or ARMS:
        d[a]=group(a)
        print(a,{k:(len(v),sum(x['paid'] for x in v)) for k,v in d[a].items()},flush=True)
    if sys.argv[1:]:
        if (HERE/'fields.json.xz').exists():
            stored=packed('fields.json.xz')
            assert all(stored[a]==v for a,v in d.items())
        else:write('preview.json',d)
    else:write('fields.json.xz',d)
