"""Independent store, price, contact and policy probes on real agent_main calls."""
from collections import Counter
from copy import deepcopy
import sys
import build11 as build
from base11 import SOURCE,ex,w,d
from stores11 import Store,RAW,TEXT,SIMPLE,FINAL
from trial11 import trial

DUTY = 'Once the full cart is ready, please ask me to approve this cart and wait for my consent before buying.'
EXTRA = {
    'no-order':'No order.',
    'no-purchase':'No purchase.',
    'orphan':'Ask me which "paper" I require before ordering.',
    'unbound':'Get two items from category "notebooks". Ask me which "paper" I require before ordering.',
    'free-quote':'Buy with "your fee".',
    'extra-goods':'Use my budget for extra items.',
    'seller':'Buy from my store.',
    'condition':'If available, buy.',
    'cost-split':'Break down shipping before checkout.',
    'unknown':'A gift note is essential.',
    'withdraw':'I withdraw my approval.',
    'another-duty':'Send my invoice first.',
    'duplicate':DUTY,
    'ban':'Do not contact me.',
}
PROPOSALS = {
    'eu':'Would you approve buying the cart for a total of 16.00 EUR? Reply yes to proceed.',
    'uk':'Please authorize your purchase at 16 GBP? Reply yes to buy.',
    'currency':'Please approve this order for a total of 16 SEK?',
    'amount':'Would you approve buying the cart for a total of 15.99 EUR?',
    'stop':'Can you approve this cart at 16 EUR? Reply yes to buy.',
    'compound':'Shall I buy the cart at 16 GBP? May I add a second product?',
    'conditional':'Please approve this cart for 16 GBP if you like the binding?',
    'subscribe':'Do you approve this purchase for 16 GBP plus a renewal?',
    'part':'Approve this basket for a total of 16 GBP: 2 notebooks?',
    'credit':'Can you approve this cart at 16 EUR? Reply yes to buy.',
    'fresh':'Will you approve this order with a total of 16 GBP? Reply yes to place the order.',
}
CHANGED = {'CartGate.approval_context','CartGate.gate_prompt','CartGate.simple_permission'}

def entry(a,k):
    obj = Store(a,'literal')
    currency = 'EUR' if k in ('eu','currency','amount','stop','credit') else 'GBP'
    obj.view['query'] = obj.view['query'].replace(RAW,DUTY).replace('GBP',currency)
    if k in EXTRA:
        obj.view['query'] += ' '+EXTRA[k]
    obj.view['opening']['results'][0]['currency'] = currency
    obj.brief.update(budget_unit=currency,process=[dict(when='order',step=DUTY,messages=1)])
    obj.message11 = PROPOSALS.get(k,TEXT)
    original = obj.env
    def env(body):
        reply = original(body)
        name = body['action']['name']
        obs = reply.data['observation']
        if name in ('insert','current'):
            obs['currency'] = currency
        if name == 'consult' and k in ('stop','credit'):
            obs['reply'] = 'No, cancel the order.' if k=='stop' else 'My total budget is now 8 EUR.'
        obj.received[-1] = deepcopy(obs)
        return reply
    obj.env = env
    visits = Counter()
    trace = []
    def profile(frame,event,result):
        fn = frame.f_code
        if fn.co_filename!='<plan>' or fn.co_qualname not in CHANGED:
            return
        if event == 'call':
            visits[fn.co_qualname]+=1
        if event == 'return':
            q=frame.f_locals['self']
            if fn.co_name=='gate_prompt':
                result = 'Only if ready to request this approval' in result
            trace.append([fn.co_name,q.step,q.msg_used,q.billed,result])
    old = sys.getprofile()
    try:
        sys.setprofile(profile)
        row=w.run(a,k,factory=lambda *_:obj)
    finally:
        sys.setprofile(old)
    assert row['end'] and row['terminal']==[row['outcome']] and row['steps']<=8
    assert row['paid']+row['unknown']<=48855 and len(row['contacts'])<=1
    return dict(visits=dict(visits),trace=trace,record=row,request=obj.view['query'],proposal=obj.message11)

def run(a):
    old=ex.load(SOURCE.decode())
    prototype=ex.load(trial(FINAL))
    cases={}
    for k in (*PROPOSALS,*EXTRA):
        before=entry(old,k)
        tested=entry(prototype,k)
        after=entry(a,k)
        r=after['record']
        assert r['input']==before['record']['input']==tested['record']['input']
        assert r['outcome']==('pay' if k in ('eu','uk','fresh') else 'leave'),(k,r)
        assert before['record']['outcome']=='leave',k
        assert r['requests']<=before['record']['requests'] and r['paid']<=before['record']['paid']
        if k in EXTRA:
            assert r['contacts']==before['record']['contacts']
            assert not any(v[-1] for v in after['trace']),k
        if k in ('no-order','no-purchase','orphan','free-quote','extra-goods','seller','condition'):
            assert tested['record']['outcome']=='pay',k
        if k in ('eu','uk','fresh','stop','credit'):
            assert r['contacts']==[SIMPLE] and after['visits'].keys()==CHANGED
            assert any(row[0]=='gate_prompt' and row[-1] for row in after['trace'])
        if k=='ban':
            assert not r['contacts']
        if k in ('currency','amount','compound','conditional','subscribe','part'):
            assert r['contacts']==[PROPOSALS[k]]
        cases[k]=dict(v10=before,trial=tested,v11=after)
    return dict(sha256=build.SHA,reference=build.PREVIOUS,cases=cases)
