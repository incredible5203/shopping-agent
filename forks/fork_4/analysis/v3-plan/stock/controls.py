"""Offline stock rewrite challenge, with in-memory synthetic receipts only."""
from pathlib import Path
import json
import sys
import tempfile
from types import SimpleNamespace
from hashlib import sha256

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'v1-build')]
from offline import check,load
from basket import seeded,SKU,ALT,EXTRA
import routes,trial,model_only,loose

FORK=HERE.parents[2]
PIN='8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846'
EXTRA2='PL-8102'
NOTICE='One of the selected products has run out. Pick a replacement.'
SOLD={'kind':'change','sold_out':True,'gone':[],'summary':'No stock available.'}


class Shop:
    def __init__(self,lines,notes):
        self.lines=lines.copy()
        self.notes=notes.copy()
        self.orders=[]
        self.models=0
        self.actions=[]
        self.reply=check.YES
        self.reject=None
        self.view={}
        self.last=None
        self.invalid=[]

    def respond(self,path,body):
        if path=='/inference/chat/completions':
            self.models+=1
            if 'SOLD-OUT CART LINE:' in str(body['messages']):
                answer={'fits':[]}
            elif 'THE NOTE:' not in str(body['messages']) or self.last is None:
                self.invalid.append('model')
                answer={}
            else:
                answer=self.last
            data=dict(choices=[dict(message=dict(content=json.dumps(answer)))],usage=dict(cost=0.0001))
        else:
            assert path=='/environment/call'
            action=body['action']
            name,args=action['name'],action['args']
            self.actions.append(action)
            done=False
            if name=='checkout':
                assert not args
                if self.notes:
                    text,self.last=self.notes.pop(0)
                    obs={'observation':{'fine':True},'refusal':[text]}
                else:
                    self.orders.append(self.lines.copy())
                    obs={'fine':True}
                    done=True
            elif name=='set_quantity':
                k,n=args['sku'],args['qty']
                if k==self.reject:
                    obs={'ok':False}
                else:
                    if n:
                        self.lines[k]=n
                    else:
                        self.lines.pop(k,None)
                    obs=dict(ok=True,cart=[dict(sku=i,qty=q) for i,q in self.lines.items()])
            elif name=='decline':
                obs={'ok':True}
                done=True
            elif name=='ask':
                obs={'reply':self.reply}
            elif name=='detail':
                obs=self.view[args['sku']]
            elif name=='basket_view':
                obs=dict(cart=[dict(sku=i,qty=n) for i,n in self.lines.items()])
            else:
                raise AssertionError(name)
            data=dict(step=body['step'],finished=done,observation=obs)
        return SimpleNamespace(error=None,data=data)


def setup(a,notes,lines=2,left=10):
    q,_=seeded(a)
    q.cart_at=q.env.step=q.max_steps-left
    q.rows[EXTRA2]=dict(q.rows[EXTRA],sku=EXTRA2,price=6)
    q.seen_order.append(EXTRA2)
    if lines==2:
        q.cart_lines[EXTRA]=1
        q.items.append(a.Item('plate','plates',1,[]))
        q.brief['items'].append(dict(name='plate',shelf='plates',quantity=1,musts=[]))
    q.schemas['detail']=check.tool('detail',sku='string')['function']['parameters']
    q.msg_limit=2
    shop=check.OfflineProxy.case=Shop(q.cart_lines,notes)
    assert q.basket_ok()
    return q,shop


def attempt(q):
    reply=q.act('checkout',{})
    if reply and not reply.get('finished'):
        q.refused_at=q.step
        q.observe('checkout',reply['observation'])
    return reply


