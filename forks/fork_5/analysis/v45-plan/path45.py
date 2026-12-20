"""Follow the real approval gate. Only the model and environment responses are scripted."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from fields45 import *
def one(m,case):
    kind,limit,prior=case
    o=init(m)
    o.msg_limit=limit
    o.cart_at=3
    if prior:
        o.process=[dict(when='order',step='Get my approval.',messages=1,reply=True)]
        o.keep_messages()
        assert send(o,ASK,{'reply':YES}) and test_claim(o)
        o.msg_limit+=1
    assert send(o,'Which finish?',{'reply':POLICY})
    if kind=='stop':o.closed_questions=True
    if kind=='silent':o.no_contact=True
    if kind=='cents':o.view44[2:4]=[1250,'US cents']
    q={'missing':'Do you approve this order?','bad amount':ASK.replace('12.50','17.50'),
       'bad unit':ASK.replace('USD','EUR'),'cents':'The total is 1250 US cents. Do you approve this order?'}.get(kind,ASK)
    words={'conditional':'I approve this order if you change the color.','unclear':'Yes.','repeat':POLICY,
      'confused':'What do you mean?','cancel':'Cancel my order.'}.get(kind,YES)
    proposals=[]
    sent=[]
    def reason(role,prompt,*args,**kw):
        assert role=='gate'
        proposals.append(sha(prompt.encode())[:20])
        if len(proposals)==1 and kind!='claim':
            return dict(call=dict(tool='chat',args={'message':q}),needs=[],steps=[])
        return dict(call=None,needs=[],steps=[dict(step=d['step'],done=True,lines=[1 if kind=='wrong line' else len(o.done_log)]) for d in o.duties('order')])
    def talk(name,args,terminal):
        assert name=='chat'
        o.env.step+=1
        sent.append(args['message'])
        return dict(observation={'reply':words})
    with patch.object(o,'ask',reason),patch.object(o.env,'call',talk):
        ok,_=o.gate('order')
    assert o.msg_used<=o.msg_limit
    if kind=='refresh':
        def check():
            o.env.step+=1
            return ''
        o.refresh_before_pay=check
    if kind=='changed':o.rows['one']={'shipping_fee':5}
    issue=o.dispatch_issue('pay',{})
    o.act('pay',{})
    return dict(case=kind,available=limit-1,previous=int(prior),prompts=' '.join(proposals),sent=' | '.join(sent),
                answer=words if sent else '',messages=o.msg_used,gate=int(ok),issue=issue,final=o.dispatch_hold,paid=int('pay' in o.calls_seen))
def build():
    tests=list(itertools.product(('good','stop','silent','cents','missing','bad amount','bad unit','conditional','unclear','repeat',
                 'confused','cancel','claim','wrong line','refresh','changed'),(1,2),(False,True)))
    d=[]
    for arm in ('B','A','AG','AGSCRT','AGSCRTVN'):
        m=rel.ex.load(trial(arm))
        for c in tests:
            r=one(m,c)
            d.append(dict(arm=arm,**r))
        print(arm,Counter((x['gate'],x['paid']) for x in d if x['arm']==arm),flush=True)
    return d
if __name__=='__main__':
    d=build()
    write('path.csv',table(d))
