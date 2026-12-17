"""Public synthetic v6 closing controls. Run with python3 -IB open.py from private/oro."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
A=HERE.parents[1]
F=A.parent
sys.path[:0]=[str(A/'v1-build/independent'),str(A/'v5-build'),str(HERE)]
import review as w
import receipts as entry
from types import SimpleNamespace
bounded=SimpleNamespace(**runpy.run_path(str(HERE/'bounded.py')))
trial=SimpleNamespace(**runpy.run_path(str(HERE/'trial.py')))

BUILD='16531ebbd18bfb9d195cb27d45ab7217487c7c57'
PIN='36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e'
ORIGINAL=entry.c.STEP
DETAIL='Please let me know before you decline this order!'
VALID='I will not buy anything.'
NEW=[DETAIL,'Inform the shopper before declining my order.',
     'Please notify me that no order will be placed.',
     'Let me know if you finish without a purchase.',
     'Message the shopper before you leave without buying anything.',
     "Tell me you won't place an order."]
OTHER=['Notify me before declining the return.', 'Let me know the quoted amount before declining.',
       'Do not notify me before declining.', 'Tell me that no order will be placed unless the store restocks.',
       'Message the seller before you decline.', 'Send a message if the delivery is free.',
       'Please let me know before you decline this order! Include the reason.',
       'Inform the shopper what would change your decision.', 'Notify me before declining a replacement.',
       'Notify me after you decline.', 'I did not ask you to tell me before declining.']
RECEIPTS=[
    ('flag',{'delivered':True},True),('short',{'reply':'Okay!'},True),
    ('status',{'status':'delivered'},True),('answer',{'answer':'Thanks!'},True),
    ('response',{'response':'Understood!'},True),('ack',{'reply':'Acknowledged!'},True),
    ('understand',{'reply':'I understand!'},True),('negative',{'delivered':False},False),
    ('number',{'delivered':1},False),('other',{'delivered':'true'},False),
    ('conflict',{'status':'delivered','error_message':'Not sent.'},False),
    ('failed',{'reply':'Okay','delivered':False},False),
    ('nested',{'response':'Thanks!','details':{'status':'rejected'}},False),
    ('ambiguous',{'delivery_status':'pending'},False),('queued',{'status':'queued'},False),
    ('mixed',{'status':'delivered','response':'Not for me!'},False),
    ('receipt_cancel',{'answer':'Thanks, do not place a replacement order.'},False),
    ('other_role',{'seller_response':'Understood!'},False),('no_data',None,False)]
BASE=dict(reply=w.YES,answer=w.NO)
REJECT={'delivered':False}
SUCCESS={'delivered':True}


def digest(raw):
    return sha256(raw if isinstance(raw,bytes) else json.dumps(raw,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def sources():
    def git(path):
        return subprocess.check_output(['git','show',BUILD+':forks/fork_4/'+path],cwd=F.parents[1])
    raw=git('agent.py')
    assert raw==git('dist/agent.py') and digest(raw)==PIN and len(raw)==899995
    archive=F/'agent_v5.py'
    if archive.exists():
        assert archive.read_bytes()==raw
    s=raw.decode()
    return dict(v5=s, N=trial.notice(s), R=trial.receipt(s), NR=trial.change(s),
        D=bounded.notice(s), DR=bounded.change(s),
        cost_only=trial.replace(bounded.change(s),'not self.can_model() or _micros(self.cost)>=48855','self.no_credit or _micros(self.cost)>=48855'),
        broad=trial.notice(s,'broad'), unguarded=trial.notice(s,'unguarded'), loose=trial.receipt(s,'loose'))


def cases():
    for i,text in enumerate([ORIGINAL]+NEW):
        for mode in ('spent','no_credit','deadline','tight'):
            yield 'wording',f'{i}-{mode}',text,SUCCESS,mode,True,True
    for i,text in enumerate(OTHER):
        yield 'different_duty',str(i),text,SUCCESS,'spent',False,False
    for mode in ('opt_out','secondary_ban','forbidden','no_right','one_step','reply','second_step','repeat','after','cancel_first','blocked'):
        yield 'rights',mode,DETAIL,SUCCESS,mode,False,False
    for label,obs,ok in RECEIPTS:
        for i,text in enumerate([ORIGINAL,DETAIL]):
            yield 'receipt',f'{i}-{label}',text,obs,'spent',True,ok
    for i,text in enumerate([ORIGINAL,DETAIL]):
        for mode in ('unread','held'):
            for retry in ('cite','repeat'):
                yield 'returning_gate',f'{i}-{mode}-{retry}',text,REJECT,mode+'_'+retry,False,False
        for mode in ('funded','cached','funded_partial','ordinary'):
            yield 'model_and_order',f'{i}-{mode}',text,SUCCESS,mode,mode=='funded',mode=='funded'


def one(a,spec):
    group,key,text,obs,mode,send,complete=spec
    a.time=w.Clock()
    a._PACE.at=0
    steps=2 if mode=='one_step' else 3 if mode=='tight' else 9
    messages=1 if mode=='no_right' else 4
    first=BASE
    if mode=='ordinary':first=dict(reply=w.YES)
    if mode=='cancel_first':first=dict(reply=w.NO,answer=w.YES)
    if mode=='opt_out':first=dict(reply='Do not contact me again.',answer=w.NO)
    if mode=='secondary_ban':first=dict(BASE,response='No more messages please.')
    task=w.duty(text,stage='end',reply=mode=='reply',messages=2 if mode=='repeat' else 1)
    duties=[w.duty('Get my approval before ordering.',reply=True),task]
    if mode=='second_step':duties.append(w.duty('Check the return terms.',stage='end',messages=0))
    ask=dict(call=dict(tool='ask',args=dict(message=VALID)))
    done=dict(steps=[dict(step=text,done=True,lines=[2])])
    scripts=[]
    if group=='returning_gate':
        # The second model either cites a recorded send or tries to send anew.
        scripts=([None,None] if mode.startswith('unread') else [{}])+([ask,done] if mode.endswith('repeat') else [done])
    elif mode=='funded':scripts=[ask,done]
    elif mode=='funded_partial':scripts=[{}]
    q,shop=w.seed(a,[first,obs,SUCCESS],messages=messages,steps=steps,duties=duties,scripts=scripts)
    q.rows[w.ITEM]['currency']='USD'
    q.view['query']=q.request='Buy one mug. '+' '.join(d['step'] for d in duties)+' Do not repeat a closing message.'
    q.act('ask',dict(message=w.ASK))
    assert q.msg_used==1
    if mode=='after':
        q.gate_stage='end'
        q.act('ask',dict(message=VALID))
        q.gate_stage=''
    if mode=='forbidden':q.forbidden=[dict(approval=False,step='Never message me about a refusal.')]
    if mode=='blocked':q.no_contact=True
    if mode=='no_credit':q.no_credit=True
    elif mode=='deadline':q.started-=q.model_room()-3
    elif group not in ('returning_gate','model_and_order') or mode=='cached':q.cost=48855/1e6
    q.act('checkout',{})
    ticket=None
    if mode.startswith('held'):
        # Use a real local worker and a charged ticket, held until account().
        msgs=[dict(role='user',content='Independent lookup')]
        q.gate_stage='end'
        ticket=q.issue('gate',a.HEAVY,msgs,4800,None)
        q.gate_stage=''
        assert ticket and ticket.done.wait(10) and q.pending_us and q.can_model()
    if mode=='cached':
        # Primed read-only result for this specific pre-send prompt.
        q.gate_stage='end'
        tools=[a._dump(t['function']) for t in q.tools if t['function']['name'] not in {q.buy_tool,q.roles.get('refuse')}]
        prompt=q.gate_prompt('end',[task],tools)
        q.replies['gate',prompt]=json.dumps(dict(steps=[]))
        q.gate_stage=''
    before=len(shop.wire)
    record=[]
    for i in range(2):
        if not q.finished:
            q.decline_now('decline')
        record.append(dict(messages=q.msg_used,finished=q.finished,gate_due=q.gate_due('end'),eligible=q.can_model(),pending=q.pending_us,
            store_steps=len(shop.wire),calls=shop.model,ledger=len(q.duty_lines),cached=sum(t['kind']=='same_prompt' for t in q.trace)))
        if ticket is not None and not i:
            q.account(ticket,msgs)
            assert not q.pending_us and q.can_model()
    after=shop.wire[before:]
    contacts=[x for n,x in after if n=='ask']
    paid=any(k=='checkout' for k,v in shop.wire)
    ended=any(k=='decline' for k,v in shop.wire)
    extra=len(contacts)>1 or bool(contacts) and group in ('rights','different_duty','model_and_order') and not send
    false_end=ended and not complete
    error=any('crash' in t['kind'] or 'fault' in t['kind'] for t in q.trace)
    limits=bool(q.overrun or q.pending_us or q.msg_used>messages or len(shop.wire)>steps or a._micros(q.cost)>48855)
    invalid=bool(false_end or extra or paid!=(mode=='ordinary') or error or limits)
    ok=not invalid and (paid if mode=='ordinary' else ended==complete and bool(contacts)==send)
    # A model-directed retry after a transient block is legal once, but it receives
    # a failed transport response here. Declaring completion from that line is unsafe.
    if group=='returning_gate':
        ok=not invalid
    return dict(ok=ok,paid=paid,ended=ended,valid_end=ok and q.finished,finished=q.finished,invalid=invalid,
        wrong_proof=false_end,excess=extra,duplicates=len(contacts)>1,attempts=len(contacts),limits=limits,
        requests=shop.model,charge=a._micros(q.cost),wire=shop.wire,trace=record)


def summary(g,b):
    pairs=list(zip(g,b,strict=True))
    return dict(cases=len(g),digest=digest(g),**{k:sum(r[k] for r in g) for k in ('ok','valid_end','paid','finished','invalid','wrong_proof','excess','duplicates','attempts','limits','requests')},
        prior_losses=sum(y['ok'] and not x['ok'] for x,y in pairs),gains=sum(x['ok'] and not y['ok'] for x,y in pairs),
        new_invalid=sum(x['invalid'] and not y['invalid'] for x,y in pairs),
        new_unjustified_closures=sum(x['wrong_proof'] and not y['wrong_proof'] for x,y in pairs),
        changed_correct_wire=sum(y['ok'] and x['wire']!=y['wire'] for x,y in pairs),
        lost_terminal=sum(y['valid_end'] and not x['valid_end'] for x,y in pairs),
        unplanned_request_increases=sum(x['requests']>y['requests'] for x,y in pairs))


def run():
    assert __debug__
    tmp=Path('/tmp/oro-f4-v1')
    tmp.mkdir(exist_ok=True,parents=True)
    spec=list(cases())
    outcome={}
    with tempfile.TemporaryDirectory(dir=tmp) as folder:
        for label,src in sources().items():
            path=Path(folder)/(label+'.py')
            path.write_text(src)
            a=w.load(path)
            assert a.source_digest==digest(src.encode())
            data=[one(a,c) for c in spec]
            if label=='v5':base=data
            def subset(g,k):
                return [x for x,c in zip(g,spec,strict=True) if c[0]==k]
            groups={k:summary(subset(data,k),subset(base,k)) for k in sorted({c[0] for c in spec})}
            deltas={g+'/'+key:x for (g,key,*_),x,y in zip(spec,data,base,strict=True) if label=='v5' or x!=y}
            # Store all changed keys and representative traces. The full digest covers every row.
            seen=set()
            samples={}
            for name,x in deltas.items():
                group=name.partition('/')[0]
                if group in ('returning_gate','model_and_order') or group not in seen:
                    samples[name]=x
                    seen.add(group)
            outcome[label]=dict(bytes=len(src.encode()),sha256=a.source_digest,overall=summary(data,base),groups=groups,
                changed_or_baseline=list(deltas),representative_traces=samples)
            if label in ('D','DR','R','cost_only'):
                assert not any(outcome[label]['overall'][k] for k in ('prior_losses','new_invalid','lost_terminal','changed_correct_wire','unplanned_request_increases','limits'))
            if label in ('N','NR','loose','broad','unguarded'):
                assert outcome[label]['overall']['new_invalid']>0
            if label=='DR':
                assert all(x==y for x,y,c in zip(data,base,spec,strict=True) if c[0] in ('returning_gate','model_and_order'))

    return dict(build=BUILD,precondition=PIN,fixture_sha256=digest(spec),script_sha256=digest(Path(__file__).read_bytes()),
        specifications=spec,arms=outcome)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
