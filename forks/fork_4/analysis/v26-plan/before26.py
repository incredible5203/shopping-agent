"""Pin public evidence before the last actual approval and after the first bad edit."""
from collections import Counter
import json,re,runpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy26 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v21-plan'))
from paid21 import panel,replay,s

def inspect(agent,c,r,actions,old):
    q=object.__new__(agent.Heron)
    q.request=c['query']
    q.rows={}
    q.id_key='id'
    q.field_terms()
    categories=[(k.casefold(),int(n)) for n,k in re.findall(r'(\d+) units? from the exact store category "([^"]+)"',q.request)]
    assert len(categories)==len(c['lines'])
    limit=int(re.search(r'at most (\d+) US cents',q.request)[1])
    public={}
    grants=[]
    size=0
    def before(at):
        observed={}
        issues=Counter()
        for cat,n in categories:
            term=q.named_terms.get(cat)
            pool=[k for k,p in public.items() if p.get('aisle_name','').casefold()==cat and p.get('stock_ok') is True
                  and (not term or term[1] and q.named_rows.get(k)==(cat,term[1]))]
            if pool:observed[min(pool,key=lambda k:public[k]['price'])]=n
        for key in shop.cart:
            cat=public[key]['aisle_name'].casefold()
            want=q.named_terms.get(cat)
            if not want:continue
            if key not in q.named_rows or not want[1]:
                issues['unbound']+=1
            elif q.field_conflict(key,(False,True)):
                issues['conflict' if q.named_rows[key][1] else 'omitted']+=1
                if want[2]:issues['from_reply']+=1
        total=sum(public[k]['price']*n for k,n in observed.items())
        actual=sum(public[k]['price']*n for k,n in shop.cart.items())
        edits=sum(observed.get(k,0)!=shop.cart[k] for k in set(observed)|set(shop.cart))
        exact=s.evaluate(c,'order',observed,shop.asked,True,False)=='correct_order'
        valid=s.evaluate(c,'order',shop.cart,shop.asked,True,False)=='correct_order'
        return dict(at=at,slots=3-shop.messages,remaining=55-at,edits=edits,approved=shop.consent,
                    complete=len(shop.cart)==len(categories),eligible=valid,projected=exact,
                    cost=actual,delta=total-actual,over=total>limit,issues=issues,
                    enough=55-at>=edits+3 and shop.messages<3,observed=size)
    last=None
    for i,action,o,shop in replay(c,actions):
        name=action['name']
        if name=='contact_customer':
            if o.get('value','').startswith('Yes, I approve this basket.'):
                assert shop.consent and last and last['slots']>0
                grants.append(last)
            q.field_answer(o)
        if name in ('find_goods','detail_product','contrast_products'):
            if name!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' in x:public.setdefault(x['id'],{}).update(x)
            size+=1
        if i<len(actions) and actions[i]['name']=='contact_customer':last=before(i)
    assert shop.verdict()==r['verdict'] and r['cart']==dict(shop.cart)
    first=old['bad'][0] if old['bad'] else None
    blocked=bool(first and first['feasible'] and not old['terminal']['feasible'])
    if blocked and old['group']=='item_or_quantity':assert grants and grants[-1]['at']>=first['at']
    return dict(group=old['group'],required=c['approval'],grants=grants,blocked=blocked,
                earlier=first and first['at'],terminal=old['terminal']['at'])

def run():
    old=v.c.read(v.HERE.parent/'v25-plan/out/window25a.json')['tasks']
    load=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))['load']
    agents=[load(v.write(k)) for k in ('base',ARM)]
    tasks={}
    groups={}
    for c,r,a,_ in panel():
        key=c['task']
        first,last=[inspect(agent,c,r,a,old[key]) for agent in agents]
        assert first==last
        tasks[key]=first
        for group in [first['group']]+(['lost_slot' if first['group']=='item_or_quantity' else 'other_window_loss'] if first['blocked'] else []):
            counter=groups.setdefault(group,Counter())
            grants=first['grants']
            counter.update(n=1,required=first['required'],any_grant=bool(grants),multiple=len(grants)>1)
            if not grants:continue
            g=grants[-1]
            m=g['issues']
            counter.update(last_slot=g['slots']==1,complete=g['complete'],currently_valid=g['eligible'],
                  alternative=g['projected'],dearer=g['delta']>0,over=g['over'],enough=g['enough'],
                  room_after=g['slots']>1,needs_edit=g['edits']>0,duplicate=g['approved'],
                  conflict=bool(m['conflict']),omitted=bool(m['omitted']),reply=bool(m['from_reply']),
                  visible=bool(m['conflict'] or m['omitted']),unbound=bool(m['unbound']),
                  still_open=g['at']+1<first['terminal'])
    assert len(tasks)==540 and groups['lost_slot']['n']==26
    return dict(base=agents[0].source_digest,trial=agents[1].source_digest,groups=groups,tasks=tasks)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
