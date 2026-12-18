"""Fixed-state projections. Never make a request or infer a new answer from a paid response."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base11 import *
from panel11 import FINAL,set_duty
ARMS=['v10','A','B','I','BI','BIC','BIS','BISR','BISRN','BISRQ','BISRNQ','BISRNQW',FINAL]
def run():
    agents={arm:ex.load(trial) for arm,trial in codes()}
    a=agents['v10']
    flags=[]
    rows=[]
    for c,t in inputs():
        q=p.setup(a,c)
        set_duty(a,c,q,'literal')
        fit=False
        seen=set()
        closed=set()
        basket=set()
        changes=Counter()
        lost=[]
        errors=[]
        tokens=set()
        first={}
        after_fit=0
        changed=0
        notified=0
        late=0
        before=()
        last_issue=''
        last_edit=0
        for shop,i,act,obs0 in p.replay(c,t):
            name=act['name']
            args=act['args']
            after=h.evaluate(c,'order',shop.cart,True,True,False)=='correct_order'
            if name in ('find_goods','detail_product','contrast_products'):
                q.absorb(q.unspelled(name,obs0))
                seen.update(x['id'] for x in p.details(act,obs0))
                if fit:after_fit+=1
            if obs0.get('further'):tokens.add(obs0['further'])
            if 'error' in obs0 or 'issue' in obs0:
                assert name=='find_goods' and args['token_token'] not in tokens
                errors.append(str(obs0.get('error',obs0.get('issue')))[:100])
            if name=='put_quantity':
                key=tuple(sorted(shop.cart.items()))
                if key!=before:
                    prop=args['article']
                    if before:closed.add(before)
                    if key in closed:changes['repeat']+=1
                    if fit:
                        changes['edit_after']+=1
                        if not after:
                            lost.append(i)
                            changes['discard' if args['verb_type']=='discard' else 'plus']+=1
                    if args['verb_type']=='plus':
                        prod=shop.by_id[prop]
                        if prop in seen and not any(h.matches(prod,l) for l in c['lines']):
                            changes['reject']+=1
                            if prop in basket:changes['again']+=1
                            if c['hidden'] is None or shop.asked:changes['after_required']+=1
                        basket.add(prop)
                    before=key
                    q.cart_at=i
                    q.cart_lines=dict(shop.cart)
                    last_edit=i
                    q.cart_view=None
                    changed+=1
            if name=='trolley_contents':
                q.cart_view=obs0
                q.cart_seen_at=i
            if name=='contact_customer':
                msg=args['note_text']
                ask=q.delivered_answer(obs0,'order') or ''
                if shop.asked and not notified:notified=i
                if last_edit:late+=1
                if c['approval'] and q.affirmative(ask):
                    q.env.step=i-1
                    q.msg_used=shop.messages-1
                    assert dict(shop.cart)==q.cart_lines
                    issue=q.basket_issue(q.order_view())
                    flags.append(dict(task=c['task'],turn=i,lines=len(c['lines']),mode=c['mode'],
                        active=not bool(issue),problem=issue,guide=int(agents[FINAL].Loom.approval_context(q)),available=q.left(),remaining=q.msg_limit-q.msg_used,
                        quote=int(q.quote_matches(msg,False)),price=int(q.quote_matches(msg,True)),
                        **{arm:int(aa.Loom.simple_permission(q,msg)) for arm,aa in agents.items()},message=msg))
                q.bind_field(obs0,('order',''))
            fit=after
            if fit and 'fit' not in first:first['fit']=i
        q.env.step=i
        last_issue=q.basket_issue(q.order_view())
        rows.append(dict(task=c['task'],mode=c['mode'],verdict=t['result']['verdict'],asked=notified,
           errors=' | '.join(errors),late=late,details_after_fit=after_fit,changed=changed,first=first.get('fit',0),
           lost=' '.join(map(str,lost)),recovered=int(bool(lost) and fit),last_edit=last_edit,
           read=int(q.cart_view is not None),issue=last_issue,unbound=sum(not v for v in q.field_terms.values()),
           **{k:changes[k] for k in ('plus','discard','edit_after','repeat','reject','again','after_required')}))
    assert len(rows)==540 and len(flags)==137
    assert all(not x['v10'] for x in flags)
    return {'state.csv':p.csv_text(rows),'questions.csv':p.csv_text(flags)}
def codes():
    from trial11 import trial
    for arm in ARMS:yield arm,trial(arm)
if __name__=='__main__':
    assert __debug__
    for name,obj in run().items():write(name,obj)
