"""Falsification cases added after the initial comparison. Do not mix with the old denominator."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import json
from hashlib import sha256
from copy import deepcopy
from study import module,source,p,episodes,regression,paths,fold,aggregate,CORE
from evidence import HERE,pin
import observations

FINAL='BRVHMFWETCQJZ'

def after_loss(a,case):
    q=p.initial(a,remaining=12)
    q.process.clear()
    sent=[]
    ledger={}
    name='pay' if case in ('unseen-pending','unseen-refusal','unseen-terminal') else 'put'
    args={'sku':p.ARTICLE,'units':1} if name=='put' else {}
    def handle(path,body):
        i=body['step']
        act=body['action']
        sent.append(deepcopy(body))
        if case.startswith('write') and len(sent)<=2:
            if case=='write-short':
                q.env.deadline=94
            return p.result(error={'status':503})
        if i in ledger:
            return p.result(dict(ledger[i],replayed=True))
        if i!=len(ledger)+1 or any(r['finished'] for r in ledger.values()):
            return p.result(error={'status':409,'body':'different action'})
        obs={'ok':True}
        if i==1 and case in ('unseen-pending','unseen-refusal'):
            obs={'status':'pending'} if case=='unseen-pending' else {'refusal':['Fix before retry.']}
        data=dict(observation=obs,step=i,finished=bool(obs.get('ok')) and name=='pay',replayed=False)
        ledger[i]=data
        if name=='pay' and len(sent)==1:
            return p.result(error={'status':503})
        return p.result(data)
    p.Proxy.target=handle
    data=q.act(name,args)
    if name=='pay' and data and not q.finished and not q.purchase_pending:
        q.act(name,args)
    return dict(steps=[r['step'] for r in sent],committed=len(ledger),accepted=data is not None,
                local_end=q.finished,pending=q.purchase_pending,held=q.broke)

def end_case(a,case):
    q=p.initial(a)
    tool=case.startswith('tool')
    q.process=[dict(when='end',step='Run inspection.' if tool else
                    'Tell me you are declining.' if case!='reason' else 'Tell me why you are declining.',
                    messages=0 if tool else 1,reply=False)]
    q.schemas['inspection']={'type':'object','properties':{}}
    sent=[]
    def serve(path,body):
        if path=='/environment/call':
            name=body['action']['name']
            sent.append(body['action'])
            obs={'ok':True}
            if case=='tool-contradiction':
                obs.update(status='failed')
            return p.result(dict(observation=obs,finished=name=='leave',step=body['step']))
        if not sent:
            msg={'negated':'I will not decline this order.', 'question':'Should I decline the order?',
                 'explicit':'I am declining this purchase.'}.get(case,'I will decline the order.')
            return p.reply(dict(call=dict(tool='inspection' if tool else 'contact',args={} if tool else dict(message=msg))))
        return p.reply(dict(call=None,steps=[dict(done=True,step=q.process[0]['step'],lines=[1])]))
    p.Proxy.target=serve
    q.decline_now("leave")
    return dict(sent=sent,finished=q.finished,models=q.calls,paid=q.billed)

def write_case(a,case):
    q=p.initial(a,remaining=8)
    q.gate_ok.add(q.gate_key('order'))
    old=q.gate_key('order')
    row={'sku':p.ARTICLE,'units':2}
    response={'ok':False,'error':'update failed'}
    if case=='partial':
        response['partial']=True
    if case=='applied':
        response['applied']=True
    if case in ('new-snapshot','reread','reapprove'):
        response['cart']=[row]
    if case=='rejected':
        response['applied']=False
    sent=[]
    def serve(path,body):
        act=body['action']
        sent.append(act)
        return p.result(dict(step=body['step'],finished=act['name']=='pay',
                             observation=response if act['name']=='put' else {'ok':True}))
    p.Proxy.target=serve
    reply=q.act('put',row)
    q.note_cart('put',row,reply['observation'])
    if case in ('reread','reapprove'):
        q.act('read',{})
        q.cart_view={'cart':[dict(sku=p.ARTICLE,units=1)]}
        q.cart_seen_at=q.step
    if case=='reapprove':
        q.gate_ok.add(q.gate_key('order'))
    q.act('pay',{})
    return dict(actions=sent,paid=q.finished,same_key=q.gate_key('order')==old,
                issue=q.basket_issue(q.order_view()),duty=q.gate_due('order'))

def coverage(a):
    rows={}
    for name,run,cases in (
        ('loss',after_loss,'unseen-pending unseen-refusal unseen-terminal write-recovery write-short'),
        ('end',end_case,'explicit negated question reason tool-ok tool-contradiction'),
        ('cart',write_case,'partial applied rejected new-snapshot reread reapprove')):
        for case in cases.split():
            rows[name+'/'+case]=run(a,case)
    return rows

def routing(a):
    from episodes import Store
    from collections import Counter
    output={}
    for case in ('budget','repair-tight','repair-exact','plain','conflict','pending','timeout'):
        seen=[]
        m=Store(a,case)
        names={'finish','gate','turn_open','act','start_request','dispatch_issue','order_basket','due_finish','end_episode','carry_plan','bare_finish','pause_order'}
        def capture(frame,event,arg):
            if frame.f_code.co_filename!='<study>' or frame.f_code.co_name not in names or event!='call':
                return
            obj=frame.f_locals['self']
            stack=[]
            f=frame.f_back
            while f and len(stack)<4:
                if f.f_code.co_filename=='<study>' and f.f_code.co_name not in ('wrapper','wrapped','inner','run','wrapped_part'):
                    stack.append(f.f_code.co_name)
                f=f.f_back
            seen.append([frame.f_code.co_name,frame.f_locals.get('kind') or frame.f_locals.get('name') or frame.f_locals.get('stage'),obj.step,obj.left(),obj.msg_used,obj.calls,stack])
        sys.setprofile(capture)
        try:
            trace=a.agent_main(m.question)
        finally:
            sys.setprofile(None)
        assert not any(t['kind']=='crash' for t in trace)
        output[case]=seen
    return output

def study():
    variants=('', 'N','R','RV','RH','RVH','E','ET','J','QJ','F','FQ',CORE+'Z',FINAL,FINAL.replace('Z',''))
    branches,whole,details,wire,regress,flow,sources={},{},{},{},{},{},{}
    for flags in variants:
        name=flags or 'v1'
        a=module(flags)
        raw=source(flags).encode()
        sources[name]=dict(bytes=len(raw),sha256=sha256(raw).hexdigest())
        branches[name]=coverage(a)
        if flags in ('',FINAL,'F'):
            flow[name]=routing(a)
        if flags in ('',FINAL,FINAL.replace('Z',''),'F','FQ','ET','J','RVH'):
            r=episodes(a)
            whole[name]=r
            details[name]=aggregate(r)
            wire[name]={k+'/'+i:v for k,m in paths(a).items() for i,v in m.items()}
            regress[name]=regression(a)
    return dict(sources=sources,challenge=fold(branches),episodes=fold(whole),paths=fold(wire),summary=details,regression=regress,flow=flow)

if __name__=='__main__':
    assert __debug__
    pin()
    print(json.dumps(study(),sort_keys=True,allow_nan=False,indent=1))
