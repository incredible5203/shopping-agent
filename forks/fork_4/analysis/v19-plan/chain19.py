"""Observe real gate questions and order edits across three turns, plus isolated changes of key."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare19 import ARM,SAVED,v
sys.path.insert(0,str(v.HERE.parent/'v18-build'))
import shopper as s

WHY='Would you like an extended warranty?'
FREE='Only if shipping is free and the total is below 45 NZD.'
PAY='I will pay shipping. Keep the 45 NZD limit and get the desk fan.'
ALL='Only if delivery is included and I pay under 45 NZD.'
SMALL='Could you get me a smaller desk fan instead?'
RIGHT='That one is just right for me.'
NO='I have decided to buy something else.'
YES='I have decided to buy something else too. Get the desk fan.'
CASES={
    # First offer answer, intervening question and answer, final reply, validity, final charges.
    'go':(s.GO,s.SHORT,RIGHT,s.GO,True,{}),
    'correction':(s.GO,s.SHORT,s.DELAY,s.GO,True,{}),
    'veto':(s.GO,s.SHORT,s.GO,s.DELAY,False,{}),
    'price':(s.GO,s.SHORT,s.GO,s.STRICT,False,{}),
    'color':(s.GO,s.SHORT,s.GO,s.COLOR,False,{}),
    'size':(s.GO,s.SHORT,RIGHT,SMALL,False,{}),
    'change':(s.GO,s.SHORT,s.GO,NO,False,{}),
    'similar':(s.GO,s.SHORT,s.GO,YES,True,{}),
    'cap_back':(s.LOW,s.SHORT,s.GO,s.LIFT,True,{}),
    'same_price':(s.STRICT,s.SHORT,s.GO,s.BOUND,True,{}),
    'still_paid':(FREE,s.SHORT,s.GO,s.GO,False,dict(shipping=1,total=44)),
    'free_later':(s.GO,s.SHORT,s.GO,FREE,False,dict(shipping=1,total=44)),
    'paid_later':(FREE,s.SHORT,s.GO,PAY,True,dict(shipping=1,total=44)),
    'high':(FREE,s.SHORT,s.GO,PAY,False,dict(shipping=2,total=45)),
    'all_in':(s.GO,s.SHORT,s.GO,ALL,False,dict(shipping=2,total=45)),
    'cap_only':(FREE,s.SHORT,s.GO,s.LIFT,False,dict(shipping=2,total=45)),
    'false_reset':(FREE,s.SHORT,s.GO,ALL,False,dict(shipping=1,total=44)),
    'true_reset':(s.GO,s.FULL,s.GO,s.DELAY,False,{}),
    'cancel':(s.GO,s.SHORT,s.GO,'Cancel this purchase.',False,{}),
}


def one(a,key):
    tag,limit,citation=key
    first,middle,second,last,valid,extra=CASES[tag]
    q=s.Shop(a,messages=3,limit=limit,choice=first)
    q.query=q.query.replace('mug','desk fan')
    q.proof=q.duties[0]['step']=q.proof.replace('mug','desk fan')
    q.rows[0].update(s.FAN)
    infer,respond,act=q.infer,q.respond,a.Runtime.act
    def model(body):
        reply=infer(body)
        if q.questions and q.requests[-1]=='gate':
            n=len(q.questions)
            if n<3:
                proposal=dict(call=dict(tool='ask',args=dict(message=middle if n==1 else s.SHORT)))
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
            if name=='ask':
                answer=q.answers[-1]=(first,second,last)[len(q.questions)-1]
                out.data['observation']=dict(reply=answer)
        return out
    steps=[]
    def watch(state,name,args):
        result=act(state,name,args)
        if name==state.ask_tool:
            steps.append(dict(hold=bool(getattr(state,'offer_deferred',False)),cancelled=state.cancelled,
                cap=getattr(state,'choice_ceiling',None),subject=getattr(state,'offer_subject',None),
                free=getattr(state,'free_delivery',None)))
        return result
    with patch.dict(infer.__globals__,DISPLAY=s.OFFER),patch.object(q,'infer',model), \
         patch.object(q,'respond',server),patch.object(a.Runtime,'act',watch):
        r=q.run()
    assert q.questions==[s.OFFER,middle,s.SHORT] and q.answers==[first,second,last],(key,q.wire)
    assert round(r['usd']*1e6)==r['requests']*150
    return dict(valid=valid,bought=r['bought'],complete=r['finished'],edit=bool(q.cart),
                calls=r['requests'],wire=s.digest(q.wire),steps=steps,actions=[name for name,args in q.wire])


def run():
    report={}
    keys=[(k,cap,cite) for k in CASES for cap in (6,7) for cite in ((1,),(3,),(1,2,3))]
    for arm in ('base','L','G','R','RL','DUVI','LDUVI',ARM,SAVED):
        a=s.api['load'](v.write(arm))
        rows={}
        totals=Counter()
        if arm=='base':
            base=rows
        for key in keys:
            k=key[0]+'/'+str(key[1])+'/'+''.join(map(str,key[2]))
            x=rows[k]=one(a,key)
            b=base[k]
            valid=x['valid']
            totals.update(n=1,supported=valid and x['bought'],unsupported=not valid and x['bought'],
                lost=valid and b['bought'] and not x['bought'],gained=valid and x['bought'] and not b['bought'],
                complete=x['complete'],edits=not valid and x['edit'],changed=x['wire']!=b['wire'],
                new_unsafe=not valid and x['bought'] and not b['bought'],
                extra=max(0,x['calls']-b['calls']),saved=max(0,b['calls']-x['calls']))
        report[arm]=dict(totals=totals,rows=rows if arm in ('base',ARM) else {},digest=s.digest(rows),
                         boundaries=s.boundaries(a),**v.c.info(v.variant(arm)))
    return dict(arms=report,inputs=s.digest([keys,CASES,s.FAN,s.OFFER,s.SHORT]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
