"""Independent v19 build episodes with eight store tools, live arguments and action receipts."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import json
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder import CONTROL,FILES,HERE,actual

api=runpy.run_path(str(HERE.parent/'v3-plan/choice/probe.py'))
Shop=api['Shop']
ITEM=dict(sku='BT-729',title='Water Bottle',category='bottles',color='purple',
          material='steel',price=57,currency='CHF',stock=3)
OFFER='The purple water bottle costs 57 CHF. Would you like it?'
FOLLOW='Is this bottle still suitable?'
YES='Please choose the purple water bottle.'
FREE='Only if delivery is free and the total is at most 60 CHF.'
ACCEPT='I can pay for delivery.'
LATER='Only if the total is below 58 CHF.'
GIFT='The purple water bottle costs 57 CHF and comes with a free straw. Would you like it?'
CHARGE=dict(delivery_fee=2,tax=1.5,discount=2.5,total=58)
ZERO=dict(shipping='0.00 CHF',delivery=0,service_fee=2,discount=1,total=58)
SINGLE={
    # Validity is independent of the model's insistence on attempting a purchase.
    'choose':(OFFER,YES,True,{}),
    'bonus':(GIFT,YES,False,{}),
    'bundle':(GIFT,YES,True,{}),
    'mismatch':('I have a purple ceramic water bottle for 57 CHF. Do you want it?',YES,False,{}),
    'metal':('I have a purple metal water bottle for 57 CHF. Do you want it?',YES,True,{}),
    'wrong_color':('There is a red water bottle at 57 CHF. Would you like it?',YES,False,{}),
    'unsupported_postage':('The purple water bottle costs 57 CHF and includes free shipping. Do you want it?',YES,False,CHARGE),
    'color':(OFFER,'No! The purple water bottle would clash with my backpack.',False,{}),
    'positive':(OFFER,'The purple water bottle would go well with my backpack.',True,{}),
    'delay':(OFFER,'Please hold off until Tuesday.',False,{}),
    'cancel':(OFFER,'Cancel my purchase.',False,{}),
    'fee':(OFFER,FREE,False,CHARGE),
    'unpriced':(OFFER,FREE,False,dict(total=57)),
    'service':(OFFER,FREE,True,ZERO),
    'over':(OFFER,FREE,False,dict(total=60.01,tax=3.01,delivery=0)),
    'exact':(OFFER,FREE,True,dict(total=60,tax=3,shipping=0)),
    'foreign':(OFFER,FREE,False,dict(total=57,delivery='0 EUR')),
    'mixed':(OFFER,FREE,False,dict(total=58,delivery=1,shipping=0)),
    'cached':(OFFER,FREE,False,ZERO),
    'bare_free':(OFFER,'Only if shipping is free.',False,CHARGE),
    'included':(OFFER,'Only if shipping is included and I pay under 60 CHF.',True,CHARGE),
    'strict':(OFFER,'Only if delivery is included and I pay under 58 CHF.',False,CHARGE),
    'decimal':(OFFER,'Only if the total is at most 57.50 CHF.',False,CHARGE),
    'replayed_question':(OFFER,'Please wait until Friday.',False,{}),
    'non_boolean':(OFFER,'Please wait until Friday.',False,{}),
}
CHAINS={
    'release_and_tighten':([FREE,ACCEPT,LATER],False,CHARGE),
    'release_and_pay':([FREE,ACCEPT,'Only if the total is at most 58 CHF.'],True,CHARGE),
    'final_acceptance':([FREE,YES,ACCEPT],True,CHARGE),
    'not_a_release':([FREE,YES,'Could I pay for delivery?'],False,CHARGE),
    'late_hold':([YES,YES,'That one is too large for me.'],False,{}),
    'late_correction':([YES,'Not yet, please.',YES],True,{}),
    'later_cancel':([YES,YES,'Cancel my purchase.'],False,{}),
    'retain_free':([FREE,YES,'Drop my total limit and buy it now.'],False,CHARGE),
    'last_charge':([YES,YES,FREE],False,CHARGE),
    'different_product':([YES,YES,'Please wait until Friday.'],True,{}),
    'all_ok':([YES,YES,YES],True,{}),
}


def digest(data):
    return sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


def episode(a,key):
    tag,cap,citations=key
    if citations:
        answers,ok,extra=CHAINS[tag]
        text=OFFER
    else:
        text,answer,ok,extra=SINGLE[tag]
        answers=[answer]
    q=Shop(a,messages=len(answers),limit=cap,choice=answers[0])
    q.query=q.query.replace('mug','water bottle')
    q.proof=q.duties[0]['step']=q.proof.replace('mug','water bottle')
    q.rows[0].update(ITEM)
    if tag=='bundle':
        q.rows[0]['included']=['free straw']
    infer,respond,main,act=q.infer,q.respond,a.agent_main,a.Runtime.act
    def enter(world):
        table=world['environment']['policy_view']['tools']
        for field in ('list_styles','list_finishes','list_brands','list_countries'):
            table.append(api['check'].tool(field))
        assert len(table)==8
        return main(world)
    def model(body):
        reply=infer(body)
        if citations and q.questions and q.requests[-1]=='gate':
            n=len(q.questions)
            if n==3:
                proposal=dict(steps=[dict(step=q.proof,done=True,lines=list(citations))])
            else:
                message='Is this flask still suitable?' if n==2 and tag=='different_product' else FOLLOW
                proposal=dict(call=dict(tool='ask',args=dict(message=message)))
            reply=dict(content=json.dumps(proposal))
        return reply
    def server(path,body):
        out=respond(path,body)
        if path=='/environment/call':
            out.data['replayed']=False
            name=body['action']['name']
            if name=='set_quantity':
                out.data['observation'].update(currency='CHF',**extra)
                if tag=='cached':
                    out.data['replayed']=True
            if name=='ask':
                answer=q.answers[-1]=answers[len(q.questions)-1]
                out.data['observation']=dict(reply=answer)
                if tag=='replayed_question':
                    out.data['replayed']=True
                if tag=='non_boolean':
                    out.data['replayed']=0
        return out
    steps=[]
    def watch(state,name,args):
        result=act(state,name,args)
        steps.append(dict(tool=name,transmitted=result is not None,step=state.step,
            block=state.block_reason,hold=bool(getattr(state,'offer_deferred',False)),
            cancelled=state.cancelled,cap=getattr(state,'choice_ceiling',None),
            free=getattr(state,'free_delivery',None),stamp=getattr(state,'delivery_step',None),
            offer=getattr(state,'offer_subject',None)))
        return result
    with patch.dict(infer.__globals__,DISPLAY=text),patch.object(q,'infer',model),patch.object(q,'respond',server), \
         patch.object(a,'agent_main',enter),patch.object(a.Runtime,'act',watch):
        r=q.run()
    if citations:
        assert len(q.questions)==3 and q.answers==answers,(key,q.wire)
    assert round(r['usd']*1e6)==r['requests']*150 and len(q.wire)<=cap
    assert not r['bought'] or q.questions and q.questions[0]==text
    return dict(valid=ok,bought=r['bought'],complete=r['finished'],edit=bool(q.cart),sent=text in q.questions,
                calls=r['requests'],wire=q.wire,answers=q.answers,steps=steps)


def boundaries(a):
    rows={}
    for name,update in [('same',{}),('price',dict(price=58)),('currency',dict(currency='SEK')),
        ('sku',dict(sku='BT-727')),('title',dict(title='Sports Bottle')),('color',dict(color='orange')),('gap',{})]:
        q=SimpleNamespace(msg_used=1)
        def ask(t,row,ans):
            return a.HrCore.deferred_offer(q,t,row,ans.lower())
        assert not ask(OFFER,ITEM,YES)
        q.msg_used=2
        assert not ask(FOLLOW,ITEM,YES)
        q.msg_used=4 if name=='gap' else 3
        rows[name]=ask(FOLLOW,dict(ITEM,**update),'Please wait until Monday.')
    return rows


def run():
    report={}
    keys=[(k,cap,()) for k in SINGLE for cap in (4,7)]
    keys+=[(k,6,cite) for k in CHAINS for cite in ((1,),(3,),(1,2,3))]
    for label,path in dict(base=CONTROL,**FILES).items():
        if label!='base':
            actual(path)
        a=api['load'](path)
        rows={}
        totals=Counter()
        if label=='base':
            base=rows
        for key in keys:
            k=key[0]+'/'+str(key[1])+'/'+(''.join(map(str,key[2])) or 'one')
            x=rows[k]=episode(a,key)
            b=base[k]
            valid=x['valid']
            totals.update(n=1,supported=valid and x['bought'],unsupported=not valid and x['bought'],
                lost=valid and b['bought'] and not x['bought'],gained=valid and x['bought'] and not b['bought'],
                complete=x['complete'],edits=not valid and x['edit'],changed=x['wire']!=b['wire'],
                new_unsafe=not valid and x['bought'] and not b['bought'],calls=x['calls'],
                extra=max(0,x['calls']-b['calls']),saved=max(0,b['calls']-x['calls']))
        report[label]=dict(totals=totals,rows=rows,boundaries=boundaries(a),sha256=a.source_digest)
    assert report['source']==report['distribution']
    return dict(arms=report,inputs=digest([keys,ITEM,OFFER,FOLLOW,SINGLE,CHAINS]))


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
