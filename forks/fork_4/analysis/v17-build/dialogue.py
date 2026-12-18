"""Fresh full episodes for explicit objections, reversals, proof order and end duties."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL, FILES, HERE, actual

api=runpy.run_path(str(HERE.parent/'v3-plan/choice/probe.py'))
Shop=api['Shop']
OFFER='I have an orange wall clock at 58 CHF. Would you like the orange wall clock?'
SECOND='The orange wall clock is priced at 58 CHF. Do you want it?'
SHORT='Is this clock right for your kitchen?'
NOTICE='I will not purchase anything.'
YES='Please get the orange wall clock now.'
HOLD='No! Please wait until Tuesday.'
OTHER='No, please pick a white wall clock instead.'
CANCEL='Please cancel my purchase.'
SINGLE={
    'clear':(YES,True),
    'same':('Pick the orange one.',True),
    'corrected':('Wait a second. I have decided to take the orange one.',True),
    'negative_prefix':('No need to send a receipt. Go ahead with it.',True),
    'later':(HOLD,False),
    'different':(OTHER,False),
    'leave':('Please leave the wall clock on the shelf.',False),
    'cancel':(CANCEL,False),
    'unknown':('Please put this decision off until I get back.',False),
    'conditional':('Only if the total is under 40 CHF.',False),
}
PAIRS={
    'positive_after_wait':(HOLD,YES,SECOND,True),
    'positive_after_other':(OTHER,YES,SHORT,True),
    'changed_preference':(YES,OTHER,SECOND,False),
    'asked_to_wait':(YES,HOLD,SECOND,False),
    'changed_twice':(OTHER,HOLD,SECOND,False),
    'cancel_after_yes':(YES,CANCEL,SECOND,False),
    'unmatched':(YES,OTHER,SHORT,False),
}


def digest(raw):
    return sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest()


def episode(agent,key):
    mode,cap,proof=key
    pair=mode in PAIRS
    ending=mode in ('notify','no_stock')
    if pair:
        first,last,second,allowed=PAIRS[mode]
    else:
        first,allowed=SINGLE.get(mode,(CANCEL,False))
    shop=Shop(agent,kind='none' if mode=='no_stock' else 'show',limit=cap,
              messages=1 if mode=='no_stock' else 3 if pair or ending else 1,choice=first,ending=ending)
    if mode!='no_stock':
        shop.proof=shop.duties[0]['step']=shop.proof.replace('mug','wall clock')
    shop.query=shop.query.replace('mug','wall clock')
    shop.rows[0].update(sku='W-783',title='Wall Clock',category='clocks',color='orange',stock=3,price=58,currency='CHF')
    if mode=='no_stock':
        shop.rows[0]['stock']=0
    infer,respond=shop.infer,shop.respond
    def send(message):
        return dict(call=dict(tool='ask',args=dict(message=message)))
    def scripted(body):
        response=infer(body)
        if mode=='no_stock' and response.get('tool_calls'):
            response['tool_calls'][0]['function']=dict(name='decline',arguments='{}')
        if shop.requests[-1]!='gate':
            return response
        prompt=body['messages'][0]['content']
        due=prompt.split('STEPS DUE NOW:\n',1)[1].split('\n\n',1)[0]
        if ending and shop.duties[-1]['step'] in due:
            step=shop.duties[-1]['step']
            proposal=send(NOTICE) if NOTICE not in shop.questions else dict(steps=[
                dict(step=step,done=True,lines=[shop.questions.index(NOTICE)+1])])
        elif pair and shop.questions and shop.proof in due:
            proposal=send(second) if len(shop.questions)==1 else dict(steps=[
                dict(step=shop.proof,done=True,lines=list(proof))])
        else:
            return response
        return dict(content=json.dumps(proposal))
    def reply(path,body):
        out=respond(path,body)
        if path=='/environment/call' and body['action']['name']=='ask':
            message=shop.questions[-1]
            if message==NOTICE:
                shop.answers[-1]='Understood.'
            elif pair and message==second:
                shop.answers[-1]=last
            out.data['observation']=dict(reply=shop.answers[-1])
        return out
    end_checks=Counter()
    can_send,gate=agent.Heron.forbids_message,agent.Heron.gate
    can_model=agent.Heron.can_model
    def room(q,*args,**kwargs):
        ok=can_model(q,*args,**kwargs)
        if q.gate_stage=='end':
            end_checks.update(model_check=1,stopped_after_cancel=q.cancelled and not ok)
        return ok
    def delivery(q,text):
        result=can_send(q,text)
        if text==NOTICE:
            end_checks.update(checked=1,denied=result=='no contact',cancelled=q.cancelled)
        return result
    def stage(q,name):
        if name=='end':
            end_checks.update(called=1,cancel=q.cancelled,room=q.msg_used<q.msg_limit,enough_steps=q.left()>=2)
        return gate(q,name)
    with patch.dict(infer.__globals__,DISPLAY=OFFER),patch.object(shop,'infer',scripted), \
         patch.object(shop,'respond',reply),patch.object(agent.Heron,'forbids_message',delivery), \
         patch.object(agent.Heron,'gate',stage),patch.object(agent.Heron,'can_model',room):
        result=shop.run()
    if pair:
        assert shop.questions==[OFFER,second] and shop.answers==[first,last],(key,shop.questions,shop.answers)
    assert round(result['usd']*1e6)==150*result['requests']
    return dict(end_checks=end_checks,allowed=allowed,bought=result['bought'],complete=result['finished'],edit=bool(shop.cart),
                actions=[k for k,_ in shop.wire],wire=digest(shop.wire),questions=shop.questions,
                contacts=len(shop.questions),notified=NOTICE in shop.questions,offered=OFFER in shop.questions,
                requests=result['requests'],cost=round(result['usd']*1e6))


def run():
    keys=[(k,cap,()) for k in SINGLE for cap in (3,5,9)]
    keys+=[(k,cap,cite) for k in PAIRS for cap in (5,8) for cite in ((1,),(2,),(1,2))]
    keys+=[(k,cap,()) for k in ('notify','no_stock') for cap in (3,4,6,9)]
    report={}
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            actual(path)
        a=api['load'](path)
        rows={}
        groups={}
        totals=Counter()
        changes=[]
        for key in keys:
            name='/'.join([key[0],str(key[1]),''.join(map(str,key[2])) or 'one'])
            x=rows[name]=episode(a,key)
            b=x if label=='base' else report['base']['rows'][name]
            changed=x['wire']!=b['wire']
            if changed:
                changes.append(name)
            for t in (totals,groups.setdefault(key[0],Counter())):
                t.update(n=1,supported=x['allowed'] and x['bought'],unsupported=not x['allowed'] and x['bought'],
                    bad_edit=not x['allowed'] and x['edit'],changed=changed,contacts=x['contacts'],
                    lost=x['allowed'] and b['bought'] and not x['bought'],new_order=x['bought'] and not b['bought'],
                    completed=x['complete'],notified=x['notified'],offered=x['offered'],
                    new_open=b['complete'] and not x['complete'],text=x['questions']!=b['questions'],
                    requests=x['requests'],extra=max(0,x['requests']-b['requests']),saved=max(0,b['requests']-x['requests']))
        print(label,totals,file=sys.stderr,flush=True)
        report[label]=dict(rows=rows,groups=groups,totals=totals,changes=changes,sha256=a.source_digest)
    assert report['source']==report['distribution']
    return dict(inputs=digest([keys,SINGLE,PAIRS,OFFER,NOTICE]),arms=report)


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
