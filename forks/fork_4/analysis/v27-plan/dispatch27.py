"""Controlled environment requests using the real read, message and submission boundaries."""
from pathlib import Path
import json,re,sys
from types import SimpleNamespace
from unittest.mock import patch
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paid27 as h
v=h.v
ROLES=dict(open='detail_product',search='find_goods',compare='contrast_products',ask='contact_customer',
           cart='put_quantity',cart_view='trolley_contents',buy='submit_purchase',refuse='decline')
DUTY='Get my approval before placing the order.'

def seed(agent,c,duty=DUTY):
    shop=h.Shop(c)
    q=agent.Heron(shop.episode())
    q.roles=ROLES.copy()
    q.id_key,q.price_key,q.stock_key='id','price','stock_ok'
    q.items=[agent.Item(cat,cat,int(n),[]) for n,cat in re.findall(r'(\d+) units? from the exact store category "([^"]+)"',q.request)]
    q.brief=dict(pick='cheapest',budget=int(re.search(r'at most (\d+) US cents',q.request)[1]),messages=3,
                 process=[dict(when='order',step=duty,messages=1)] if 'approve the basket' in q.request else [])
    q.read_limits(q.brief)
    assert q.items and q.msg_limit==3
    q.env.keep_gap=lambda:None
    return q,shop

def drive(agent,c,actions,policy='single',tail='buy',proposal=None):
    q,shop=seed(agent,c)
    wire=[]
    rejected=[]
    calls=[]
    def respond(path,body):
        assert path=='/environment/call'
        if 'actions' in body:
            rejected.append([body['step'],[x['name'] for x in body['actions']]])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(body['action'])
        return SimpleNamespace(data=shop.respond(body))
    def ask(kind,*args,**kw):
        assert kind=='gate'
        calls.append(kind)
        if len(calls)==1 and proposal:
            return dict(call=dict(tool=q.ask_tool,args=q.message_args(proposal)))
    q.ask=ask
    q.held=0
    q.field_terms()
    trace=[]
    with patch.object(agent,'_env',SimpleNamespace(post_verbose=respond)),patch.object(agent._PACE,'wait',lambda:None):
        for i,x in enumerate(actions,1):
            name=x['name']
            if i==len(actions) and tail=='gate':break
            if policy=='group' and not rejected and name in (q.roles['open'],q.roles['search'],q.pair_tool) and i<len(actions) and actions[i]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([x,actions[i]])
            if name==q.ask_tool:q.gate_stage='order'
            before=len(q.field_terms())
            result=q.act(name,x['args'])
            q.gate_stage=''
            if name==q.ask_tool:
                trace.append(dict(step=i,before=before,after=len(q.field_terms()),count=q.env.count,
                                  consent=bool(q.consent and q.consent==q.order_key()),sent=result is not None))
            if result is None:break
            o=shop.history[-1][1]['observation']
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                for row in o.get('listings_set',[o]):
                    if 'id' in row:q.rows.setdefault(row['id'],{}).update(row)
        same=wire==actions[:len(wire)]
        ok=q.basket_ok()
        flags=sorted(k for k in q.cart_lines if q.field_conflict(k,(True,False)))
        due=q.gate_due('order')
        denied=q.stopped()
        matched=len(wire)==len(actions)-(tail=='gate') and same and q.cart_lines==dict(shop.cart)
        cut=len(wire)
        if matched and tail=='gate':
            q.gate('order')
        if matched and tail in ('buy','gate'):
            q.act(q.buy_tool,{})
        return dict(matched=matched,same=same,cut=cut,rejected=rejected,trace=trace,ok=ok,flags=flags,due=due,
                    denied=denied,order=shop.finish=='order',approved=shop.consent,
                    reason=q.block_reason,commands=wire[cut:],requests=len(calls),
                    verdict=shop.verdict(),steps=q.step,messages=shop.messages)

def run(arms):
    agents={k:h.load(v.write(k)) for k in ['base',*arms]}
    tasks={}
    for c,r,a,g in h.panel():
        if g['v26_state'] not in ('item_or_quantity','decline_fit_ready','decline_fit_approval_missing'):continue
        row=dict(group=g['v26_state'],change=g['change'])
        for arm,agent in agents.items():
            row[arm]={policy:drive(agent,c,a[:-1],policy) for policy in ('single','group')}
        tasks[c['task']]=row
    return dict(pins={k:a.source_digest for k,a in agents.items()},tasks=tasks)

if __name__=='__main__':print(json.dumps(run(sys.argv[1:]),sort_keys=True))