def exercise(a):
    rows={}
    def outcome(case,expected,route='wire'):
        assert not shop.invalid and not any('crash' in e['kind'] for e in q.trace)
        assert q.left()>=0 and q.msg_used<=q.msg_limit
        external_decline = not q.finished and bool(q.left())
        if external_decline:
            q.act('decline',{})
        names=[r['name'] for r in shop.actions]
        assert q.finished or q.left()==0
        rows[case]=dict(route=route,expected=expected,ordered=bool(shop.orders),
            ok=bool(shop.orders)==expected,finished=q.finished,steps=len(names),
            calls=shop.models,usd=round(shop.models*0.0001,8),messages=q.msg_used,actions=names,probe_decline=external_decline,
            wire_hash=sha256(json.dumps(shop.actions,sort_keys=True).encode()).hexdigest()[:16])
    def edit(i,n):
        return q.act('set_quantity',dict(sku=i,qty=n))
    def swap(i,j):
        edit(j,1)
        edit(i,0)
    def inspect(i,n):
        shop.view[i]=dict(q.rows[i],stock=n)
        r=q.act('detail',dict(sku=i))
        q.observe('detail',r['observation'])
    for case,goal in [('same',False),('other_swapped',False),('same_readded',False),('quantity_only',False),
            ('positive_reread',False),('old_all_replaced',True),('confirmed_zero_swap',True),
            ('confirmed_false_swap',True),('unresolved_positive_swap',False),('failed_removal',False),
            ('late_shortage',False),('missing_approval',False),('cancelled',False),
            ('new_limit_low',False),('under_limit',True),('false_named',False),
            ('named_swap',True),('named_unchanged',False),('two_named_one_removed',False),
            ('substring_swap',False),('wrong_quantity',False),('replacement_sold',False),
            ('revised_quantity',True),('approval_renewed',True),('approval_denied',False)]:
        text,note=NOTICE,SOLD
        if case.startswith('named_'):
            text,note='The item '+SKU+' is now unavailable from this shop.',dict(SOLD,gone=[SKU])
        elif case=='false_named':
            note=dict(SOLD,gone=[SKU])
        elif case=='substring_swap':
            text,note='The item '+ALT+' is unavailable on the page.',dict(SOLD,gone=[SKU])
        elif case=='two_named_one_removed':
            text,note=SKU+' and '+EXTRA+' have both sold out.',dict(SOLD,gone=[SKU,EXTRA])
        q,shop=setup(a,[(text,note)])
        attempt(q)
        if case=='positive_reread':
            inspect(SKU,2)
            inspect(EXTRA,2)
        elif case=='other_swapped':
            swap(EXTRA,EXTRA2)
        elif case=='same_readded':
            edit(SKU,0)
            edit(SKU,1)
        elif case=='quantity_only':
            q.items[0].qty=2
            edit(SKU,2)
        elif case=='old_all_replaced':
            swap(SKU,ALT)
            swap(EXTRA,EXTRA2)
        elif case in ('unresolved_positive_swap','false_named','substring_swap','named_swap','two_named_one_removed'):
            swap(SKU,ALT)
        elif case not in ('same','named_unchanged'):
            inspect(SKU,False if case=='confirmed_false_swap' else 0)
            if case=='failed_removal':
                shop.reject=SKU
            swap(SKU,ALT)
            if case=='late_shortage':
                inspect(EXTRA,0)
            if case=='wrong_quantity':
                edit(ALT,2)
            if case=='replacement_sold':
                inspect(ALT,0)
            if case=='revised_quantity':
                q.items[0].qty=2
                edit(ALT,2)
            if case in ('new_limit_low','under_limit'):
                q.order_limit=12 if case=='new_limit_low' else 13
            if case=='cancelled':
                q.cancelled=True
            if case in ('missing_approval','approval_renewed','approval_denied'):
                q.process=[dict(step=check.DUTY,when='order',messages=1,reply=True)]
                if case!='missing_approval':
                    shop.reply=check.YES if case=='approval_renewed' else check.NO
                    q.act('ask',{'message':'May I order 1 mug and 1 plate for 13 USD?'})
        attempt(q)
        outcome(case,goal)
    for case,goal in [('ordinary',True),('budget_down',False),('budget_up',True),('drop',True),
                      ('price_changed',False),('price_refreshed',True),('unknown_signal',False)]:
        note={'ordinary':None,'budget_down':dict(kind='change',budget=11),'budget_up':dict(kind='change',budget=25),
              'drop':dict(kind='change',drop=[dict(item=1,need='color: red')]),
              'price_changed':dict(kind='change',price_moved=True),'price_refreshed':dict(kind='change',price_moved=True),
              'unknown_signal':{}}[case]
        q,shop=setup(a,[(NOTICE if case=='unknown_signal' else 'The checkout terms have changed since your last visit.',note)] if note is not None else [])
        if case=='drop':
            q.items[0].musts=['color: red']
        attempt(q)
        if case=='price_refreshed':
            edit(SKU,1)
        if not q.finished:
            attempt(q)
        outcome(case,goal)
    for n in (1,2):
        for left in (2,3,7):
            q,shop=setup(a,[(NOTICE,SOLD)],n,left)
            q.finish(again=True)
            if not q.finished:
                q.finish()
            outcome('forced_'+str(n)+'_'+str(left),False,'finish')
    for case,text,note,want in [
            ('spurious_stock_budget','My new budget has gone up to 25 USD.',dict(SOLD,budget=25),True),
            ('spurious_stock_service','Checkout is unavailable temporarily. Please retry.',SOLD,True),
            ('spurious_stock_price',SKU+' has gone up in price since yesterday.',dict(SOLD,price_moved=True),True),
            ('stock_negated','The item is not sold out. Please try checkout again.',SOLD,True),
            ('mentioned_available',SKU+' is still available, but one other item has sold out.',dict(SOLD,gone=[SKU]),False),
            ('two_statuses',SKU+' is still available, but '+EXTRA+' is sold out.',dict(SOLD,gone=[EXTRA]),True),
            ('bare_exit','Your pick is gone, please choose another one.',SOLD,False),
            ('no_budget_stock','One item is sold out and the others are available.',{},False),
            ('no_budget_budget','The budget has been increased to 35 USD.',{},True),
            ('no_budget_transient','Network issue during payment. Try again shortly.',{},True),
            ('no_budget_gone','The selected listing is gone. It cannot ship.',{},False),
            ('discount','The discount is gone, use the regular price.',SOLD,True),
            ('old_offer','The old offer has run out. Prices are unchanged.',SOLD,True),
            ('credit','The remaining credit is zero. Charge the full price.',SOLD,True),
            ('promotion','The promotion is sold out, the items are in stock.',SOLD,True),
            ('no_longer','It is no longer sold out, please retry.',SOLD,True),
            ('conditional','If this item is out of stock, replace it. Otherwise retry.',SOLD,True),
            ('offer_ended','The offer is gone, but all products are still available at the same price.',SOLD,True),
            ('pickup_only','This item is unavailable for pickup, but delivery has been confirmed. Please retry.',dict(kind='change',sold_out=False),True),
            ('other_store','The item is out of stock in the other store. Both of your items are available here.',{},True),
            ('other_customer','This product is unavailable to nonmembers. Your membership was verified, try again.',{},True),
            ('other_branch','This article is sold out at a nearby branch, but our shipment is reserved.',{},True),
            ('conditional_then_fact','If you cannot order, tell me. This item is out of stock.',SOLD,False),
            ('not_our_item','An unrelated item is gone, your items are still available.',SOLD,True),
            ('unrelated_id',EXTRA2+' is sold out, but your items are available.',SOLD,True),
            ('different_depletion','This item is out of stock. Please choose another one.',SOLD,False),
            ('one_step_after_refusal','This offer has run out and cannot be purchased.',SOLD,False),
            ('one_step_product','This product has run out and cannot be purchased.',SOLD,False),
            ('stock_and_price','One item has sold out. The new spending limit is 24 USD.',dict(SOLD,budget=24),False)]:
        q,shop=setup(a,[(text,note)],left=2 if case.startswith('one_step') else 10)
        if case.startswith('no_budget'):
            q.cost=q.limits.spend_hard
        attempt(q)
        if case=='mentioned_available':
            swap(SKU,ALT)
        elif case=='two_statuses':
            swap(EXTRA,EXTRA2)
        elif case=='spurious_stock_price':
            edit(SKU,1)
        elif case=='different_depletion':
            inspect(EXTRA2,0)
            swap(SKU,ALT)
        if case=='bare_exit':
            q.bare_finish()
        else:
            attempt(q)
        if case.startswith('no_budget'):
            assert shop.models==0
        outcome(case,want,'bare_finish' if case=='bare_exit' else 'wire')
    for case,goal in [('second_refusal',False),('second_refusal_swapped',True),('second_refusal_wrong_line',False)]:
        q,shop=setup(a,[(NOTICE,SOLD)]*2)
        attempt(q)
        inspect(SKU,0)
        swap(SKU,ALT)
        attempt(q)
        assert not shop.notes
        if case=='second_refusal_swapped':
            inspect(EXTRA,0)
            swap(EXTRA,EXTRA2)
        elif case=='second_refusal_wrong_line':
            swap(EXTRA,EXTRA2)
        attempt(q)
        outcome(case,goal)
    for kind,text in [('pair',SKU+' and '+EXTRA+' have both sold out.'),
                      ('plural','Your items are all sold out.')]:
        for replace_all in (False,True):
            q,shop=setup(a,[(text,{})])
            q.cost=q.limits.spend_hard
            attempt(q)
            inspect(SKU,0)
            swap(SKU,ALT)
            if replace_all:
                swap(EXTRA,EXTRA2)
            attempt(q)
            assert shop.models==0
            outcome(kind+('_complete' if replace_all else '_partial'),replace_all)
    for renew in (False,True):
        q,shop=setup(a,[(NOTICE,SOLD)])
        q.process=[dict(step=check.DUTY,when='order',messages=1,reply=True)]
        q.act('ask',{'message':'May I order 1 mug and 1 plate for 14 USD?'})
        assert q.consent==q.order_key() and not q.gate_due('order')
        attempt(q)
        inspect(SKU,0)
        swap(SKU,ALT)
        assert q.gate_due('order')
        if renew:
            q.act('ask',{'message':'May I order 1 mug and 1 plate for 13 USD?'})
        attempt(q)
        outcome('after_swap_'+('renewed' if renew else 'old_permission'),renew)
    for path in ('auto','auto_rejected','late','review','notice','bare'):
        q,_=routes.setup(a,6)
        shop=check.OfflineProxy.case=Shop(q.cart_lines,[(NOTICE,SOLD)])
        if path.startswith('auto'):
            if path=='auto_rejected':
                shop.reject=ALT
            calls=[dict(id='sell',type='function',function=dict(name='checkout',arguments='{}'))]
            q.carry_out(calls,0,'checkout',{},'checkout','',True,False,False,set())
            if shop.orders:
                assert shop.orders==[{ALT:1}]
        else:
            q.budget=20
            pre=q.hr_snapshot()
            attempt(q)
            if path=='late':
                q.swap_checkout('checkout',SKU,ALT,[],[])
            elif path=='review':
                q.carry_plan({SKU:1},[dict(sku=SKU,qty=1)],'set_quantity','checkout',[])
            elif path=='notice':
                q.budget=40
                q.hr_recheckout(pre)
            elif path=='bare':
                q.bare_finish()
        outcome('route_'+path,path=='auto',path)
    return rows


