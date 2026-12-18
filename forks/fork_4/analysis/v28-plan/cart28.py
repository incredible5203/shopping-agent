"""Read-only basket proposals on recorded visible evidence. Grade after selection only."""
from pathlib import Path
import json,re,sys
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy28 import v,ARM,PIN
sys.path.insert(0,str(v.HERE.parent/'v27-plan'))
import dispatch27 as d
def inspect(a,c,r,actions):
    q,_=d.seed(a,c)
    original=q.field_terms().copy()
    snapshots={}
    touched={}
    first=None
    for i,act,o,shop in d.h.old.replay(c,actions):
        name=act['name']
        if name=='contact_customer':q.field_answer(o)
        if name=='put_quantity' and 'qty' in o:touched[o['id']]=i
        if name in ('detail_product','find_goods','contrast_products'):
            if name!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' not in x:continue
                q.rows.setdefault(x['id'],{}).update(x)
                if 'facts' in x:snapshots[x['id']]=i
        if first is None and any(q.field_conflict(k,(True,False)) for k in shop.cart):first=i
    assert shop.verdict()==r['verdict'] and r['cart']==dict(shop.cart)
    q.rows_rev+=1
    bad=[k for k in shop.cart if q.field_conflict(k,(True,False))]
    category=q.category_key()
    owners={k:q.hr_owner(k) for k in q.rows}
    counts={n:int(item.qty) for n,item in q.numbered}
    def recommend(kind):
        if not original.keys()<=q.named_terms.keys() or any(not v[1] for v in q.named_terms.values()):return dict(stop='reply')
        proposal={}
        unresolved=0
        for n,item in q.numbered:
            cat=item.shelf.casefold()
            term=q.named_terms.get(cat)
            options=[]
            cheaper=[]
            for key,x in q.rows.items():
                if kind!='fixture' and owners[key]!=n:continue
                if x.get('aisle_name','').casefold()!=cat or x.get('stock_ok') is not True:continue
                if type(x.get('price')) is not int or x['price']<=0:continue
                if term and q.named_rows.get(key)!=(cat,term[1]):
                    if not q.named_rows.get(key,(None,None))[1]:cheaper.append(x['price'])
                    continue
                if key in snapshots:options.append((x['price'],key))
            if not options:return dict(stop='pool')
            price,key=min(options)
            unresolved+=sum(p<price for p in cheaper)
            if key in proposal:return dict(stop='joint')
            proposal[key]=counts[n]
        if proposal==shop.cart:return dict(stop='same')
        if kind=='strict' and unresolved:return dict(stop='cheaper_unknown')
        total=sum(q.rows[k]['price']*qty for k,qty in proposal.items())
        if total>q.budget:return dict(stop='budget')
        change=sum(proposal.get(k)!=shop.cart.get(k) for k in set(proposal)|set(shop.cart))
        ask=bool(q.process)
        if ask and shop.messages>=q.msg_limit:return dict(stop='no_contact')
        # One read per selected and conflicting line, all edits, cart read, approval and exit.
        need=len(set(proposal)|set(bad))+change+int(ask)+2
        if len(actions)-1+need>q.max_steps:return dict(stop='steps')
        grade=d.h.evaluate(c,'order',proposal,shop.asked,True,False)
        return dict(stop='proposal',grade=grade,unknown=unresolved,edits=change,need=need,ask=ask,
                    dearer=total>sum(q.rows[k]['price']*qty for k,qty in shop.cart.items()))
    return dict(column=category,first=first,conflicts=len(bad),unowned=sum(not owners.get(k) for k in shop.cart),
                explicit=sum(bool(q.named_rows[k][1]) for k in bad),
                after_edit=sum(snapshots.get(k,0)>touched[k] for k in bad),
                outcomes={mode:recommend(mode) for mode in ('strict','permissive','fixture')})
def run():
    agents=[d.h.load(v.write(k)) for k in ('base',ARM)]
    records={}
    counts={}
    for c,r,a,g in d.h.panel():
        before,after=[inspect(agent,c,r,a) for agent in agents]
        assert before==after
        group=g['v26_state']
        records[c['task']]=dict(group=group,**before)
        totals=counts.setdefault(group,Counter())
        totals.update(n=1,early=bool(before['first']),detected=bool(before['conflicts']),
                      explicit=bool(before['explicit']),reread=bool(before['after_edit']),unowned=bool(before['unowned']))
        for mode,decision in before['outcomes'].items():
            totals[mode+'/'+decision['stop']]+=1
            if decision['stop']=='proposal':
                totals[mode+'/'+decision['grade']]+=1
                if decision['dearer']:totals[mode+'/dearer']+=1
    return dict(sha256=PIN,base=v.PIN,counts=counts,records=records)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
