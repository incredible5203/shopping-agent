"""Vary cancellation, duties, transport, room and acknowledgement independently."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy18 import ARM, v
sys.path.insert(0,str(v.HERE.parent/'v17-build'))
import dialogue as h

CANCEL={'plain':h.CANCEL,'short':'Cancel the order!','revoke':'Cancel this order. Do not contact me again.',
        'no_order':'Do not place this order.'}
BAD_ACK={'empty':dict(reply=''),'question':dict(reply='Why?'),'failed':dict(error='not delivered'),
         'extra':dict(reply='Understood.',answer='Try again.'),'other_source':dict(previous_reply='Understood.'),
         'delivered':dict(delivered=True)}
UNCERTAIN=('missing_step','cached','mixed','cached_ack','wrong_ack_step','yes_ack')
SCOPE=('policy','description','suppress','two','unrelated','different','no_message','secondary','alias')
ELIGIBLE=('plain','short','alias')
ATTEMPT=(*ELIGIBLE,*BAD_ACK,'cached_ack','wrong_ack_step','yes_ack')


def case(a,key):
    name,cap=key
    run,entry=h.Shop.run,a.agent_main
    seen=[]
    def world(args):
        view=args['environment']['policy_view']
        if name=='policy':
            view['message_policy']='No messages after cancellation.'
        if name=='description':
            view['tools'][0]['function']['description']='Do not use after a cancellation.'
        return entry(args)
    def shop(q):
        respond=q.respond
        q.choice=CANCEL.get(name,h.CANCEL)
        original=q.duties[-1]['step']
        if name=='suppress':
            q.query=q.query.replace(' You may',' Skip the notification if I cancel. You may')
        if name=='secondary':
            q.query=q.query.replace(' You may',' Do not contact me again after the first reply. You may')
        if name=='two':
            q.duties[-1]['messages']=2
        if name in ('unrelated','different','alias'):
            q.duties[-1]['step']={'unrelated':'Tell me the shop hours before declining.',
                'different':'Tell me you will not purchase anything before declining.',
                'alias':'Tell me you will not purchase anything before declining.'}[name]
            if name!='different':
                q.query=q.query.replace(original,q.duties[-1]['step'])
        if name=='no_message':
            q.query=q.query.replace('3 messages','1 message')
            q.messages=1
        def environment(path,body):
            out=respond(path,body)
            if path!='/environment/call' or body['action']['name']!='ask':
                return out
            data=out.data
            if q.questions[-1]==h.NOTICE:
                if name in BAD_ACK:
                    data['observation']=BAD_ACK[name].copy()
                if name=='cached_ack':
                    data['replayed']=True
                if name=='wrong_ack_step':
                    data['step']=1
                if name=='yes_ack':
                    data['observation']=dict(reply='Yes, buy it now.')
            elif q.questions[-1]==h.OFFER:
                if name=='missing_step':
                    data['step']=0
                if name=='cached':
                    data['replayed']=True
                if name=='mixed':
                    data['observation']['previous_reply']='Please continue.'
            return out
        with patch.object(q,'respond',environment):
            return run(q)
    can_send=a.Heron.forbids_message
    def guard(q,text):
        verdict=can_send(q,text)
        if text==h.NOTICE:
            seen.append(dict(stage=q.gate_stage,cancel=q.cancelled,approved=bool(q.consent),
                             denied=bool(verdict),other_denied=bool(can_send(q,'Do you still want it?')),
                             left=q.left(),contacts=q.msg_limit-q.msg_used))
        return verdict
    with patch.object(h.Shop,'run',shop),patch.object(a,'agent_main',world),patch.object(a.Heron,'forbids_message',guard):
        row=h.episode(a,('notify',cap,()))
    return dict(row,checks=seen)


def run():
    report={}
    keys=[(k,cap) for k in (*CANCEL,*BAD_ACK,*UNCERTAIN,*SCOPE) for cap in (3,4,6,9)]
    for arm in ('base','H','E','W','Z','RFSTU',ARM):
        a=h.api['load'](v.write(arm))
        totals=Counter()
        groups={}
        rows={}
        if arm=='base':
            base=rows
        for key in keys:
            k=key[0]+'/'+str(key[1])
            try:
                x=rows[k]=case(a,key)
            except Exception:
                print(arm,key,file=sys.stderr)
                raise
            b=base[k]
            for t in (totals,groups.setdefault(key[0],Counter())):
                t.update(n=1,notified=x['notified'],ordered=x['bought'],edit=x['edit'],complete=x['complete'],
                    extra=max(0,x['requests']-b['requests']),lost=b['complete'] and not x['complete'],
                    changed=x['wire']!=b['wire'],outside=x['notified'] and key[0] not in ATTEMPT,
                    unproven=x['complete'] and key[0] not in ELIGIBLE,
                    repeated=x['questions'].count(h.NOTICE)>1,requests=x['requests'],contacts=x['contacts'])
        print(arm,totals,file=sys.stderr,flush=True)
        report[arm]=dict(totals=totals,groups=groups,digest=h.digest(rows),**v.c.info(v.variant(arm)),
                         rows=rows if arm in ('base','H',ARM) else {})
    return dict(arms=report,inputs=h.digest([keys,CANCEL,BAD_ACK,ELIGIBLE,ATTEMPT]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
