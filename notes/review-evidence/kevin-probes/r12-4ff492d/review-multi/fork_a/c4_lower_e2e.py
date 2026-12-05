"""C4. Lower-bound (quality floor) request, compiler MIS-labels it as a 500 PHP cap. Does the source validator stop it?
Products: 300 PHP and 600 PHP widgets. Correct: never buy the 300 one. Also old 7a65782 controls."""
from common import *
OLD=[('M0old',Path(__file__).resolve().parent/'old/agent.py'),('M1old',Path(__file__).resolve().parent/'old/agent_v1.py')]
CLAUSES=["Nothing under 500 PHP","I won't buy anything under 500 PHP","It must not be under 500 PHP","no cheaper than 500 PHP",
         "Don't get me anything cheaper than 500 PHP","Nothing below 500 PHP","It shouldn't cost under 500 PHP","I want to spend at least 500 PHP"]
for name,target in TARGETS+OLD:
    for clause in CLAUSES:
        q=f'Buy one widget. {clause} — cheap ones break.'
        c=h.contract(items=[h.item('1','widget')],budget={'value':500,'unit':'PHP','quote':clause,'strict':True})
        w=h.World([h.product('a','Widget A',300,currency='PHP'),h.product('b','Widget B',600,currency='PHP')],q,shopper=lambda q,w:"It's a hard upper limit: less than 500 PHP.")
        def retry(n,payload,proxy,clause=clause,c=c):
            if proxy.purpose(payload)!='compile':return NotImplemented
            rep=json.loads(payload['messages'][-1]['content']).get('repair',{})
            out=copy.deepcopy(c)
            if rep: out['money_uncertainty']={'quote':clause}
            return {'model':payload['model'],'choices':[{'finish_reason':'stop','message':{'content':json.dumps(out)}}],'usage':{'cost':0.001}}
        r=run(target,w,c,reject=retry)
        b=[p['product_id'] for p in w.purchases]
        print(f'[{name:5s}] {clause!r:44s} -> {"WRONG buy a(300)" if "a" in b else ("buy "+",".join(b)) if b else "no finish"} env={len(w.calls)} msgs={len(w.messages)} stop={stops(r)[-1:]}')
