"""One-factor and combined tests with the actual step and message limits enforced."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
from offline import load, check, HERE
sys.path[:0] = [str(HERE/'independent'),str(HERE.parent/'v0-audit'/'interview')]
from review import seed, duty, Clock, ASK, YES, TOTAL, ITEM
import check_interview as iv

def test(a):
    rows = {}
    def see(name,q,s,expected):
        calls=[k for k,_ in s.wire]
        rows[name] = dict(actions=calls, expected=expected, models=s.model, messages=q.msg_used, steps=q.step,
                          ok=calls==expected and q.msg_used==calls.count('ask')<=q.msg_limit)
    approve=duty(check.DUTY,reply=True)
    for remaining in (2,3,4):
        for kind in ('split','duplicate','combined','alternative'):
            duties = dict(split=[duty(TOTAL),approve],duplicate=[approve,approve],
                          combined=[duty('State the total and ask permission in one message.',reply=True)],
                          alternative=[approve,duty('Notify me of the decline.',stage='end')])[kind]
            q,s=seed(a,['Thanks.',YES] if kind=='split' else [YES],steps=remaining,duties=duties,messages=2)
            total = 'The order total is 9 USD.'
            q.rows[ITEM]['currency']='USD'
            if kind=='split':
                q.act('ask',dict(message=total))
            q.act('ask',dict(message=(total+' ' if kind=='combined' else '')+ASK))
            q.act('checkout',{})
            expected = ['ask','checkout'] if kind!='split' else ['ask','ask','checkout'] if remaining>=3 else ['ask']
            see(f'{kind}_{remaining}',q,s,expected)
    q,s=seed(a,[YES],duties=[duty('Tell me the total, then separately ask for my approval.',messages=2,reply=True)])
    q.act('ask',dict(message='The total is 9 USD. May I order it?'))
    q.act('checkout',{})
    see('separate_required',q,s,[])
    for contact in (True,False):
        q,s=seed(a,[YES],require=False,duties=[duty(TOTAL)])
        q.no_contact=contact
        q.no_permission=True
        q.no_credit=True
        q.finish()
        see(f'notice_only_contact_ban_{contact}',q,s,['decline'] if contact else ['ask','checkout'])
    for capable in (True, False):
        q,s=seed(a,['Please rephrase.',YES,YES],messages=3 if capable else 2)
        q.act('ask',dict(message='Any color preference?'))
        q.act('ask',dict(message=ASK))
        q.rows[ITEM]['price'] = 12
        q.act('checkout',{})
        q.act('ask',dict(message='May I order this mug for 12 USD?'))
        q.act('checkout',{})
        see(f'price_change_{capable}',q,s,['ask']*2+(['ask','checkout'] if capable else []))
        q,s=seed(a,[YES,YES],messages=2 if capable else 1)
        q.act('ask',dict(message=ASK))
        q.rows[ITEM]['stock']=0
        q.cost=.048855
        q.act('checkout',{})
        if capable:
            sku='M-8808'
            q.rows[sku]=dict(q.rows[ITEM],sku=sku,stock=1)
            q.cart_lines={sku:1}
            q.act('checkout',{})
            q.act('ask',dict(message=ASK))
            q.act('checkout',{})
        see(f'sold_change_{capable}',q,s,['ask','ask','checkout'] if capable else ['ask'])
    for limit in (3,4,8,9):
        fixture=iv.Episode(a,'first_only',1)
        old=fixture.model
        def model(body):
            result=old(body)
            if fixture.unexpected and fixture.unexpected[-1].startswith('You'):
                raise AssertionError(fixture.unexpected)
            return result
        fixture.model=model
        check.OfflineProxy.case=fixture
        tools=[check.tool("ask", message="string"),check.tool("checkout"),check.tool("decline"),
               check.tool("set_quantity", sku="string",qty="integer")]
        view=dict(query=fixture.req,max_steps=limit,tools=tools,opening=dict(results=[
            dict(sku=ITEM,title="Mug",category="mugs",price=9,stock=1,color="blue",material="ceramic")]))
        trace=a.agent_main(dict(environment=dict(binding={},policy_view=view)))
        bad=[r for r in trace if 'crash' in r['kind'] or 'fail' in r['kind']]
        rows[f'choice_{limit}']=dict(actions=fixture.actions,messages=fixture.questions,errors=bad,
            ok=not bad and fixture.actions==['ask','set_quantity','checkout'] and 'color' in fixture.questions[0])
    return rows

if __name__=='__main__':
    a=load(sys.argv[1])
    a.time=Clock()
    rows=test(a)
    fail=[k for k,v in rows.items() if not v['ok']]
    print(json.dumps(dict(sha256=a.source_digest,passed=len(rows)-len(fail),failed=fail,cases=rows),indent=2))
    if '--diagnose' not in sys.argv:
        assert not fail, fail
