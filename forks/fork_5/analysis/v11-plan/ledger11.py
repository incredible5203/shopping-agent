"""Replay shop events only. An agent check on a proposed brief is explicitly conditional."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base11 import *
from decimal import Decimal
def clauses(a,q):
    return [s.strip() for s in re.split(r'[.!?](?=\s|$)',q.request) if re.fullmatch(a.CART_READY+a.CART_APPROVAL+a.BEFORE_CHARGE,s.strip(),re.I)]

def inspect(a,c,t):
    r=t['result']
    q=p.setup(a,c)
    due=clauses(a,q)
    assert len(due)==int(c['approval'])
    shop=h.Shop(c)
    opened=set()
    best=[{x['id'] for x in c['products'] if h.matches(x,line) and
           x['price']==min(y['price'] for y in c['products'] if h.matches(y,line))} for line in c['lines']]
    first_write=last_write=read=feasible=disclosed=grant=complete=visible=first_full=first_correct=0
    cart_changes=revoked=wrong_seen=bad_add=late_writes=after_fit=0
    contacts=[]
    works=set()
    errors=[]
    count=Counter()
    for i,action in enumerate(t['actions'],1):
        previous=(dict(shop.cart),shop.consent,shop.asked)
        obs0=shop.respond(dict(step=i,action=action))['observation']
        name=action['name']
        count[name]+=1
        if 'error' in obs0 or 'issue' in obs0:errors.append(str(i))
        if name=='find_goods':
            works.add(prior.digest(action))
            if feasible:after_fit+=1
        for row in p.details(action,obs0):opened.add(row['id'])
        if all(g&opened for g in best):
            visible=visible or i
            if c['hidden'] is None or shop.asked:first_full=first_full or i
        if previous[0]!=dict(shop.cart):
            assert name=='put_quantity'
            first_write=first_write or i
            last_write=i
            cart_changes+=1
            if previous[1] and not shop.consent:revoked+=1
            if feasible:late_writes+=1
            if action['args']['verb_type']=='plus':
                target=action['args']['article']
                if not any(h.matches(shop.by_id[target],l) for l in c['lines']):
                    bad_add+=1
                    if target in opened:wrong_seen+=1
        if name=='trolley_contents':read=i
        fit=h.evaluate(c,'order',shop.cart,True,True,False)=='correct_order'
        if fit:feasible=feasible or i
        if fit and first_full:complete=complete or i
        if h.evaluate(c,'order',shop.cart,shop.asked,shop.consent,False)=='correct_order':
            first_correct=first_correct or i
        if name=='contact_customer':
            question=action['args']['note_text']
            answer=q.delivered_answer(obs0,'order')
            affirmative=bool(answer and q.affirmative(answer))
            if not previous[2] and shop.asked:disclosed=i
            if affirmative:grant=i
            q.cart_lines=dict(shop.cart)
            normalized=raw=0
            if due:
                q.process[0]['step']=p.STEP
                normalized=int(q.simple_permission(question))
                q.process[0]['step']=due[0]
                raw=int(q.simple_permission(question))
            contacts.append(dict(task=c['task'],mode=c['mode'],step=i,number=shop.messages,
              after_edit=int(last_write>0),after_read=int(read>last_write>0),ready=int(fit),signal=int(bool(h.APPROVE.search(question))),
              disclosure=int(i==disclosed),affirmative=int(affirmative),form=int(q.consent_question(question)),
              generic_would_rewrite=normalized,literal_would_rewrite=raw,
              grant=int(shop.consent),question=question,answer=answer or ''))
    assert shop.verdict()==r['verdict'] and r['cart']==dict(shop.cart) and shop.messages==r['messages']
    projected=h.evaluate(c,'order',shop.cart,shop.asked,shop.consent,False)
    product=h.evaluate(c,'order',shop.cart,True,True,False)
    failure=r['verdict']=='false_decline'
    group=('granted' if shop.consent else 'no_grant') if c['approval'] else (
        'other_ready' if failure and projected=='correct_order' else 'other_unfit' if failure else r['verdict'])
    last=len(shop.history)
    row=dict(task=c['task'],mode=c['mode'],wording=c['wording'],lines=len(c['lines']),result=r['verdict'],group=group,
        hypothetical=projected,merchandise=product,actions=last,left=55-last,calls=r['calls'],
        charged=str(sum((Decimal(str(x[3] or 0)) for x in t['inference']),Decimal())),non200=sum(x[2]!=200 for x in t['inference']),
        issues=' '.join(errors),messages=shop.messages,disclosed=disclosed,approval=int(shop.consent),revoked=revoked,
        final_yes=grant,approval_signal=sum(x['signal'] for x in contacts),contacts_after_edit=sum(x['step']>last_write>0 for x in contacts),
        first_write=first_write,last_write=last_write,changes=cart_changes,last_read=read,read_current=int(read>last_write>0),
        reads=count['trolley_contents'],empty=int(not shop.cart),first_visible_optimum=visible,all_details_and_answer=first_full,
        evidence_before_edit=int(0<first_full<first_write),first_fit=feasible,first_fit_and_evidence=complete,
        first_gradeable=first_correct,changed_after_fit=late_writes,lost_fit=int(feasible>0 and product!='correct_order'),
        excluded_adds=bad_add,excluded_adds_read=wrong_seen,searches=count['find_goods'],
        repeated_searches=count['find_goods']-len(works),search_after_fit=after_fit,
        last_change_left=55-last_write if last_write else 0,last_read_left=55-read if read else 0)
    return row,contacts

def run():
    a=ex.load(SOURCE.decode())
    rows,contacts=[],[]
    for c,t in inputs():
        r,cc=inspect(a,c,t)
        rows.append(r);contacts.extend(cc)
    assert len(rows)==540 and len(contacts)==1555
    assert sum(r['calls'] for r in rows)==10792 and sum(r['actions'] for r in rows)==15817
    assert sum(Decimal(r['charged']) for r in rows)==Decimal('10.636649810')
    result={}
    for name in sorted({r['group'] for r in rows}|{'all','three','missed','approval_required'}):
        part=[r for r in rows if r['group']==name or name=='all' or (name=='three' and r['lines']==3)
              or (name=='missed' and r['result']=='false_decline') or (name=='approval_required' and r['group'] in ('no_grant','granted'))]
        ids={r['task'] for r in part}
        cc=[z for z in contacts if z['task'] in ids and z['affirmative']]
        result[name]=dict(n=len(part),tasks={k:sum(bool(r[k]) for r in part) for k in
            ('issues','disclosed','revoked','final_yes','contacts_after_edit','read_current','first_visible_optimum',
             'all_details_and_answer','evidence_before_edit','first_fit','first_fit_and_evidence','first_gradeable',
             'changed_after_fit','lost_fit','excluded_adds','excluded_adds_read','search_after_fit','approval_signal',
             'repeated_searches','non200')},
            at_limit=sum(r['actions']==55 for r in part),late=sum(r['left']<=2 for r in part),
            late_edit=sum(0<r['last_change_left']<=4 for r in part),late_read=sum(0<r['last_read_left']<=2 for r in part),
            calls=sum(r['calls'] for r in part),steps=sum(r['actions'] for r in part),usd=str(sum(Decimal(r['charged']) for r in part)),
            messages=dict(Counter(str(r['messages']) for r in part)),merchandise=dict(Counter(r['merchandise'] for r in part)),
            hypothetical=dict(Counter(r['hypothetical'] for r in part)),modes=dict(Counter(r['mode'] for r in part)),
            yes=dict(n=len(cc),**{k:sum(z[k] for z in cc) for k in ('form','generic_would_rewrite','literal_would_rewrite','ready','after_read')}))
    return {'events.csv':p.csv_text(rows),'contacts.csv':p.csv_text(contacts),'events.json':result}
if __name__=='__main__':
    assert __debug__
    for name,obj in run().items():write(name,obj)
