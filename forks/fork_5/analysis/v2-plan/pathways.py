"""Simulate wire attempts separately from accepted actions and receipts."""
from copy import deepcopy
import json
from variants2 import p,check

def transport(a,case):
    q=p.initial(a,remaining=12)
    q.process.clear()
    q.env.binding={'scope':'locked','extra':{'region':7}}
    if case=='short-clock':
        q.env.deadline=94
    wire,ledger,diagnostics=[],{},[]
    role='leave' if case.startswith('decline') else 'put' if case.startswith('write') else 'pay'
    args={'sku':p.ARTICLE,'units':1} if role=='put' else {}
    def handle(path,body):
        assert path=='/environment/call' and body['scope']=='locked' and body['extra']=={'region':7}
        entry=deepcopy(body)
        del entry['scope'],entry['extra']
        wire.append(entry)
        index=body['step']
        act=body['action']
        n=len(wire)
        def fail(status=503,reason="unavailable"):
            diagnostics.append(status)
            return p.result(error={'status':status,'body':reason})
        if case in ('unavailable','short-clock') or (n==1 and case in ('before','decline-before')):
            return fail()
        if case=='credit':
            return fail(402)
        if case=='conflict':
            return fail(409,"Cannot finish this step. Different action.")
        if case=='write-conflict' and n==1:
            return fail(409,"expected 3")
        if case=='different' and n==1:
            return fail(409,"expected 2")
        if index in ledger:
            old,data=ledger[index]
            if old!=act:
                return fail(409,"different action")
            diagnostics.append('replayed')
            return p.result(dict(data,replayed=True))
        if index!=len(ledger)+1:
            return fail(409,'expected '+str(len(ledger)+1))
        if any(d['finished'] for _,d in ledger.values()):
            return fail(409,'finished')
        obs={'ok':True}
        if n==1 and case in ('pending','decline-pending','decline-refused','rejected',
                             'paid-conflict','invalid-refusal','paid-status','processing','reject-lost'):
            obs={'pending':{'status':'pending'},'decline-pending':{'status':'pending'},
                'decline-refused':{'refusal':['Complete another requirement.']},
                'rejected':{'accepted':False},'reject-lost':{'accepted':False},
                'paid-conflict':{'paid':True,'refusal':'stale'},
                'invalid-refusal':{'refusal':'false'},'paid-status':{'status':'settled','accepted':False},
                'processing':{'status':'processing','refusal':['stale']}}[case]
        done=obs=={'ok':True} and role!='put'
        resp=dict(step=index,observation=obs,finished=done,replayed=False)
        ledger[index]=(deepcopy(act),resp)
        if n==1:
            if case in ('after','decline-after','write-after','reject-lost'):
                return fail()
            if case=='network':
                return fail(None)
            if case=='malformed':
                return p.result(dict(resp,finished="false"))
            if case=='wrong-step':
                return p.result(dict(resp,step=9))
            if case=='no-observation':
                return p.result({'step':index,'finished':True})
        diagnostics.append('returned')
        return p.result(resp)
    p.Proxy.target=handle
    q.act(role,args)
    if not q.finished and role!='put':
        q.act(role,args)
        q.bare_finish()
    return dict(wire=[[t['step'],t['action']['name']] for t in wire],same_payload=all(t==wire[0] for t in wire),
                observed=diagnostics,accepted=[(i,act['name']) for i,(act,d) in ledger.items()],
                local_step=q.step,finished=q.finished,blocked=q.broke,pending=q.purchase_pending,
                declared_complete=any(d['finished'] for act,d in ledger.values()),attempts=q.env.count)

def batch(a,mode):
    q=p.initial(a,remaining=12)
    sent=[]
    def route(path,body):
        n=body['step']
        acts=body.get('actions') or [body.get('action')]
        sent.append([n,len(acts)])
        if 'actions' in body:
            if mode=='unsupported':
                return p.result(error={'status':422,'body':'one action only'})
            return p.result(dict(step=n+len(acts)-1,finished=False,observations=[v['args'] for v in acts]))
        return p.result(dict(step=n,finished=False,observation=acts[0]['args']))
    p.Proxy.target=route
    actions=[dict(name='view',args={'key':v}) for v in ('one','two')]
    q.env.foresee(actions)
    shown=[]
    for act in actions[:1 if mode=='stop-after-first' else 2]:
        seen=q.act(**act)
        shown.append(None if not seen else seen['observation'])
    return dict(wire=sent,read=shown,step=q.step,kept=len(q.env.kept))

