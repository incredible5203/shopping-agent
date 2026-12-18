"""Classify edits using only information available before each recorded request."""
from collections import Counter
import json,re,runpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy24 import v,ARM
sys.path.insert(0,str(v.HERE.parent/'v21-plan'))
from paid21 import panel,replay

def inspect(a,c,r,actions):
    q=object.__new__(a.Heron)
    q.request=c['query']
    q.rows={}
    q.id_key='id'
    q.field_terms()
    listings={}
    edits=[]
    last={}
    for i,act,o,shop in replay(c,actions):
        name=act['name']
        if name=='contact_customer':q.field_answer(o)
        if name in ('find_goods','detail_product','contrast_products'):
            if name!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' in x:listings.setdefault(x['id'],{}).update(x)
        if name!='put_quantity' or 'qty' not in o:continue
        sku=o['id']
        if o['qty']<=0:
            last.pop(sku,None)
            continue
        row=listings.get(sku,{})
        cat=row.get('aisle_name','').casefold()
        term=q.named_terms.get(cat)
        reason=('unknown_row' if not row else 'unrestricted' if not term else 'unbound' if not term[1] else
                'unread' if sku not in q.named_rows else 'match' if not q.field_conflict(sku,(True,False)) else
                'conflict' if q.named_rows[sku][1] else 'omitted')
        choices=[v for k,v in listings.items() if term and term[1] and q.named_rows.get(k)==(cat,term[1]) and v.get('stock_ok') is True]
        price=row.get('price')
        cost=min((x['price'] for x in choices),default=None)
        change='none' if price is None or cost is None else 'more' if cost>price else 'less' if cost<price else 'same'
        edits.append(dict(at=i,evidence=reason,alternative=change,origin='reply' if term and term[2] else 'other',
                          remaining=55-i,slots=3-shop.messages))
        last[sku]=len(edits)-1
    assert shop.verdict()==r['verdict'] and r['cart']==dict(shop.cart)
    assert set(last)==set(shop.cart)
    return dict(edits=edits,final=sorted(last.values()))

def run():
    old=v.c.read(v.HERE.parent/'v23-plan/out/window23.json')['tasks']
    load=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))['load']
    agents=[load(v.write(k)) for k in ('base',ARM)]
    data={}
    totals={}
    for c,r,actions,_ in panel():
        key=c['task']
        control,trial=[inspect(a,c,r,actions) for a in agents]
        assert control==trial
        group=old[key]['group']
        data[key]=dict(group=group,**trial)
        edits=trial['edits']
        bad=[j for j in trial['final'] if edits[j]['evidence'] in ('conflict','omitted')]
        anybad=[e for e in edits if e['evidence'] in ('conflict','omitted')]
        known=[edits[j] for j in bad if edits[j]['alternative']!='none']
        t=totals.setdefault(group,Counter())
        t.update(n=1,edits=len(edits),first_wrong=bool(bad and min(bad)==0),detected=bool(bad),
                 any_veto=bool(anybad),has_alternative=bool(known),higher=any(e['alternative']=='more' for e in known),
                 nonincreasing=any(e['alternative'] in ('less','same') for e in known),
                 omitted=any(edits[j]['evidence']=='omitted' for j in bad),conflict=any(edits[j]['evidence']=='conflict' for j in bad),
                 reply=any(edits[j]['origin']=='reply' for j in bad),no_contact=any(not edits[j]['slots'] for j in bad))
        for j in trial['final']:t['final/'+edits[j]['evidence']]+=1
    assert len(data)==540
    return dict(base=agents[0].source_digest,trial=agents[1].source_digest,groups=totals,tasks=data)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
