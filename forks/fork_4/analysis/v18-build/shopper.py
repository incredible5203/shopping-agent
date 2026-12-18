"""Fresh full episodes on the real entrypoint, plus direct probes of the offer identity boundary."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL, FILES, HERE, actual

api=runpy.run_path(str(HERE.parent/'v3-plan/choice/probe.py'))
Shop=api['Shop']
FAN=dict(sku='VN-86',title='Desk Fan',category='fans',price=43,currency='NZD',stock=2,color='black')
OFFER='The black desk fan is 43 NZD. Does it work for you?'
FULL='I found a black desk fan for 43 NZD. Do you want it?'
SHORT='Is that fan right for your office?'
GO='Please pick this black desk fan.'
DELAY='Please leave it for another day!'
SIZE='Please get me a larger desk fan instead.'
COLOR='I need it in blue, not black!'
BOUND='Only if the total is no more than 43 NZD.'
STRICT='Only if the total is less than 43 NZD.'
LOW='Only if the total is under 39 NZD.'
LIFT='Drop my spending limit and order the desk fan now.'
ONE={
    'positive':(GO,True,{}),
    'correction':('Not yet. On second thought, buy this fan.',True,{}),
    'right_color':('I need it in black, not blue!',True,{}),
    'right_size':('I want this fan, not a smaller one.',True,{}),
    'delay':(DELAY,False,{}),
    'other_size':(SIZE,False,{}),
    'other_color':(COLOR,False,{}),
    'inclusive':(BOUND,True,dict(shipping=2.75,discount=3,tax=0.25,total=43)),
    'exclusive':(STRICT,False,dict(shipping=2.75,discount=3,tax=0.25,total=43)),
    'penny_below':(STRICT,True,dict(tax=0.99,discount=1,total=42.99)),
    'penny_above':(BOUND,False,dict(shipping=0.01,total=43.01)),
    'real_rebate':(LOW,True,dict(shipping=2.5,tax=1.5,discount=9,total=38)),
    'new_fees':(LOW,False,dict(shipping=2.5,tax=1.5,discount=8,total=39)),
    'wrong_currency':('Only if the total is at most 50 AUD.',False,{}),
    'unreconciled':(LOW,False,dict(total=37,discount=1)),
    'cancel':('Cancel the purchase.',False,{}),
}
TWO={
    'reconsider':(DELAY,GO,SHORT,True),
    'resize':(GO,SIZE,SHORT,False),
    'follow_color':(GO,COLOR,SHORT,False),
    'follow_delay':(GO,DELAY,SHORT,False),
    'unrelated':(GO,'Not yet, please.','Would you like an extended warranty?',True),
    'similar_name':(GO,DELAY,'Is that floor fan right for your office?',True),
    'direct_release':(LOW,LIFT,SHORT,True),
    'renew_limit':(BOUND,LOW,SHORT,False),
    'ordinary_yes':(LOW,GO,FULL,False),
    'replace_limit':(LOW,BOUND,FULL,True),
    'end_after_condition':(BOUND,'Cancel this purchase.',FULL,False),
}


def digest(row):
    return sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()


def episode(a,key):
    tag,limit,citation=key
    if tag in TWO:
        first,last,follow,valid=TWO[tag]
        extra={}
    else:
        first,valid,extra=ONE[tag]
    q=Shop(a,messages=3 if citation else 1,limit=limit,choice=first)
    q.query=q.query.replace('mug','desk fan')
    q.proof=q.duties[0]['step']=q.proof.replace('mug','desk fan')
    q.rows[0].update(FAN)
    infer,respond,act=q.infer,q.respond,a.Runtime.act
    def model(body):
        reply=infer(body)
        if citation and q.questions and q.requests[-1]=='gate':
            if len(q.questions)==1:
                proposal=dict(call=dict(tool='ask',args=dict(message=follow)))
            else:
                proposal=dict(steps=[dict(step=q.proof,done=True,lines=list(citation))])
            reply=dict(content=json.dumps(proposal))
        return reply
    def server(path,body):
        out=respond(path,body)
        if path=='/environment/call':
            name=body['action']['name']
            if name=='set_quantity':
                out.data['observation'].update(currency='NZD',**extra)
            if name=='ask' and citation and len(q.questions)==2:
                q.answers[-1]=last
                out.data['observation']=dict(reply=last)
        return out
    steps=[]
    def watch(state,name,args):
        paid=state.cart_total() if name==state.buy_tool else None
        result=act(state,name,args)
        if name in (state.ask_tool,state.buy_tool):
            steps.append(dict(tool=name,transmitted=result is not None,step=state.step,
                hold=bool(getattr(state,'offer_deferred',False)),cancelled=state.cancelled,
                cap=getattr(state,'choice_ceiling',None),subject=getattr(state,'offer_subject',None),
                cost=paid))
        return result
    with patch.dict(infer.__globals__,DISPLAY=OFFER),patch.object(q,'infer',model), \
         patch.object(q,'respond',server),patch.object(a.Runtime,'act',watch):
        r=q.run()
    assert q.questions==([OFFER,follow] if citation else [OFFER]),(key,q.questions)
    assert q.answers==([first,last] if citation else [first]),(key,q.answers)
    assert round(r['usd']*1e6)==r['requests']*150
    return dict(valid=valid,bought=r['bought'],complete=r['finished'],edit=bool(q.cart),
                calls=r['requests'],cost=round(r['usd']*1e6),wire=q.wire,steps=steps)


def boundaries(a):
    # Method-level probes isolate changing identity without fabricating a catalog action.
    from types import SimpleNamespace
    report={}
    for name,update in [('same',{}),('price',dict(price=44)),('sku',dict(sku='VN-89')),
                        ('title',dict(title='Floor Fan')),('unit',dict(currency='AUD')),
                        ('color',dict(color='orange')),('gap',{})]:
        q=SimpleNamespace(msg_used=1)
        def ask(text,row,reply):
            return a.HrCore.deferred_offer(q,text,row,reply.strip().lower())
        assert not ask(OFFER,FAN,GO)
        q.msg_used=3 if name=='gap' else 2
        report[name]=ask(SHORT,dict(FAN,**update),DELAY)
    q=SimpleNamespace(msg_used=1)
    ask(OFFER,FAN,LOW)
    caps=[getattr(q,'choice_ceiling',None)]
    for i,(text,reply) in enumerate([(SHORT,LIFT),(FULL,STRICT),(SHORT,GO)],2):
        q.msg_used=i
        ask(text,FAN,reply)
        caps.append(getattr(q,'choice_ceiling',None))
    q=SimpleNamespace(msg_used=1)
    ask(OFFER,FAN,GO)
    q.msg_used=2
    first=ask(SHORT,FAN,GO)
    q.msg_used=3
    second=ask(SHORT,FAN,DELAY)
    return dict(match=report,caps=caps,consecutive_short=[first,second])


def run():
    keys=[(k,cap,()) for k in ONE for cap in (4,7)]
    keys+=[(k,6,cite) for k in TWO for cite in ((1,),(2,),(1,2))]
    report={}
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            actual(path)
        a=api['load'](path)
        groups={}
        totals=Counter()
        rows={}
        if label=='base':
            base=rows
        for key in keys:
            k=key[0]+'/'+str(key[1])+'/'+(''.join(map(str,key[2])) or 'one')
            x=rows[k]=episode(a,key)
            b=base[k]
            for t in (groups.setdefault(key[0],Counter()),totals):
                t.update(n=1,supported=x['valid'] and x['bought'],unsupported=not x['valid'] and x['bought'],
                         lost=x['valid'] and b['bought'] and not x['bought'],added=x['bought'] and not b['bought'],
                         complete=x['complete'],new_open=b['complete'] and not x['complete'],
                         rejected_edits=not x['valid'] and x['edit'],changed=x['wire']!=b['wire'],
                         calls=x['calls'],extra=max(0,x['calls']-b['calls']),saved=max(0,b['calls']-x['calls']))
        print(label,totals,file=sys.stderr,flush=True)
        report[label]=dict(rows=rows,groups=groups,totals=totals,sha256=a.source_digest,boundaries=boundaries(a))
    assert report['source']==report['distribution']
    return dict(arms=report,inputs=digest([ONE,TWO,FAN,keys,OFFER]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