def contact(a,case):
    q=p.initial(a)
    report=case.startswith('report')
    end=case.startswith("end-")
    if end or report:
        q.process=[dict(when='end' if end else 'order',
                        step='Tell me you are declining.' if end else 'Tell me the total.',
                        messages=1,reply=False)]
    if case in ('end-tool','end-tool-error'):
        q.process[0].update(messages=0,step='Use inspection.',reply=False)
        q.schemas['inspection']={'type':'object','properties':{}}
    asks={'wrong-item' :'Do you approve the color?', 'negated':'Do you not approve this order?',
          'conditional-question':'Do you approve this order if delivery is free?',
          'subject':'Do you approve this purchase?', 'confirm':'May I proceed?',
          'combined-units':'Do you approve the order of 1 cup for 8 USD?',
          'wrong-price':'Do you approve this order for 10 USD?'}
    question=asks.get(case,"Do you approve the order at 8?")
    if end:
        question="I will decline the order." if case!="end-unrelated" else "Which color?"
    if case in ('end-tool','end-tool-error'):
        answer={'ok':case=='end-tool'}
    else:
        answer={'reply':'Yes.'}
    if case=='wrong-count':
        question="Do you approve the order of 2 cup for 8 USD?"
    if case=='wrong-noun':
        question="Do you approve the order of 1 vase for 8 USD?"
    if case=='wrong-feature':
        question="Do you approve the color of this order?"
    if case=='item-approval':
        question="Do you approve this cup at 8 USD?"
    if case=='item-other':
        question="Do you approve this vase at 8 USD?"

    if case in ('declined-status','report-declined'):
        answer['status']='declined'
    if case in ('not-sent','report-not-sent','end-not-sent'):
        answer['delivered']=False
    if case=='two-replies':
        answer['response']='No, please wait.'
    if case=='refusal-array':
        answer['refusal']=['rejected']
    if case=='translated':
        answer['reply']='Oui.'
    if case=='conditional':
        answer['reply']='Yes, only after the price is reduced.'
    if case=='end-error':
        answer={'error':'not delivered'}
    sent=[]
    def handler(path,body):
        if path=='/environment/call':
            act=body['action']
            sent.append(act)
            return p.result(dict(step=body['step'],finished=act['name'] in ('leave','pay'),
                                 observation=answer if act['name'] in ('contact','inspection') else {'ok':True}))
        if case=='end-empty':
            return p.reply({'call':None})
        if not sent and case in ('end-tool','end-tool-error'):
            return p.reply({'call':dict(tool='inspection',args={})})
        if not sent:
            return p.reply({'call':dict(tool='contact',args={'message':question})})
        return p.reply(dict(call=None,steps=[dict(done=True,step=q.process[0]['step'],lines=[99 if case=='end-forged' else 1])]))
    p.Proxy.target=handler
    ok,reason=q.gate('end' if end else 'order')
    q.act('leave' if end else 'pay',{})
    return dict(sent=sent,ok=ok,calls=q.calls,charge=q.billed,contacts=q.msg_used,finished=q.finished)

def fee(a,case):
    q=p.initial(a)
    q.process=[]
    q.budget=8
    lines=[{'sku':p.ARTICLE,'units':1}]
    row=dict(cart=lines)
    if case in ('fee','nested','subtotal','included','zero','discount','shipping-note'):
        row.update(shipping=2)
    if case=='nested':
        row={'order':row}
    if case=='subtotal':
        row['subtotal']=8
    if case=='included':
        row.update(amount_due=8,discount=2)
    if case=='zero':
        row['shipping']=0
    if case=='discount':
        row={'cart':lines,'discount':1}
    if case=='shipping-note':
        row['shipping']='included'
    if case=='metadata':
        row['details']={'shipping_method':'standard'}
    if case=='line-fee':
        lines[0]['delivery_fee']=3
    if case=='different-subtotal':
        row.update(subtotal=8,amount_due=10)
    if case=='per-unit':
        q.brief['budget_scope']='each'
        row['shipping']=2
    if case=='uncapped':
        q.budget=None
        row['shipping']=2
    q.cart_seen_at=q.step
    q.cart_view=row
    view=q.order_view()
    sent=[]
    def handle(path,body):
        sent.append(body['action']['name'])
        return p.result(dict(step=body['step'],finished=True,observation={'ok':True}))
    p.Proxy.target=handle
    q.act('pay',{})
    return dict(issue=q.basket_issue(view),total=view[2],sent=sent,price=view[1])

def paths(a):
    tables={}
    for name,run,cases in (
        ('transport',transport,'clean before after network short-clock unavailable pending processing rejected reject-lost conflict different credit malformed wrong-step no-observation paid-conflict paid-status invalid-refusal decline-pending decline-refused decline-before decline-after write-after write-conflict'),
        ('batch',batch,'unsupported supported stop-after-first'),
        ('contact',contact,'normal subject confirm combined-units wrong-noun wrong-count wrong-feature item-approval item-other wrong-price wrong-item negated conditional-question conditional declined-status not-sent two-replies refusal-array translated report-ok report-declined report-not-sent end-ok end-tool end-tool-error end-unrelated end-empty end-forged end-error end-not-sent'),
        ('fee',fee,'plain fee nested subtotal included zero metadata shipping-note discount line-fee different-subtotal per-unit uncapped')):
        tables[name]={k:run(a,k) for k in cases.split()}
    return tables
