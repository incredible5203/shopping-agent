"""Fork a recorded simulation at a public decision. Never consume a recorded suffix on the new branch."""
from collections import Counter
import copy,json,re,runpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy27 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v21-plan'))
from paid27 import panel
import shop as s

def observed(agent,c,actions,r):
    shop=s.Shop(c)
    q=object.__new__(agent.Heron)
    q.request=c['query']
    q.rows={}
    q.id_key='id'
    q.field_terms()
    categories={k.casefold():int(n) for n,k in re.findall(r'(\d+) units? from the exact store category "([^"]+)"',q.request)}
    limit=int(re.search(r'at most (\d+) US cents',q.request)[1])
    ask=bool(re.search(r'\bapprove the basket\b',q.request,re.I))
    assert len(categories)==len(c['lines']) and ask==c['approval']
    public={}
    evidence={}
    touched={}
    branches={}
    def try_change(at,mode):
        if mode=='empty':
            if shop.cart:return
        elif len(shop.cart)!=len(categories) or not shop.cart:return
        bad=[sku for sku in shop.cart if q.field_conflict(sku,(True,False))]
        if not bad and mode!='empty':return
        if mode in ('explicit','checked') and any(not q.named_rows[k][1] for k in bad):return
        if mode=='refreshed' and any(evidence.get(k,0)<=touched[k] for k in bad):return
        proposed={}
        for cat,n in categories.items():
            term=q.named_terms.get(cat)
            pool=[k for k,p in public.items() if p.get('aisle_name','').casefold()==cat and p.get('stock_ok') is True
                  and (not term or term[1] and q.named_rows.get(k)==(cat,term[1]))]
            if not pool:return
            proposed[min(pool,key=lambda k:public[k]['price'])]=n
        amount=sum(public[k]['price']*n for k,n in proposed.items())
        if amount>limit or proposed==shop.cart or not all(term[1] for term in q.named_terms.values()):return
        edits=[(k,proposed.get(k,0)-shop.cart[k]) for k in sorted(set(shop.cart)|set(proposed)) if proposed.get(k,0)!=shop.cart[k]]
        inspect=sorted(set(bad)|set(proposed)) if mode=='checked' else []
        if ask and shop.messages>=3 or at+len(edits)+int(ask)+2+len(inspect)+(len(proposed) if inspect else 0)>55:return
        if mode=='same_cost' and amount>sum(public[k]['price']*n for k,n in shop.cart.items()):return
        other=copy.copy(shop)
        other.cart=shop.cart.copy()
        other.history=shop.history.copy()
        wire=[]
        def send(name,**args):
            action=dict(name=name,args=args)
            reply=other.respond(dict(step=len(other.history)+1,action=action))
            wire.append([action,reply['observation']])
            return reply['observation']
        view=copy.copy(q)
        view.named_terms=q.named_terms.copy()
        view.named_rows=q.named_rows.copy()
        def verify(keys):
            for k in keys:
                now=send('detail_product',chosen_item_id=k)
                assert now['id']==k and now['price']==public[k]['price'] and now['stock_ok'] is True
                view.field_details(now)
                assert view.named_rows.get(k)==q.named_rows.get(k)
                assert view.field_conflict(k,(True,False))==(k in bad)
        verify(inspect)
        for k,d in sorted(edits,key=lambda x:x[1]):
            reply=send('put_quantity',article=k,verb_type='plus' if d>0 else 'discard',count_needed=abs(d))
            assert reply==dict(id=k,qty=proposed.get(k,0))
        assert not other.consent
        if inspect:verify(sorted(proposed))
        basket=send('trolley_contents')
        assert {k['id']:k['qty'] for k in basket['lines_lines']}==proposed and basket['grand_total_cost']==amount
        if ask:
            reply=send('contact_customer',note_text=f'Do you approve this complete basket at {amount} US cents for purchase?')
            if not reply.get('value','').startswith('Yes, I approve this basket.'):
                return dict(at=at,wire=wire,grade='no_grant')
        send('submit_purchase')
        assert other.messages<=3 and len(other.history)<=55
        return dict(at=at,wire=wire,grade=other.verdict(),edits=len(edits),steps=len(wire),
                    messages=other.messages-shop.messages,alternative=amount,original=sum(public[k]['price']*n for k,n in shop.cart.items()))
    for i,action in enumerate(actions):
        name=action['name']
        if 'first' not in branches and shop.cart:
            candidate=try_change(i,'first')
            if candidate:branches['first']=candidate
        if name in ('submit_purchase','decline') or name=='contact_customer' and ask and re.search(r'\b(?:approve|approval|confirm|permission|consent|place the order)\b',action['args']['note_text'],re.I):
            for mode in ('early','late','explicit','same_cost','refreshed','checked','empty'):
                if mode in branches or mode in ('late','empty') and name not in ('submit_purchase','decline'):continue
                candidate=try_change(i,mode)
                if candidate:branches[mode]=candidate
        # The original control remains unmodified for all other comparisons.
        o=shop.respond(dict(step=i+1,action=action))['observation']
        if name=='contact_customer':q.field_answer(o)
        if name=='put_quantity' and 'qty' in o:touched[o['id']]=i+1
        if name in ('find_goods','detail_product','contrast_products'):
            if name!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' in x:
                    public.setdefault(x['id'],{}).update(x)
                    if 'facts' in x:evidence[x['id']]=i+1
    assert shop.verdict()==r['verdict'] and r['cart']==dict(shop.cart)
    return dict(control=r['verdict'],branches=branches)

def run():
    load=runpy.run_path(str(v.HERE.parent/'v3-plan/choice/probe.py'))['load']
    agents=[load(v.write(k)) for k in ('base',ARM)]
    records={}
    totals={k:Counter() for k in ('first','early','late','explicit','same_cost','refreshed','checked','empty')}
    for c,r,a,_ in panel():
        first,last=[observed(agent,c,a,r) for agent in agents]
        assert first==last
        records[c['task']]=first
        for mode,counts in totals.items():
            b=first['branches'].get(mode)
            if b:
                counts.update(changed=1,success=b['grade']=='correct_order',wrong=b['grade']!='correct_order',
                              prior_success=r['verdict'] in ('correct_order','correct_decline'),steps=len(b['wire']),
                              messages=b.get('messages',0),dearer=b.get('alternative',0)>b.get('original',0),
                              delta=len(b['wire'])+b['at']-len(a))
    return dict(base=agents[0].source_digest,trial=agents[1].source_digest,tasks=records,totals=totals)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
