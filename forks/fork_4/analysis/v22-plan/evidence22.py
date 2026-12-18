"""Instrument the frozen reader against existing observations. No new model requests or extrapolated grades."""
from collections import Counter
import json,re,sys,runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy22 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v21-plan'))
from paid21 import panel,replay,s

def record(a,c,r,actions,group):
    q=object.__new__(a.Heron)
    q.request=c['query']
    q.rows={}
    q.id_key='id'
    categories=[(k.casefold(),int(n)) for n,k in re.findall(r'(\d+) units? from the exact store category "([^"]+)"',q.request)]
    assert len(categories)==len(c['lines'])
    required={line["category"].casefold() for line in c["lines"] if line["criterion"]}
    limit=int(re.search(r'at most (\d+) US cents',q.request)[1])
    public={}
    q.field_terms()
    def state():
        candidates={}
        covered=[]
        for cat,n in categories:
            ids=[k for k,p in public.items() if p.get('aisle_name','').casefold()==cat and p.get('stock_ok') is True]
            named=q.named_terms.get(cat)
            positive=[k for k in ids if named and named[1] and q.named_rows.get(k)==(cat,named[1])]
            # The authority on required fields is the independent fixture. An
            # unrestricted category still needs a stocked listing, not a named value.
            covered.append(len(positive) if cat in required else len(ids))
            candidates[cat]=(ids,positive)
        def select(policy):
            cart={}
            for cat,n in categories:
                ids,verified=candidates[cat]
                checked=[k for k in ids if not q.field_conflict(k,(True,False))]
                pool={'negative':checked,'prefer':verified or checked,'require':verified if cat in q.named_terms else checked}[policy]
                if not pool:return 'empty'
                cart[min(pool,key=lambda k:public[k]['price'])]=n
            if sum(public[k]['price']*n for k,n in cart.items())>limit:return 'cap'
            return s.evaluate(c,'order',cart,True,True,False)
        result={policy:select(policy) for policy in ('negative','prefer','require')}
        if all(covered) and set(q.named_terms)==required:assert result['prefer']==result['require']
        return dict(known=sum(bool(x[1]) for x in q.named_terms.values()),coverage=covered,**result)
    first=None
    path=[]
    for i,act,o,shop in replay(c,actions):
        name=act['name']
        if name=='put_quantity' and first is None:first=state()
        if name=='contact_customer':
            before=dict(q.named_terms)
            q.field_answer(o)
            text=act['args']['note_text']
            path.append(dict(step=i,before=len(before),after=len(q.named_terms),changed=before!=q.named_terms,
                acknowledged=o.get('value','').startswith('Yes, I approve'),order_intent=q.order_question(text),
                rewrite_shape=bool(re.fullmatch(r'(?:do you approve purchasing (?:this|the) (?:basket|cart)|shall i place the (?:full )?basket(?: as it stands(?: now)?)?)\?(?: reply yes to approve\.)?',text.strip(),re.I))))
        if name in ('find_goods','detail_product','contrast_products'):
            if name!='find_goods':q.field_details(o)
            for row in o.get('listings_set',[o]):
                if 'id' in row:public.setdefault(row['id'],{}).update(row)
    last=state()
    assert {cat for cat,t in q.named_terms.items() if t[1]}==required
    return dict(group=group,required=len(required),lines=len(categories),approval=c['approval'],consent=shop.consent,first=first or last,
                last=last,contacts=path,remaining=3-shop.messages,steps=56-len(actions),edited=bool(first),
                blocked=any(q.field_conflict(k,(True,False)) for k in shop.cart))

def run():
    old=v.c.read(v.HERE.parent/'v21-plan/out/duty21.json')['recorded']['tasks']
    load=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))['load']
    agents={k:load(v.write(k)) for k in ('base',ARM)}
    rows={}
    summary={}
    for c,r,a,peers in panel():
        task=c['task']
        group=old[task][-1]
        b,t=[record(agent,c,r,a,group) for agent in agents.values()]
        assert b==t
        rows[task]=t
        g=summary.setdefault(group,Counter())
        g.update(n=1,approved=t['consent'] and t['approval'],empty=not t['edited'],blocked=t['blocked'],
                 short=not t['remaining'] and t['approval'] and not t['consent'],
                 unrestricted=t['required']<t['lines'],unbound=t['last']['known']<t['required'],no_proof=not all(t['last']['coverage']),
                 cleared=any(k['before'] and not k['after'] for k in t['contacts']),
                 mismatch=t['approval'] and t['consent'] and any(k['acknowledged'] and not k['order_intent'] for k in t['contacts']),
                 shape=any(k['rewrite_shape'] for k in t['contacts']))
        for point in ['first','last']:
            for policy in ['negative','prefer','require']:
                g[point+'/'+policy+'/'+t[point][policy]]+=1
    assert len(rows)==540
    return dict(arms={k:x.source_digest for k,x in agents.items()},summary=summary,tasks=rows)

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
