"""Only visit IDs observed in a paid prefix. Stop before its last action and fork local shop state."""
from collections import Counter
import json,sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from matrix29 import v,ARM,PIN,read
sys.path.insert(0,str(v.HERE.parent/'v27-plan'))
import dispatch27 as d

def probe(a,case,record,actions):
    q,w=d.seed(a,case)
    query=q.field_terms().copy()
    assert actions[-1]['name'] in ('submit_purchase','decline')
    full=set()
    def absorb(name,o):
        if name=='contact_customer':q.field_answer(o)
        if name in ('detail_product','find_goods','contrast_products'):
            if name!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' not in x:continue
                q.rows.setdefault(x['id'],{}).update(x)
                if 'facts' in x:full.add(x['id'])
    for i,act in enumerate(actions[:-1],1):
        absorb(act['name'],w.respond(dict(action=act,step=i))['observation'])
    assert not w.finish and dict(w.cart)==record['cart']
    baseline=dict(w.cart)
    q.rows_rev+=1
    owners={k:q.hr_owner(k) for k in q.rows}
    def rank(omit):
        if not query.keys()<=q.named_terms.keys() or any(not t[1] for t in q.named_terms.values()):
            return dict(stop='reply'),[]
        proposal={}
        unseen=[]
        absent=[]
        bad=[k for k in w.cart if q.field_conflict(k,(True,False))]
        missing=False
        omitted_detail=Counter()
        for n,item in q.numbered:
            cat=item.shelf.casefold()
            term=q.named_terms.get(cat)
            options=[]
            unknown=[]
            for key,x in q.rows.items():
                if owners[key]!=n or x.get('aisle_name','').casefold()!=cat or x.get('stock_ok') is not True:continue
                if type(x.get('price')) is not int or x['price']<=0:continue
                if term and q.named_rows.get(key)!=(cat,term[1]):
                    if not q.named_rows.get(key,(None,None))[1]:unknown.append((x['price'],key))
                    continue
                if key in full:options.append((x['price'],key))
            if options:
                price,k=min(options)
                if k in proposal:return dict(stop='joint'),[]
                proposal[k]=item.qty
            else:
                price=float('inf')
                missing=True
            for p,k in unknown:
                if p>=price:continue
                (absent if k in full else unseen).append((p,k))
                if k in full:
                    field=term[0]
                    present=field in q.rows[k] or field in q.rows[k].get('facts',{})
                    omitted_detail['field_present' if present else 'field_absent']+=1
                    omitted_detail['unnamed_row' if k not in q.named_rows else 'named_row']+=1
        todo=[k for _,k in sorted(unseen)]
        evidence=dict(omitted=len(absent),unread=len(unseen),detail=omitted_detail)
        if missing:return dict(stop='pool',**evidence),todo
        if proposal==baseline:return dict(stop='same',**evidence),[]
        if unseen or (absent and not omit):return dict(stop='cheaper_unknown',**evidence),todo
        cost=sum(q.rows[k]['price']*qty for k,qty in proposal.items())
        if cost>q.budget:return dict(stop='budget',**evidence),[]
        ask=bool(q.process)
        if ask and w.messages>=q.msg_limit:return dict(stop='no_contact',**evidence),[]
        edits=sum(proposal.get(k)!=baseline.get(k) for k in set(proposal)|set(baseline))
        needed=len(set(proposal)|set(bad))+edits+int(ask)+2
        if len(w.history)+needed>q.max_steps:return dict(stop='steps',**evidence),[]
        grade=d.h.evaluate(case,'order',proposal,w.asked,True,False)
        return dict(stop='proposal',grade=grade,need=needed,edits=edits,ask=ask,**evidence),[]
    result={}
    for turn in range(3):
        strict,todo=rank(False)
        hypothetical,_=rank(True)
        row=result[str(turn)]=dict(strict=strict,complete_contract=hypothetical,probes=turn)
        if turn==2 or not todo or len(w.history)+3>q.max_steps:break
        selected=todo[:4]
        assert len(set(selected))==len(selected) and all(k in q.rows and k not in full for k in selected)
        response=w.respond(dict(step=len(w.history)+1,action=dict(name='contrast_products',
            args=dict(chosen_listings=selected))))
        assert not response['finished'] and not response['replayed']
        details=response['observation']
        assert [x['id'] for x in details['listings_set']]==selected
        absorb('contrast_products',details)
        assert dict(w.cart)==baseline
    return result

def run():
    reference=read('final-carts')['records']
    agents=[d.h.load(v.write(arm)) for arm in ('base',ARM)]
    records={}
    totals={}
    for case,record,actions,meta in d.h.panel():
        key=case['task']
        group=meta['v26_state']
        pair=[probe(a,case,record,actions) for a in agents]
        assert pair[0]==pair[1]
        rows=pair[0]
        before=rows['0']['strict']
        assert before['stop']==reference[key]['outcomes']['strict']['stop'],(key,before,reference[key])
        counts=totals.setdefault(group,Counter())
        counts.update(n=1)
        if before['stop']=='cheaper_unknown':
            for field,value in before['detail'].items():counts['lines/'+field]+=value
            counts['initial/'+('both' if before['unread'] and before['omitted'] else 'unread' if before['unread'] else 'omitted')]+=1
        for i in range(3):
            current=rows[str(min(i,len(rows)-1))]
            counts['comparisons/'+str(i)]+=current['probes']
            for name in ('strict','complete_contract'):
                decision=current[name]
                counts[f"{name}/{i}/"+decision['stop']]+=1
                if 'grade' in decision:counts[f"{name}/{i}/"+decision['grade']]+=1
        records[key]=dict(group=group,branches=rows)
    assert set(records)==set(reference)
    return dict(control=v.PIN,trial=PIN,totals=totals,records=records)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
