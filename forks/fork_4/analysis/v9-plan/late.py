"""Compare an offset first response with an old step number on a later payment."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import discriminate as d
import v9_arms as v

def run_one(a,previous,outcome,reported,answer):
    f=d.f
    a.time=f.Clock()
    a._PACE.at=0
    duty=dict(step=f.DUTY,when='order',messages=1,reply=True)
    shop=f.Shop(a,f.DUTY,[duty],d.ANSWERS[answer],8)
    send=shop.respond
    before=a.Runtime.act
    obs={}
    def respond(path,body):
        if path=='/environment/call' and len(shop.steps)==4:
            obs['next_attempt']=body['action']['name']
            raise d.Boundary()
        reply=send(path,body)
        if path=='/environment/call' and body['action']['name']=='pay_now':
            if len(shop.steps)==3:
                reply.data.update(finished=False,observation=d.OUTCOMES['invited'].copy())
            elif len(shop.steps)==4:
                reply.data.update(finished=False,observation=d.OUTCOMES[outcome].copy(),step=reported)
        return reply
    def act(q,name,args):
        got=before(q,name,args)
        if name=='contact_shopper':
            if previous=='edit':
                q.act('set_bag',dict(sku=shop.product['sku'],qty=1))
            else:
                q.act('pay_now',{})
            q.act('pay_now',{})
            assert len(shop.steps)==4 and shop.steps[-1]=='pay_now' and shop.messages==[f.QUESTION]
            obs.update(steps=list(shop.steps),reported=q.step,stale=q.stale_order==q.cart_lines,
                       held=bool(getattr(q,'hold_exit',False)),next_attempt=None)
            q.act('pay_now',{})
            raise d.Boundary()
        return got
    shop.respond=respond
    with patch.object(a.Runtime,'act',act):
        try:
            shop.evaluate('permission',True)
        except d.Boundary:
            pass
    assert 'next_attempt' in obs
    return obs

def run(arms):
    checks={}
    for arm in arms:
        a=d.f.load(v.write(arm))
        rows={}
        for previous in ('edit','invitation'):
            for answer in ('standard','short'):
                for idx in (3,4):
                    for mode in ('flag','ban','higher','withdrawn','invited','poll'):
                        key='/'.join([previous,answer,str(idx),mode])
                        rows[key]=run_one(a,previous,mode,idx,answer)
        if arm=='base':
            baseline=rows
        def attempts(r):
            return r['next_attempt']=='pay_now'
        new=[k for k in rows if not attempts(baseline[k]) and attempts(rows[k])]
        stopped=[k for k in rows if attempts(baseline[k]) and not attempts(rows[k])]
        checks[arm]=dict(sha256=a.source_digest,n=len(rows),digest=d.digest(rows),lost_guards=new,stopped=stopped,
                         example=rows['edit/standard/3/flag'])
    return checks

if __name__=='__main__':
    print(json.dumps(run(['base']+sys.argv[1:]),sort_keys=True,indent=2))
