"""Project a complete alternative at the exact time of a surviving defective edit."""
import json,re,sys,runpy
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy26 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v21-plan'))
from paid21 import panel,replay,s

def inspect(agent,c,r,actions,old):
    assert actions[-1]['name'] in ('submit_purchase','decline') and len(actions)>1
    q=object.__new__(agent.Heron)
    q.request=c['query']
    q.rows={}
    q.id_key='id'
    q.field_terms()
    categories=[(k.casefold(),int(n)) for n,k in re.findall(r'(\d+) units? from the exact store category "([^"]+)"',q.request)]
    assert len(categories)==len(c['lines'])
    limit=int(re.search(r'at most (\d+) US cents',q.request)[1])
    bad={old['edits'][k]['at'] for k in old['final'] if old['edits'][k]['evidence'] in ('omitted','conflict')}
    public={}
    rows=[]
    def snapshot(at,anchor):
        basket={}
        for cat,n in categories:
            term=q.named_terms.get(cat)
            pool=[k for k,p in public.items() if p.get('aisle_name','').casefold()==cat and p.get('stock_ok') is True
                  and (not term or term[1] and q.named_rows.get(k)==(cat,term[1]))]
            if pool:basket[min(pool,key=lambda k:public[k]['price'])]=n
        amount=sum(public[k]['price']*n for k,n in basket.items())
        edits=sum(basket.get(k,0)!=shop.cart[k] for k in set(basket)|set(shop.cart))
        ask=bool(c['approval'] and (edits or not shop.consent))
        slots=3-shop.messages
        remaining=55-at
        grade=s.evaluate(c,'order',basket,shop.asked,True,False)
        exact=grade=='correct_order'
        room=remaining>=edits+int(ask)+1 and slots>=int(ask)
        return dict(at=at,anchor=anchor,complete=len(basket)==len(categories),cost=amount,limit=limit,
                    edits=edits,renew=ask,slots=slots,remaining=remaining,grade=grade,exact=exact,room=room,
                    feasible=exact and room,over=amount>limit,held=shop.consent,lines=len(categories))
    for i,act,o,shop in replay(c,actions):
        name=act['name']
        if name=='contact_customer':q.field_answer(o)
        if name in ('find_goods','detail_product','contrast_products'):
            if name!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' in x:public.setdefault(x['id'],{}).update(x)
        if i in bad:
            assert name=='put_quantity'
            rows.append(snapshot(i,'surviving'))
        if i+1==len(actions):terminal=snapshot(i,'last')
    assert shop.verdict()==r['verdict'] and r['cart']==dict(shop.cart)
    assert len(rows)==len(bad)
    return dict(group=old['group'],bad=rows,terminal=terminal if len(actions)>1 else None)

def run():
    old=v.c.read(v.HERE.parent/'v24-plan/out/edit24.json')['tasks']
    load=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))['load']
    agents=[load(v.write(k)) for k in ('base',ARM)]
    tasks={}
    groups={}
    for c,r,a,_ in panel():
        key=c['task']
        first,last=[inspect(agent,c,r,a,old[key]) for agent in agents]
        assert first==last
        tasks[key]=first
        totals=groups.setdefault(first['group'],Counter())
        totals['n']+=1
        for anchor,row in (('first',first['bad'][0] if first['bad'] else None),('terminal',first['terminal'])):
            if row is None:continue
            for name in ('complete','over','exact','feasible','held','renew','room'):
                totals[anchor+'/'+name]+=row[name]
            totals[anchor+'/grade/'+row['grade']]+=1
            totals[anchor+'/needs_slot']+=row['renew'] and not row['slots']
            totals[anchor+'/too_late']+=row['edits']+row['renew']+1>row['remaining']
            totals[anchor+'/needs_two_or_more_edits']+=row['edits']>=2
    assert len(tasks)==540
    return dict(base=agents[0].source_digest,trial=agents[1].source_digest,tasks=tasks,groups=groups)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
