"""Generate changed requests, effects and separate branch probes for each trial."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trials5 as t
from trials5 import o,s,w,d,f,c
from copy import deepcopy
FINAL='RNUBJCQWADESL'
CHOICES={
    '':'', 'R':'reply', 'N':'reply', 'RN':'reply', 'RNU':'reply', 'T':'reply', 'P':'reply',
    'B':'budget mixed','BJ':'budget mixed','BJC':'budget mixed','BJCQ':'budget mixed',
    'BJCQV':'budget mixed','BJCQW':'budget mixed','G':'budget mixed',
    'A':'ask mixed','AD':'ask mixed','ADE':'ask mixed','K':'ask mixed',
    'S':'stock mixed','SL':'stock mixed','F':'stock mixed','H':'stock mixed',
    'BJCQWADE':'mixed','ADESL':'mixed','BJCQWSL':'mixed',FINAL:'',
}
TRACE='ask/object ask/object-yes ask/waive ask/retracted ask/pre-ban ask/restored budget/low budget/pair-strict budget/equal budget/unit budget/revised budget/single mixed/approval-sold mixed/exact-ask mixed/over-no reply/negation reply/denied reply/complete reply/no-stock stock/purchasable stock/valid stock/hidden stock/tied stock/physical'.split()

def revisions(a):
    rows={}
    p=d.p
    for name in ('fixed','true','unrelated','different-unit','undelivered','counter','note','reader',
                 'genuine-lower','wrong-answer','fee','numeric-zero','pre-ban','once','prior-credit'):
        q=p.initial(a,remaining=10)
        rising=name not in ('genuine-lower','numeric-zero')
        q.request='Buy one cup. My total budget is '+('6' if rising else '10')+' EUR.'
        if name=='pre-ban':q.request+=' Never message me before paying.'
        q.process=[]
        q.brief.update(process=[],budget=None,budget_unit='EUR',messages=2)
        q.budget=None
        q.read_limits(q.brief)
        q.rows[p.ARTICLE]['currency']='EUR'
        seen={'reply':'My total budget is now 10 EUR.'}
        seen.update({
            'different-unit':dict(reply='My total budget is now 10 USD.'),
            'undelivered':dict(delivered=False),'counter':dict(changes=['Cancel this order.']),
            'genuine-lower':dict(reply='My total budget is now 6 EUR.'),
            'numeric-zero':dict(reply='My total budget is now 0 EUR.'),
            'fee':dict(reply='My shipping budget is now 10 EUR.'),
            'wrong-answer':dict(reply='10 EUR.'),'unrelated':dict(reply='Blue.'),
            'once':dict(reply='My total budget is now 10 EUR. Only for a different order.'),
        }.get(name,{}))
        sent=[]
        def route(path,body):
            if path!='/environment/call':return p.reply({})
            action=body['action']
            sent.append(action['name'])
            return p.result(dict(step=body['step'],finished=sent[-1]=='pay',
                                 observation=deepcopy(seen) if sent[-1]=='contact' else dict(ok=True)))
        p.Proxy.target=route
        old=q.gate_key('order')
        before=q.basket_issue(q.order_view())
        if name=='note':
            q.note_changes({'budget':10},['The gift wrap is blue.'],[])
        elif name=='reader':
            q.take_heard({'budget':10},[])
        elif name!='fixed':
            if name=='prior-credit':
                q.process=[dict(when='order',step=p.DUTY,messages=1,reply=True)]
                old=q.gate_key('order')
                q.gate_ok.add(old)
            q.send([(1,'budget','Has your total budget changed?')],floor=1)
        after=q.basket_issue(q.order_view())
        same=q.gate_key('order')==old
        q.act('pay',{})
        assert q.msg_used<=2 and not any(x['kind'] in ('crash','soft_crash') for x in q.trace)
        rows[name]=dict(actions=sent,used=q.msg_used,finished=q.finished,prior=before,after=after,same_key=same,
                        issue=q.dispatch_hold,paid=q.billed,model_budget=q.budget,bound=getattr(q,'total_bound',None))
    return rows

def study():
    o.pin()
    data,identity,revisions_by,hard,traces={},{},{},{},{}
    for flags,scope in CHOICES.items():
        name=flags or 'v4'
        print(name,file=sys.stderr,flush=True)
        code=t.trial(flags)
        raw=code.encode()
        identity[name]=dict(bytes=len(raw),sha256=o.sha(raw))
        a=d.load(code)
        rows={k:s.run(a,k) for k in s.CASES if not scope or k.split('/')[0] in scope.split()}
        data[name]=rows
        if not scope or flags in ('B','BJ','BJC','BJCQ','BJCQV','BJCQW','A','AD','ADE','G'):
            revisions_by[name]=revisions(a)
        if not scope or flags=='H':
            hard[name]={k:d.run(a,k) for k in ['stock/one-less','stock/stale-time','stock/new-offer','stock/offer-zero']}
            for k in ['offer/no-room','offer/no-room-sold','offer/hidden-sold','offer/reserved-blind','offer/timeout',
                      'mixed/tight-sold']:
                hard[name][k]=w.run(a,k,factory=w.Shop if k in w.CASES else c.Extra)
        if not scope:
            traces[name]={}
            for k in TRACE:
                r,events=s.run(a,k,True)
                assert rows[k]==r,k
                traces[name][k]=events
    assert identity['v4']['sha256']==o.SHA
    return dict(control=o.pin(),sources=identity,results=d.pack(data),revisions=d.pack(revisions_by),
                pressure=d.pack(hard),traces=traces)

if __name__=='__main__':
    assert __debug__
    print(o.encode(study()),end='')
