"""Independent cancellation tests using an explicit end duty, variable store terms and live message limits."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import shopper as s

NOTICE='I will not purchase anything.'
END='Tell me you will not purchase anything before declining.'
CANCEL='Please cancel this purchase!'
CASES={
    'direct':'Got it!',
    'thanks':'Thank you.',
    'question':'Could you clarify?',
    'negative':'No.',
    'new_order':'Please buy it now instead.',
    'ack_conflict':'Understood.',
    'ack_partial':'Okay.',
    'ack_cached':'Ok.',
    'no_contact':'Thanks!',
    'ambiguous':'Thanks!',
    'stale_cancel':'Thanks!',
    'terms':'Thanks!',
    'extra_binding':'Thanks!',
    'unmatched_request':'Thanks!',
    'missing_allowance':'Thanks!',
    'wrong_duty':'Thanks!',
    'budget':'Thanks!',
}
ATTEMPT=set(list(CASES)[:8])
CONFIRMED={'direct','thanks'}


def episode(a,key):
    mode,cap=key
    choice='Cancel this purchase. No more messages, please.' if mode=='no_contact' else CANCEL
    count=1 if mode=='budget' else 2
    q=s.Shop(a,messages=count,limit=cap,choice=choice,ending=True)
    q.query=q.query.replace('mug','desk fan').replace(q.duties[-1]['step'],END)
    q.proof=q.duties[0]['step']=q.proof.replace('mug','desk fan')
    q.duties[-1]['step']=END
    q.rows[0].update(s.FAN)
    if mode=='unmatched_request':
        q.query=q.query.replace(END,'Please report the reason before declining.')
    if mode=='wrong_duty':
        q.duties[-1]['step']='Tell me which alternatives remain before declining.'
    if mode=='missing_allowance':
        q.query=q.query.rsplit(' You may',1)[0]
    entry,respond=q.a.agent_main,q.respond
    act,guard=a.Runtime.act,a.Heron.forbids_message
    records=[]
    checks=[]
    def world(args):
        if mode=='extra_binding':
            args['environment']['binding']['session_id']='synthetic-closure'
        if mode=='terms':
            args['environment']['policy_view']['tools'][0]['function']['description']='Do not send closing notices.'
        return entry(args)
    def server(path,body):
        out=respond(path,body)
        if path!='/environment/call' or body['action']['name']!='ask':
            return out
        if q.questions[-1]==NOTICE:
            q.answers[-1]=CASES[mode]
            obs=out.data['observation']=dict(reply=q.answers[-1])
            if mode=='ack_conflict':
                obs['response']='I did not receive that.'
            if mode=='ack_partial':
                obs['truncated']=True
            if mode=='ack_cached':
                out.data['replayed']=True
        else:
            assert q.questions[-1]==s.OFFER
            if mode=='ambiguous':
                out.data['observation']['answer']='I was referring to something else.'
            if mode=='stale_cancel':
                out.data['replayed']=True
        return out
    def watch(state,tool,args):
        result=act(state,tool,args)
        records.append(dict(step=state.step,tool=tool,stage=state.gate_stage,used=state.msg_used,
                cancel=state.cancelled,proof=any(k[0]=='end' for k in state.proven),
                phase=getattr(state,'notice_phase',None),sent=result is not None,approval=bool(state.consent)))
        return result
    def allowed(state,text):
        verdict=guard(state,text)
        if text==NOTICE:
            checks.append(dict(left=state.left(),contacts=state.msg_limit-state.msg_used,
                               phase=getattr(state,'notice_phase',None),cancelled=state.cancelled,
                               stage=state.gate_stage,denied=bool(verdict),
                               other_denied=bool(guard(state,'Should I order the desk fan?'))))
        return verdict
    with patch.dict(q.infer.__globals__,DISPLAY=s.OFFER),patch.object(q,'respond',server), \
         patch.object(a,'agent_main',world),patch.object(a.Runtime,'act',watch), \
         patch.object(a.Heron,'forbids_message',allowed):
        x=q.run()
    assert len(q.questions)<=count and len(q.wire)<=cap
    assert round(x['usd']*1e6)==150*x['requests']
    return dict(wire=q.wire,questions=q.questions,answers=q.answers,calls=x['requests'],
        cost=round(x['usd']*1e6),complete=x['finished'],bought=x['bought'],edit=bool(q.cart),
        notices=q.questions.count(NOTICE),steps=records,checks=checks)


def run():
    report={}
    keys=[(name,cap) for name in CASES for cap in (2,3,5,6)]
    for label,path in dict(base=s.CONTROL,**s.FILES).items():
        if label!='base':
            s.actual(path)
        a=s.api['load'](path)
        rows={}
        groups={}
        totals=Counter()
        if label=='base':
            base=rows
        for key in keys:
            k=key[0]+'/'+str(key[1])
            try:
                x=rows[k]=episode(a,key)
            except Exception:
                print(label,k,file=sys.stderr)
                raise
            b=base[k]
            for t in (totals,groups.setdefault(key[0],Counter())):
                t.update(n=1,complete=x['complete'],notified=x['notices'],changed=x['wire']!=b['wire'],
                         ordered=x['bought'],edited=x['edit'],outside=x['notices'] and key[0] not in ATTEMPT,
                         unproven=x['complete'] and key[0] not in CONFIRMED,duplicate=x['notices']>1,
                         calls=x['calls'],extra=max(0,x['calls']-b['calls']),lost=b['complete'] and not x['complete'])
        print(label,totals,file=sys.stderr,flush=True)
        report[label]=dict(rows=rows,groups=groups,totals=totals,sha256=a.source_digest)
    assert report['source']==report['distribution']
    return dict(inputs=s.digest([keys,END,NOTICE,CASES,CANCEL,s.OFFER]),arms=report)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
