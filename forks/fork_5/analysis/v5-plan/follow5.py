"""Independent second pass on conflicting holds, cap revisions and later grants."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import matrix5 as m
from matrix5 import d,o,w,t,s
from copy import deepcopy
PRE=m.FINAL
FINAL=PRE+'IYZ'
HOLD={
    'confirmed':{'reserved':True,'reservation_status':'active'},
    'unknown':{'reserved':True},'expired':{'reserved':True,'reservation_expired':True},
    'old':{'reserved':True,'reservation_status':'expired'},
    'cancelled':{'reserved':True,'reservation_status':'cancelled'},
    'released':{'reserved':True,'reservation_status':'released'},
    'invalid':{'reserved':True,'reservation_valid':False},
    'valid':{'reserved':True,'reservation_valid':True},
    'coupon':{'reserved':True,'coupon_expired':True},
    'nested':{'reserved':True,'reservation':{'expired':True}},
    'string':{'reserved':True,'reservation_expired':'maybe'},
    'none':{'reserved':False},
}
MESSAGES={
    'before':'Never message me before paying.', 'never':'Do not contact me before checkout.',
    'please':'Please do not message me before checkout.', 'simple':'Do not contact me.',
    'consult':'Ask me before paying.', 'join':'Ask me before paying. Never message me before paying.',
    'override':'Actually, you may now spend 25 EUR.', 'ambiguous':'Only if it arrives on Friday.',
}
CASES=['hold/'+n+'-'+price for n in HOLD for price in ('ok','sold')]+['cap/'+n+'-'+p for n in MESSAGES for p in ('ok','over')]
class Shop(s.Shop):
    def __init__(self,a,label):
        family,spec=label.split('/')
        name,stock=spec.rsplit('-',1)
        self.flag=family,name,stock
        super().__init__(a,'stock/valid' if family=='hold' else 'ask/yes')
        if family=='hold':
            if stock=='sold':self.live['stock']=0
        else:
            self.view['query']='Buy one jar. My total budget is '+('12' if stock=='ok' else '7')+' EUR. '+MESSAGES[name]
            self.brief['budget']=None
    def env(self,body):
        r=super().env(body)
        group,name,_=self.flag
        if group=='hold' and body['action']['name']=='put':
            r.data['observation'].update(HOLD[name])
            self.received[-1]=deepcopy(r.data['observation'])
        return r

def rewind(a):
    rows={}
    p=d.p
    for case in ('no-change','out-and-back','out','renewed','zero-and-back','decrease','up','prior-denial'):
        q=p.initial(a,remaining=10)
        q.request='Buy one cup. My total budget is 10 EUR.'
        q.brief.update(process=[],budget=None,budget_unit='EUR',messages=3)
        q.process=[]
        q.read_limits(q.brief)
        q.rows[p.ARTICLE]['currency']='EUR'
        q.process=[dict(when='order',step=p.DUTY,messages=1,reply=True)]
        key=q.gate_key('order')
        q.gate_ok.add(key)
        q.receipts[1]=(key,{p.DUTY})
        q.total_told=(key[1],8)
        q.order_cancelled=case=='prior-denial'
        path={'no-change':[10],'out':[12],'decrease':[6],'up':[20],'zero-and-back':[0,10]}.get(case,[12,10])
        wire=[]
        def route(url,body):
            assert url=='/environment/call'
            name=body['action']['name']
            wire.append(name)
            obs={'reply':f'My total budget is now {path[len(wire)-1]} EUR.'} if name=='contact' else {'ok':True}
            return p.result(dict(step=body['step'],finished=name=='pay',observation=obs))
        p.Proxy.target=route
        for n in path:
            q.send([(1,'budget','Has the total budget changed?')],floor=1)
        new=q.gate_key('order')
        before=dict(same=new==key,grant=new in q.gate_ok,receipt=1 in q.receipts,told=bool(q.total_told))
        if case=='renewed':q.gate_ok.add(new)
        q.act('pay',{})
        rows[case]=dict(actions=wire,before=before,finished=q.finished,issue=q.dispatch_hold,used=q.msg_used,paid=q.billed)
    return rows

def study():
    o.pin()
    rows,revision,old_grant,sources,matches,trace={},{},{},{},{},{}
    pre=o.read('matrix.json')
    for flags in ('','Z','X','BJCQWI','BJCQWY','BJCQWIYADE',PRE,PRE+'I',PRE+'IY',FINAL):
        name=flags or 'v4'
        print(name,file=sys.stderr,flush=True)
        code=t.trial(flags)
        sources[name]=dict(bytes=len(code.encode()),sha256=o.sha(code.encode()))
        a=d.load(code)
        rows[name]={k:w.run(a,k,factory=Shop) for k in CASES}
        revision[name]=m.revisions(a)
        old_grant[name]=rewind(a)
        if name in ('v4',FINAL):
            trace[name]={}
            for key in ('hold/expired-sold','hold/expired-ok','hold/confirmed-sold','cap/before-over','cap/join-ok','cap/consult-ok'):
                r,events=w.run(a,key,True,Shop)
                assert rows[name][key]==r
                trace[name][key]=events
            actual={k:s.run(a,k) for k in s.CASES}
            prior=d.one(pre['results'],PRE if flags else 'v4')
            assert d.e.normalized(actual)==prior,[k for k in prior if d.e.normalized(actual[k])!=prior[k]]
            matches[name]=len(prior)
    return dict(control=o.pin(),sources=sources,results=d.pack(rows),revisions=d.pack(revision),rewind=d.pack(old_grant),
                traces=trace,matched=matches)

if __name__=='__main__':
    assert __debug__
    print(o.encode(study()),end='')
