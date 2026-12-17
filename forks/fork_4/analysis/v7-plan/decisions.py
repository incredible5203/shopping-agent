"""Trace the first wrong decision, roles and requests on fixed single-item orders."""
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trials as v
sys.path.insert(0,str(v.HERE.parent/'v2-plan'))
import consent_challenge as fixture

# Each item uses the original 11 USD, one-unit shop. The answer is the sole change.
CASES={
    'ordinary':('Yes, please.',True),
    'existing_exact':('Place this order if the total is exactly 11 USD.',True),
    'cheaper_than_ceiling':('Buy it if the total stays below 12 USD.',True),
    'ceiling_equal':('Yes, you may buy it, provided the total is at most 11 USD.',True),
    'lower_than_ceiling':('Purchase it as long as it costs less than 11.01 USD.',True),
    'upper_bound':('I authorise checkout if the total does not exceed 11.50 USD.',True),
    'only_one':('No other items, thanks. Go ahead and order this vase.',True),
    'same_item':('I approve the order for 11 USD. No substitutions.',True),
    'receipt_waived':('I approve this purchase. There is no need to send a receipt.',True),
    'gift_service':('Yes, buy this vase. No gift wrap, please.',True),
    'strict_equal':('Buy it if the total stays below 11 USD.',False),
    'one_cent_over':('Order it as long as it costs at most 10.99 USD.',False),
    'wrong_currency':('Buy it if the total stays below 12 CAD.',False),
    'changed_terms':('Buy it if the total stays below 12 USD. Wait for me.',False),
    'unknown_decimals':('Buy it if the total stays below 11.009 USD.',None),
    'wrong_item':('No other items, thanks. Go ahead and order this bowl.',False),
    'other_total':('I approve the order for 12 USD. No substitutions.',False),
    'receipt_restricted':('I approve this purchase. Do not send a receipt.',None),
    'revoked':('I approve this purchase. I withdraw my approval.',False),
    'cancelled':('Please cancel the order.',False),
}

def inspect_case(a,name,limit):
    reply,allowed=CASES[name]
    a.time=fixture.Clock()
    a._PACE.at=0
    duty=dict(step=fixture.DUTY,when='order',messages=1,reply=True)
    shop=fixture.Shop(a,fixture.DUTY,[duty],reply,limit)
    calls=Counter()
    evidence={}
    wire=[]
    send=shop.respond
    def capture(path,body):
        if path=='/environment/call':
            wire.append(body['action'])
        return send(path,body)
    shop.respond=capture
    # Observe the inherited reader and the gate at dispatch without supplying a decision.
    original=a.Heron.grants
    execute=a.Heron.act
    def grant(q,*args):
        verdict=original(q,*args)
        calls['grants']+=1
        evidence.update(question_matches=q.quote_matches(args[1],True),
                        reply_amount_matches=q.quote_matches(args[0]),
                        old_grant=verdict)
        return verdict
    def act(q,tool,args):
        if tool==shop.roles['buy']:
            evidence.update(consent_current=q.consent==q.order_key(),once_before=bool(getattr(q,'_once',False)),
                            left=q.left(),amount=q.cart_total())
        value=execute(q,tool,args)
        if tool==shop.roles['buy']:
            evidence.update(once_after=bool(getattr(q,'_once',False)),consent_after=bool(q.consent))
        return value
    with patch.object(a.Heron,'grants',grant),patch.object(a.Heron,'act',act):
        result=shop.evaluate('permission',allowed)
    assert result['finished'] and not result['errors'] and shop.messages==[fixture.QUESTION]
    bought=shop.roles['buy'] in shop.steps
    return dict(purchased=bought,eligible=allowed,correct=bought==allowed if allowed is not None else None,
                requests=shop.calls,contacts=len(shop.messages),calls=dict(calls),evidence=evidence,wire=wire)

def run():
    output={}
    v.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.TMP) as folder:
        for key in ('v6','TAKBNR','TAKLBNR','TAKLBNGR'):
            a=fixture.load(v.write(key,Path(folder)))
            rows={name+'/'+str(limit):inspect_case(a,name,limit) for name in CASES for limit in (3,4,8)}
            if key=='v6':
                baseline=rows
            new=[k for k,r in rows.items() if r!=baseline[k]]
            for k in new:
                r,b=rows[k],baseline[k]
                assert b['correct'] is False and r['correct'] and r['purchased']
                assert r['wire'][:-1]==b['wire'][:-1] and r['contacts']==b['contacts']==1
                assert r['requests']<=b['requests']
                e=r['evidence']
                assert e['once_before'] and not e['once_after'] and not e['consent_after']
                assert e['consent_current'] and not e['old_grant'] and e['amount']==11
                if 'L' in key:
                    assert e['left']>=2
            output[key]=dict(sha256=a.source_digest,gained=new,requests=sum(r['requests'] for r in rows.values()),
                             rows={k:rows[k] for k in (new if key!='v6' else rows)})
    return output

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
