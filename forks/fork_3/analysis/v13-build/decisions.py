"""Public comparisons of basket and retry decisions. No live service or model."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import sys


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
L = BASE/'v12-review'
checks = runpy.run_path(str(L/'retry/check.py'))
h = runpy.run_path(str(BASE/'v11-build/recovery_checks.py'))


def baskets(f):
    panel = runpy.run_path(str(L/'baskets.py'))['panel']
    cases = [
        ('strict',21,True,{},20),('reversed',21,True,dict(reverse=True),20),
        ('equivalent',20,False,{},20),('already cheaper',21,True,dict(cheaper='held'),20),
        ('equality allowed',21,False,{},21),('strict higher',22,True,{},21),
        ('no qualifying amount',20,True,{},None),('missing',21,True,dict(cheaper='absent'),None),
        ('sold',21,True,dict(cheaper='sold'),None),('wrong color',21,True,dict(cheaper='wrong color'),None),
        ('four strict',21,True,dict(steps=4),20),('four equivalent',20,False,dict(steps=4),20)]
    for case,cap,strict,options,amount in cases:
        a = panel(f,case,cap,strict,**options)
        b = panel(f,case,cap,strict,preview=True,**options)
        assert a['wire']==b['wire']
        changed = amount==20 and options.get('cheaper')!='held'
        b['matches'] = (a['wire']['bills']==([] if amount is None else [amount]) and
                        len(a['wire']['edits'])==(2 if changed else 0))
        yield b


def swap(f, label):
    s=f['basket']()
    s.cart_lines['C200']=1
    s.request='Buy a red bowl and a blue cup. Spend less than 21 US cents in total. If unavailable, end without buying.'
    s.budget=21
    s.brief.update(budget_unit='US cents', budget_scope='total')
    s.rows['B102']=s.full['B102']=dict(s.rows['B100'],sku='B102',price=9)
    s.lead_items={'1':['B100','B102'],'2':['C200']}
    s.seen_order.append('B102')
    cart=dict(s.cart_lines)
    writes,paid=[],[]
    steps=3 if label.startswith('three') else 4 if label=='four' else 10
    s.max_steps=s.step+steps
    if label=='three inclusive':
        s.request=s.request.replace('less than 21','at most 20')
        s.budget=20
    if label=='extra sold':
        s.rows['B103']=s.full['B103']=dict(s.rows['B100'],sku='B103',price=8,stock=False)
        s.lead_items['1'].insert(0,'B103')
        s.seen_order.insert(0,'B103')
    if label=='duty spent':
        s.process=[dict(when='order', step='Ask my approval before ordering',messages=1)]
        s.msg_limit=0
    fee=1 if label=='new fee' else 0
    def quote(rev):
        return dict(lines=[dict(item_id=i,quantity=q,price=s.rows[i]['price']) for i,q in cart.items()],
                    total=sum(s.rows[i]['price']*q for i,q in cart.items())+fee,tax=fee,
                    cart_id='A',binding=True,quote_revision=rev)
    if label in ('new fee','fresh quote','stale quote'):
        h['add'](f,s,'cart_view','read_cart',h['VIEW'])
        s.read_bill(quote(1),True)
        assert s.receipt()
    def write(a):
        writes.append(dict(a))
        if label=='refused '+str(len(writes)):
            return dict(error='Write refused'),False
        if a['qty']:
            cart[a['sku']]=a['qty']
        else:
            cart.pop(a['sku'],None)
        if label=='stock changed' and len(writes)==1:
            s.rows['B102']['stock']=False
        return dict(lines=[dict(sku=i, qty=q) for i,q in cart.items()]),False
    def order(a):
        paid.append(quote(3)['total'])
        return dict(charged=paid[-1]),True
    r=f['Router'](store=dict(order=order,decline=({},True),set_qty=write,
                            read_cart=lambda a:(quote(0 if label=='stale quote' else 2),False)))
    f['proxy'].ProxyClient.post_verbose=staticmethod(r)
    s.finish()
    expected=[20] if label in ('four','extra sold','fresh quote') else []
    ok=paid==expected and s.left()>=0 and s.msg_used<=s.msg_limit
    if label.startswith('three') or label=='duty spent':
        ok = ok and not r.actions
    if label in ('stock changed','refused 1','refused 2'):
        ok = ok and len(writes)==(2 if label=='refused 2' else 1)
    if expected:
        ok = ok and cart=={'B102':1,'C200':1}
    return dict(case=label,matches=ok,wire=r.actions,writes=writes,paid=paid,
                remaining=s.left(),models=r.model_calls,expected=expected)


def notice(f, words, refresh, price):
    s=f['basket']()
    s.items=s.items[:1]
    s.request='Buy one red bowl. Spend at most 10 US cents.'
    s.brief.update(budget_unit='US cents')
    s.budget=10
    attempts=[]
    def place(a):
        attempts.append(s.price_of('B100'))
        if len(attempts)==1:
            return dict(refusal=[words],listing=dict(s.rows['B100'],price=price)),False
        return dict(charged=price),True
    router=f['Router'](store=dict(order=place,decline=({},True)))
    f['proxy'].ProxyClient.post_verbose=staticmethod(router)
    s.finish(again=True)
    assert attempts==[10] and not s.receipt()
    marked=bool(s.incidents[-1]['price'])
    s.finish(again=False)
    should_pay = price==10 and not refresh
    return dict(case=words+' '+str(price),matches=marked==refresh and len(attempts)==1+should_pay,
                wire=router.actions,expected_retry=should_pay,marked=marked)


def run(source,pin):
    assert __debug__ and sha256(source.read_bytes()).hexdigest()==pin
    assert sha256((L/'baskets.py').read_bytes()).hexdigest()=='1a56b379aebe0ab5531ea78bd4bf03681f185ec28ad429a4c083c89c9e58c80b'
    assert sha256((L/'retry/check.py').read_bytes()).hexdigest()=='61ddcfab43cc6acb174002e760b793460ccd81d116500dfd04a0a4fd44f97507'
    for k,v in h['reader']['PINS'].items():
        assert sha256((BASE/k).read_bytes()).hexdigest()==v
    f=runpy.run_path(str(BASE/'v10-review/limits.py'))['load'](source,pin)
    out=dict(baskets=list(baskets(f)),
             swaps=[swap(f,n) for n in ('three strict','three inclusive','four','extra sold',
                  'refused 1','refused 2','stock changed','duty spent','new fee','fresh quote','stale quote')],
             notices=[notice(f,words,need,p) for p in (10,15) for words,need in (
                  ('Check the current price.',True),('A price changed since this cart was selected.',True),
                  ('Please verify the final amount due before retrying.',True),
                  ('Confirm your updated total!',True),('Do not check the current price.',False),
                  ('The current price is shown.',False),('Check the current stock.',False),
                  ('Please retry.',False))])
    renewal = {}
    for why in ('A price changed since this cart was selected.','Check the current price.'):
        context={**h,'reader':{**h['reader'],'PRICE':why}}
        renewal[why]={name:checks['retry'](f,context,name) for name in
                       ('renewed','spent','no duty','stale','nonbinding','wrong cart','sold')}
    old={str(p):checks['probe']('approval-retry')['run'](f,p) for p in (10,15)}
    assert all(not x['paid'] for x in old.values())
    assert sha256(source.read_bytes()).hexdigest()==pin
    return dict(sha256=pin,panels=out,legacy=old,renewal=renewal,
                failed={k:[r['case'] for r in v if not r['matches']] for k,v in out.items()})


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2]),indent=2,sort_keys=True))
