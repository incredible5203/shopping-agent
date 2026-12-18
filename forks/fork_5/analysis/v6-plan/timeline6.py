"""Audit the earliest feasible visible combination. Separate counterfactual contact capacity."""
from pathlib import Path
import sys, re, csv
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import paid6 as p
from paid6 import h,o

def history(c,t):
    lines=c['lines']
    best=[min(v['price'] for v in c['products'] if h.matches(v,l)) for l in lines]
    cost=sum(v*l['qty'] for v,l in zip(best,lines))
    first_full=first_offer=first_cart=first_write=last_write=disclosed=0
    opened={}
    problems=[]
    contacts=[]
    shop=h.Shop(c)
    for shop,i,act,obs in p.replay(c,t):
        if 'error' in obs or 'issue' in obs:problems.append(str(i)+' '+str(obs.get('error') or obs.get('issue')))
        for x in p.details(act,obs):opened[x['id']]=x
        if shop.asked and not disclosed:disclosed=i
        if act['name']=='contact_customer':contacts.append(i)
        if act['name']=='put_quantity' and 'qty' in obs:
            first_write=first_write or i
            last_write=i
            if h.evaluate(c,'order',shop.cart,True,True,False)=='correct_order':
                first_cart=first_cart or i
        if not first_offer and all(any(h.matches(v,l) and v['price']==b for v in opened.values()) for b,l in zip(best,lines)):
            first_offer=i
        if first_offer and (c['hidden'] is None or shop.asked):first_full=first_full or i
    last=h.evaluate(c,'order',shop.cart,True,True,False)
    summary=dict(task=c['task'],mode=c['mode'],verdict=shop.verdict(),optimum=cost,budget=c['budget'],
                 earliest_read=first_offer,disclosed=disclosed,evidence=first_full,first_write=first_write,last_write=last_write,
                 first_correct_cart=first_cart,lost=int(bool(first_cart) and last!='correct_order'),
                 before=int(0<first_full<first_write),steps_left=55-len(shop.history),
                 after_write=sum(i>last_write>0 for i in contacts),issues=' | '.join(problems))
    return summary

def capacity(c):
    # The fictional sequence is generated independently, with a preselected basket.
    # This measures the shop's slot requirements, not the agent's scheduling decisions.
    field=re.search(r'Ask me which "([^"]+)"',c['query'])[1]
    result={}
    for count in (1,2,3):
        for optional in (0,1,2):
            shop=h.Shop(c)
            for l in c['lines']:
                item=min((v for v in c['products'] if h.matches(v,l)),key=lambda x:x['price'])
                shop.cart[item['id']]=l['qty']
            queue=['Is anything else important?']*optional+['Which '+field+' do you require?']
            if c['approval']:queue.append('Do you approve this cart?')
            for text in queue[:count]:shop.message(text)
            result[f'limit{count}_optional{optional}']=h.evaluate(c,'order',shop.cart,shop.asked,shop.consent,False)
    return dict(task=c['task'],mode=c['mode'],**result)

def run():
    data=list(p.trials())
    rows=[history(c,t) for _,c,t in data]
    sizes=[capacity(c) for _,c,_ in data if c['hidden'] is not None]
    counts={}
    for label in ('correct_order','correct_decline','false_decline','item_or_quantity','unfinished','required','other'):
        selected=[r for r in rows if r['verdict']==label or
                  (r['verdict']=='false_decline' and label==('required' if r['mode'] in ('approve','basket_ask') else 'other'))]
        counts[label]=dict(n=len(selected),**{key:sum(bool(r[key]) for r in selected)
                         for key in ('earliest_read','evidence','first_correct_cart','lost','before','after_write','issues')},
                         at_most_two_left=sum(r['steps_left']<=2 for r in selected))
    for mode in ('ask','basket_ask'):
        counts[mode]={k:dict(Counter(r[k] for r in sizes if r['mode']==mode)) for k in sizes[0] if k.startswith('limit')}
    return {'timeline.csv':p.csv_text(rows),'contacts.csv':p.csv_text(sizes),'timing.json':o.encode(counts)}

if __name__=='__main__':
    assert __debug__
    for key,text in run().items():(o.HERE/key).write_text(text)