def controls(candidate=None):
    from recordings import Clock
    base=(FORK/'agent_v2.py').read_text()
    assert __debug__ and sha256(base.encode()).hexdigest()==PIN
    variants={'v2':lambda s:s,'note_only':model_only.transform,'loose':loose.transform,
              'singular':trial.transform,'strict':trial.strict,'scoped':trial.scoped}
    if candidate:
        variants={'v2':variants['v2'],'candidate':lambda s:Path(candidate).read_text()}
    results={}
    runs={}
    tmp=Path('/tmp/oro-f4-v1')
    tmp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as name:
        for label,apply in variants.items():
            path=Path(name)/(label+'.py')
            path.write_text(apply(base))
            a=load(path)
            a.time=Clock()
            now=runs[label]=exercise(a)
            control=runs['v2']
            assert list(now)==list(control)
            gains=[k for k in now if not control[k]['ok'] and now[k]['ok']]
            losses=[k for k in now if control[k]['ok'] and not now[k]['ok']]
            results[label]=dict(sha256=a.source_digest,delta=path.stat().st_size-len(base.encode()),
                passed=sum(x['ok'] for x in now.values()),misses=[k for k in now if not now[k]['ok']],
                gains=gains,losses=losses,
                changes_to_valid_wires=[k for k in now if control[k]['ok'] and control[k]['wire_hash']!=now[k]['wire_hash']],
                resource_changes=[k for k in now if any(control[k][field]!=now[k][field] for field in ('calls','usd','messages'))])
    arm=next(reversed(runs))
    rows=[dict(case=k,v2=row,**({arm:runs[arm][k]} if row!=runs[arm][k] else {})) for k,row in runs['v2'].items()]
    return dict(cases=len(rows),positive=sum(row['v2']['expected'] for row in rows),arms=results,
        scope='Wire probes with synthetic responses. Missing selected row means identical. Probe declines are explicit harness actions, never agent credit.',
        rows=rows)


if __name__=='__main__':
    report=controls(*sys.argv[1:])
    print(json.dumps(report,indent=2,sort_keys=True))
