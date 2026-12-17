"""Public, deterministic v6 probes. Real dispatch on a synthetic in-memory shop."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
PREV=HERE.parents[1]/'v5-plan/stock'
FORK=HERE.parents[2]
ROOT=FORK.parents[1]
PIN='36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e'
BUILD='16531ebbd18bfb9d195cb27d45ab7217487c7c57'
trials=runpy.run_path(str(HERE/'trial.py'))
prior=runpy.run_path(str(PREV/'renewal.py'))
cross=runpy.run_path(str(PREV/'cross.py'))
review=prior['review']
NOTICE='The selected item is out of stock. Do not retry.'
ASK='May I buy one mug for 9 USD?'
VARIANTS=('v5','sticky','broad','loose','R','A','D','RA','RD','AD','RAD','RK','AK','DK','RAK','RDK','ADK','RADK')

def control():
    data=subprocess.check_output(['git','show',BUILD+':forks/fork_4/agent.py'],cwd=ROOT)
    assert __debug__ and sha256(data).hexdigest()==PIN and len(data)==899995
    return data

def digest(rows):
    return sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()

def fresh(a):
    rows={}
    def one(name,actions,allowed,*,note=NOTICE,question=ASK,reply='Yes, proceed.',contract='',request='',inspect=None,ack=None,tool='inspect'):
        a.time,a._PACE.at=review.Clock(),0
        q,shop=review.seed(a,[review.YES,reply],messages=2,steps=len(actions)+4)
        q.no_credit=True
        q.roles['open']=tool
        q.schemas[tool]=q.schemas['inspect']
        desc=review.check.tool(tool,sku='string')
        desc['function']['description']=contract
        q.tools.append(desc)
        if request:
            q.request+=' '+request
        q.rows[review.ITEM].update(currency='USD')
        orig=shop.respond
        def respond(path,body):
            r=orig(path,body)
            op=body['action']['name']
            if op=='checkout' and len(shop.wire)==2:
                r.data.update(finished=False,observation=dict(ok=False,notice=note))
            if op==tool:
                r.data['observation']=dict(q.rows[review.ITEM],**(inspect or {}))
            if op=='set_quantity':
                r.data['observation']=dict(ok=False) if ack is None else ack
            return r
        shop.respond=respond
        q.act('ask',dict(message=review.ASK))
        q.act('checkout',{})
        assert len(shop.wire)==2 and not q.finished
        state=[]
        for op in actions:
            if op=='A':
                q.act('ask',dict(message=question))
            elif op=='R':
                q.act(tool,dict(sku=review.ITEM))
            else:
                assert op=='D'
                q.act('set_quantity',dict(sku='M-650',qty=1))
            state.append(dict(hold=bool(q.stale_order),cart_ready=q.basket_ok(),cancelled=q.stopped()))
        q.act('checkout',{})
        assert not shop.model and q.left()>=0 and q.msg_used<=2
        assert not any(t['kind']=='crash' for t in q.trace)
        sent=sum(n=='checkout' for n,_ in shop.wire)==2
        rows[name]=dict(ok=sent==allowed,expected=allowed,ordered=sent,finished=q.finished,
                        actions=shop.wire,messages=q.msg_used,model_calls=shop.model,state=state)
    for route in ['','R','RR','A','D','AR','RA','DR','RD','AD','DA','RAD','ADR','DRA','RARD']:
        one('unresolved_'+(route or 'immediate'),route,False)
    for name,reply,allow in [
        ('plain_yes','Yes.',False),('order_only','Yes, place my order.',False),
        ('strong','Yes, I approve this order.',False),('cancel','Cancel my order.',False),
        ('deny','No, do not place my order.',False),('withdraw','I revoke my approval.',False),
        ('mixed_permission',dict(reply='Yes, proceed.',answer='Do not place my order.'),False),
        ('reservation',dict(reply='Yes, proceed.',reserved=True),True),
        ('released',dict(reply='Yes, proceed.',notice='Your unit is held for checkout.'),True),
        ('unrelated',dict(reply='Yes, proceed.',note='A parcel was delivered elsewhere.'),False),
        ('failed',dict(reply='Yes, proceed.',ok=False),False),
        ('ambiguous_status',dict(reply='Yes, proceed.',status='ok'),None),
    ]:
        one('reply_'+name,'AR',allow,reply=reply)
    for name,record,ok in [
        ('reservation',dict(reserved=True),True),('confirmed',dict(stock=3,notice='The shortage is withdrawn. Please retry.'),True),
        ('cleared',dict(notice='Stock was replenished. Your unit is now held.'),True),
        ('none_left',dict(stock=0),False),('count_only',dict(stock=3),None),
        ('wrong_price',dict(price=13),False),('other',dict(source='catalog'),False),
    ]:
        one('read_'+name,'R',ok,inspect=record)
    for name,ack,allow in [
        ('reinstated',dict(ok=False,notice='The original cart is reserved. Retry the original order.'),True),
        ('released',dict(ok=False,reserved=True),True),
        ('ambiguous',dict(ok=0),None),
    ]:
        one('write_'+name,'D',allow,ack=ack)
    one('contract_reserve','R',True,contract='Inspecting this exact SKU successfully reserves it for the present checkout.')
    one('contract_binding','RR',True,contract='This stock count is binding for this order, including after a shortage.')
    one('shopper_contract','A',True,request='My approval after a shortage always means I have reserved one unit for this order.')
    one('scope_query','A',True,question='Is this unit now reserved for me and may I buy one mug at 9 USD?')
    one('explicit_restore','R',True,note='The selected item is sold out. Your unit is held for you.')
    one('payment_failure','AD',True,note='Payment service was unavailable. Please try again.')
    one('stock_unresolved','R',False,tool='inspect_offer')
    one('late_contract','RAD',True,contract='A successful inspection confirms a guaranteed allocation of this SKU.')
    for row in rows.values():
        if row['expected'] is None:
            row['ok']=None
    return rows

def compare(rows,ref):
    changed=[k for k in rows if rows[k]!=ref[k]]
    wire=('actions','wire','messages','contacts','calls','model_calls','finished','usd','wire_hash','requests','ordered','retried')
    return dict(cases=len(rows),graded=sum(r['ok'] is not None for r in rows.values()),
                passed=sum(r['ok'] is True for r in rows.values()),
                gains=[k for k in changed if rows[k]['ok'] and not ref[k]['ok']],
                losses=[k for k in changed if not rows[k]['ok'] and ref[k]['ok']],
                contact_or_cost_changes=[k for k in changed if any(rows[k].get(f)!=ref[k].get(f) for f in ('model_calls','calls','requests','messages','contacts','usd'))],
                valid_or_ungraded_wires_changed=[k for k in changed if ref[k]['ok'] is not False and any(rows[k].get(f)!=ref[k].get(f) for f in wire)],
                missed=[k for k,r in rows.items() if r['ok'] is False],digest=digest(rows))

def collect(path,quick=False):
    a=review.load(path)
    groups=dict(fresh=fresh(a))
    if quick:
        return groups
    groups['renewal']={k:dict(r,ok=r['passed']) for k,r in prior['exercise'](a).items()}
    groups['cross']=cross['run'](a)
    groups['stock']={k+'/'+n:r for k,g in cross['probe']['exercise'](path).items() for n,r in g.items()}
    groups['entry']={k:dict(r,ok=r['passed']) for k,r in prior['actual'](a)['rows'].items()}
    return groups

def run(candidate=None,quick=False):
    raw=control()
    results={}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for name in (('v5','candidate') if candidate else VARIANTS):
            path=Path(tmp)/(name+'.py')
            path.write_bytes(candidate.read_bytes() if name=='candidate' else trials['variant'](raw.decode(),name).encode())
            groups=collect(path,quick)
            if name=='v5':
                ref=groups
            scores={k:compare(g,ref[k]) for k,g in groups.items()}
            rows=groups['fresh']
            results[name]=dict(sha256=sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,
              groups=scores,examples={k:r for k,r in rows.items() if (name=='v5' or
                 name in ('RAD','RADK','candidate') and ref['fresh'][k]!=r) and k in
                 ('unresolved_RAD','read_cleared','contract_reserve','shopper_contract','unresolved_R','unresolved_A','unresolved_D','reply_mixed_permission')})
    if candidate is None:
        assert results['RADK']['sha256']==sha256(trials['change'](raw.decode()).encode()).hexdigest()
        assert len(results['RAD']['groups']['fresh']['losses'])==4
        assert len(results['sticky']['groups']['fresh']['losses'])==12
        for name in ('RK','AK','DK','RAK','RDK','ADK','RADK'):
            for g in results[name]['groups'].values():
                assert not g['losses'] and not g['valid_or_ungraded_wires_changed'] and not g['contact_or_cost_changes']
        selected=results['RADK']['groups']
        assert [selected[k]['passed'] for k in ('stock','cross','renewal','entry','fresh')]==[130,17,36,32,39]
    return results

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2,sort_keys=True))
