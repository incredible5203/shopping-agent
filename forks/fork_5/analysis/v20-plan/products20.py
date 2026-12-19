"""Reproduce the two-product brief, basket and dispatch checks offline."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'v19')]
from core20 import SOURCE,ex,sha,read,save,normalize,space,Counter,deepcopy
import read10

def patch(code,arm='both'):
    """Build an isolated proposal or ablation without touching the working tree."""
    protect=arm=='safe'
    if protect:arm='both'
    assert arm in ('v19','wide','split','match','strict','both')
    if arm=='v19':return code
    def edit(old,new):
        nonlocal code
        assert code.count(old)==1,old
        code=code.replace(old,new)
    anchor='        for old, item in enumerate(self.items, 1):'
    if arm=='wide':
        edit('m for m in merged if item.shelf.strip()', 'm for m in merged if m.name == item.name and item.shelf.strip()')
        return code
    init='        self.weighed: set[tuple[int, str]] = set()'
    if init not in code:init='        self.weighed = set()'
    edit(init,init+'\n        self.named_pair = False')
    setup=r'''        if len(self.items) == 2:
            a,b = self.items
            if (a.shelf and a.shelf == b.shelf and not a.musts and not b.musts
                    and a.name.casefold() != b.name.casefold()
                    and all(re.fullmatch(r'[A-Za-z][A-Za-z -]{1,39}', x.name) for x in (a,b))):
                def piece(x):
                    count = r'(?:a|an|one|1)' if x.qty == 1 else str(x.qty)
                    return count + ' ' + re.escape(x.name)
                def pair(x,y):
                    return piece(x) + r' (?:and|plus) ' + piece(y)
                pattern = (r'(?:please )?(?:buy|order|get|purchase|i need) (?:' + pair(a,b) + '|' + pair(b,a)
                           + r')(?:\. my total budget is \d+(?:\.\d+)? [a-z]{3})?[.!]?')
                self.named_pair = bool(re.fullmatch(pattern,' '.join(self.request.split()),re.I))
'''
    if arm in ('split','both','strict'):
        setup+='            if self.named_pair:\n                return {1:1,2:2}\n'
    edit(anchor,setup+anchor)
    if arm in ('match','both','strict'):
        point='        if len(self.items) == 1 and any(not self.late_match(i,self.items[0]) for i in bag):'
        edit(point,'''        if self.named_pair:
            if len(self.items) != 2 or len(bag) != 2:
                return 'incomplete named order'
            for item in self.items:
                def exact(i):
                    name = item.name.casefold()
                    seen = False
                    for row in (self.rows.get(i) or {},self.full.get(i) or {}):
                        if self.unreliable_cart(row):
                            return False
                        for layer in (row,_fact_block(row) or {}):
                            for k,v in layer.items():
                                label = _words(k)
                                if label in ('title','name','product name','product type','item type'):
                                    if not isinstance(v,str) or v.casefold() != name:
                                        return False
                                    seen = True
                    return seen
                if item.told or not any(exact(i) and count == item.qty for i,count in bag.items()):
                    return 'unverified named item'
'''+point)
    if arm in ('both','match'):
        anchor='                def exact(i):\n                    name = item.name.casefold()'
        edit(anchor,'''                if self.items[0].qty != self.items[1].qty:
                    if any(str(self.rows[i].get('title')).casefold() == item.name.casefold() and n != item.qty for i,n in bag.items()):
                        return 'misassigned count'
                    continue
'''+anchor)
    if protect:
        edit('            if self.named_pair:\n                return {1:1,2:2}', '''            if self.named_pair:
                if a.qty == b.qty:
                    self.recheck_due = True
                return {1:1,2:2}''')
        anchor="                return 'incomplete named order'\n"
        edit(anchor,anchor+'''            if self.items[0].qty == self.items[1].qty and (
                    total is None or any(prices.get(i) is None for i in bag)
                    or abs(sum(prices[i]*n for i,n in bag.items())-total) > 1e-8):
                return 'unverified named total'
''')
    return code

FAMILIES = {
    'table':('cup','saucer','kitchenware','crockery'),
    'parts':('USB hub','HDMI cable','accessories','leads'),
    'clothing':('hat','scarf','winterwear','scarves'),
    'tools':('drill','level','tools','levels'),
}

def schedules():
    for family in FAMILIES:
        for group in ('shared','mixed'):
            for case in ('both','one','double','swap','unequal','fused'):
                yield family,group,case
    for group in ('shared','mixed'):
        for case in ('named','opposite','exact','contradiction','alias','reverse','no-price','stale',
                     'low-stock','dear','over','conflicting','disputed','alternative','qualified','qualified-two',
                     'typed','missing','disguised','changed','extra-service','pending','negative','many',
                     'many-wrong','unrelated','different','qualifier','clash','out-of-stock'):
            yield 'table',group,case

class Shop(read10.Order):
    """The driver fixes edit proposals, never the miner's actual dispatch."""
    def __init__(self,a,family,group,case):
        super().__init__(a,'gap',16,'ordinary')
        first,second,shelf,other = FAMILIES[family]
        other = other if group=='mixed' else shelf
        n = 2 if case in ('many','many-wrong') else 1
        m = 2 if case in ('swap','unequal','fused','qualified-two','many','many-wrong') else 1
        style = 'named' if case in ('named','opposite') else 'exact' if case in ('exact','contradiction') else 'plain'
        required = [(first,shelf,n,'black'),(second,other,m,'white')]
        rows = self.view['opening']['results']
        self.brief.update(process=[],messages=0,budget=30,items=[])
        for row,(name,owner,qty,color) in zip(rows,required):
            row.update(title=name,category=owner,price=5,stock=8,attributes=dict(shade=color))
            self.brief['items'].append(dict(name=name,shelf=owner,quantity=qty,
                                            musts=['shade: '+color] if style!='plain' else []))
        text = f'Buy {n} {first} and {m} {second}.'
        if style=='named':
            text=f'Buy {n} black {first} and {m} white {second}.'
        if style=='exact':
            text=' '.join(f'Get {q} item from category "{owner}" with "shade" exactly "{color}".'
                          for _,owner,q,color in required)
        if case in ('opposite','contradiction'):rows[-1]['attributes']['shade']='magenta'
        if case=='alias':text='Please order a cup plus a saucer.'
        if case=='reverse':text='Get one saucer and one cup.'
        if case=='negative':text='Do not buy the saucer. Buy one cup only.'
        if case=='alternative':text='Buy one cup or one saucer. I need only one of them.'
        if case=='extra-service':text+=' Delivery must be free.'
        if case=='no-price':rows[1].pop('price')
        if case=='stale':rows[1]['stale']=True
        if case=='out-of-stock':rows[1]['stock']=0
        if case=='low-stock':rows[1]['stock']=0
        if case=='dear':rows[1]['price']=27
        if case=='over':rows[1]['price']=25
        if case=='disputed':rows[1]['attributes']['item_type']='lamp'
        if case=='conflicting':rows[1]['product_name']='lamp'
        if case in ('qualified','qualified-two'):rows[1]['title']='Porcelain saucer'
        if case=='typed':rows[1].pop('title');rows[1]['attributes']['item_type']='saucer'
        if case=='missing':rows[1].pop('title')
        if case=='disguised':rows[1]['title']='saucer cover'
        if case=='different':rows[1]['title']='teaspoon'
        if case=='qualifier':rows[1]['title']='saucer';rows[1]['attributes']['item_type']='saucer'
        if case=='clash':rows[1]['title']='cup'
        if case=='unrelated':rows[1]['title']='cup tray';rows[1]['attributes']['item_type']='saucer'
        if case=='changed':rows[1]['category']='appliances'
        self.view['query']=text+' My total budget is 30 GBP.'
        self.case20=case
        self.catalog={r['sku']:r for r in rows}
        self.expected={rows[0]['sku']:n,rows[1]['sku']:m}
        proposals=[(0,n),(1,m)]
        if case in ('one','alternative','negative'):proposals=[(0,n)]
        if case in ('alternative','negative'):self.expected={rows[0]['sku']:n}
        if case in ('double','fused','many-wrong'):proposals=[(0,n+m)]
        if case=='swap':proposals=[(0,m),(1,n)]
        if case=='low-stock':
            rows[1]['stock']=1
            proposals=[(0,n),(1,2)]
        self.plan=[dict(sku=rows[i]['sku'],units=q) for i,q in proposals]
        self.valid = case in ('both','unequal','named','exact','alias','reverse','over','qualified','qualified-two',
                              'typed','many','qualifier','alternative','negative','no-price')

    def route(self,path,body):
        if path=='/environment/call':return self.env(body)
        res=super().route(path,body)
        if body.get('tools'):
            if self.edits<len(self.plan):return read10.d.call('insert',self.plan[self.edits])
            return read10.d.call('submit_order',{})
        return res

    def env(self,body):
        action=body['action']
        if action['name']=='submit_order' and self.case20=='pending':
            assert not self.outcomes and body['step']==len(self.actions)+1<=16
            self.actions.append(deepcopy(action))
            self.outcomes.append('pay')
            obs={'status':'pending'}
            self.received.append(obs)
            return read10.d.p.result(dict(step=body['step'],finished=False,observation=obs))
        if action['name'] not in ('insert','cart_contents'):return super().env(body)
        assert body['step']==len(self.actions)+1<=16
        self.actions.append(deepcopy(action))
        if action['name']=='insert':
            args=action['args']
            assert args==self.plan[self.edits]
            self.actual[args['sku']]=args['units']
            self.edits+=1
        lines=[dict(sku=i,units=q,price=self.catalog[i].get('price',5)) for i,q in self.actual.items()]
        observation=dict(cart=lines,total=sum(r['units']*r['price'] for r in lines))
        self.received.append(deepcopy(observation))
        return read10.d.p.result(dict(step=body['step'],finished=False,observation=observation))

def one(a,family,group,case):
    obj=Shop(a,family,group,case)
    ev=[]
    def watch(f,event,value):
        if event!='return' or f.f_code.co_filename!='<plan>':return
        fn=f.f_code.co_name
        if fn in ('merge_twins','basket_issue','field_issue'):
            q=f.f_locals['self']
            row=dict(method=fn,result=value,
                     items=[[i.name,i.shelf,i.qty,list(i.musts)] for i in q.items],
                     terms=[[k,v] for k,v in sorted(q.field_terms.items())])
            if row not in ev:ev.append(row)
    pre=sys.getprofile()
    try:
        sys.setprofile(watch)
        res=read10.w.run(a,'product',factory=lambda *_:obj)
    finally:sys.setprofile(pre)
    assert res['steps']<=16 and not res['unknown'] and res['paid']<=48855
    assert len(res['terminal'])<=1 and not res['contacts']
    attempted='pay' in res['terminal']
    if case=='pending':
        verdict='pending' if attempted and not res['end'] else 'held' if not attempted else 'wrong'
    elif case in ('extra-service','missing','unrelated','changed','conflicting','disputed','stale'):
        verdict='unverified' if attempted else 'held'
    elif attempted:verdict='correct' if obj.valid and obj.actual==obj.expected else 'wrong'
    else:verdict='miss' if obj.valid else 'held'
    return dict(result=verdict,evidence=ev,cart=obj.actual,expected=obj.expected,
                **{k:res[k] for k in ('input','outcome','requests','models','paid','steps','actions','terminal','end')})

def run(code):
    a=ex.load(code)
    return normalize({'/'.join(args):one(a,*args) for args in schedules()})

def metrics(old,rows):
    """Use actual terminal attempts. Keep uncertain outcomes and misses separate."""
    from itertools import zip_longest
    assert old.keys()==rows.keys()
    detail={}
    first={}
    for k,row in rows.items():
        before=old[k]
        assert row['input']==before['input']
        idx=next((i for i,(l,r) in enumerate(zip_longest(before['models'],row['models']),1) if l!=r),0)
        if idx:first[k]=idx
        if before['result']!=row['result']:
            detail[k]=[before['result'],row['result']]
    return normalize(dict(count=len(rows),outcomes=Counter(r['result'] for r in rows.values()),
          by_group={c:Counter(v['result'] for k,v in rows.items() if k.split('/')[1]==c) for c in ('mixed','shared')},
          new_correct=[k for k,(x,y) in detail.items() if y=='correct'],
          lost_correct=[k for k,(x,y) in detail.items() if x=='correct'],
          new_risk=[k for k,(x,y) in detail.items() if y in ('wrong','unverified')],
          stopped_wrong=[k for k,(x,y) in detail.items() if x=='wrong' and y=='held'],
          changed=detail,changed_actions=[k for k,r in rows.items() if old[k]['actions']!=r['actions']],
          first_request=first,steps=sum(v['steps'] for v in rows.values()),requests=sum(v['requests'] for v in rows.values()),
          debit=sum(v['paid'] for v in rows.values()),peak_debit=max(v['paid'] for v in rows.values()),
          peak_steps=max(v['steps'] for v in rows.values()),unpaid=sum(bool(v['cart']) and v['outcome']!='pay' for v in rows.values())))

def report():
    from core20 import encode
    data={}
    examples={}
    for key in ('v19','wide','split','match','strict','both'):
        code=SOURCE.decode() if key=='v19' else patch(space()[0],key)
        rows=run(code)
        if key=='v19':old=rows
        stats=metrics(old,rows)
        stats.update(bytes=len(code.encode()),sha256=sha(code.encode()),digest=sha(encode(rows).encode()))
        data[key]=stats
        print(key,stats['bytes'],stats['outcomes'],stats['lost_correct'],len(stats['new_risk']),flush=True)
        for label in ('shared/both','shared/one','shared/double','shared/swap','shared/qualified-two','shared/alternative',
                      'shared/exact','mixed/exact','mixed/opposite','mixed/named','shared/contradiction','shared/pending'):
            row=rows['table/'+label]
            examples.setdefault(label,{})[key]={k:row[k] for k in ('evidence','actions','result','end','terminal')}
    assert data['both']['count']==108 and not data['both']['lost_correct'] and not data['both']['new_risk']
    assert data['both']['by_group']['mixed']==data['v19']['by_group']['mixed']
    assert 'table/shared/double' in data['split']['new_risk']
    assert 'table/shared/qualified-two' in data['strict']['lost_correct']
    assert 'table/shared/alternative' in data['wide']['lost_correct']
    return normalize(dict(arms=data,examples=examples))

class Hold(Shop):
    def __init__(self,a,case):
        super().__init__(a,'table','shared','both')
        self.label=case
        self.view['query']='Buy one cup and one saucer. My total budget is 10 GBP.'
        self.brief.update(budget=10)
        first,second=self.view['opening']['results']
        if case=='budget':self.view['query']=self.view['query'].replace('10 GBP','9 GBP')
        if case=='quota':self.view['query']=self.view['query'].replace('10 GBP','10 EUR')
        if case=='reverse':self.brief['items'].reverse()
        if case=='unknown':second['availability']='unknown'
        if case=='declined':second['available']=False
        if case=='bad-label':second['item_type']='lamp'
        if case=='bad-model':second['attributes']['category']='dresses'
        if case=='stockless':second.pop('stock')
        if case=='zero-stock':second['stock']=0
        if case=='no-read':self.view['tools'].pop();self.brief['roles'].pop('cart_view')
    def env(self,body):
        r=super().env(body)
        if body['action']['name'] not in ('insert','cart_contents'):return r
        obs=r.data['observation']
        if self.label=='changed-count':obs['cart'][0]['units']=2
        if self.label=='fee-pending':
            del obs['total']
            obs['required_fee']='pending'
        if self.label=='subtotal-extra':
            obs['subtotal']=obs.pop('total')
            obs['required_fee']=2
        if self.label=='no-total':
            del obs['total']
            obs['required_fee']=2
        if self.label=='lower':obs['total']=obs['total']-1
        if self.label=='cart-old':obs['stale']=True
        if self.label=='late-item':obs['cart'][0]['title']='fork'
        if self.label=='wrong-money':obs['currency']='EUR'
        if self.label=='undeliverable':obs['cart'][0]['orderable']=False
        if self.label=='reject':obs['ok']=False
        if self.label=='sold-out':obs['cart'][0]['stock']=0
        self.received[-1]=deepcopy(obs)
        return r
HOLDS=('ok','reverse','no-read','budget','quota','unknown','declined','bad-label','bad-model','stockless','zero-stock','changed-count','fee-pending','subtotal-extra','no-total','lower','cart-old','late-item','wrong-money','undeliverable','reject','sold-out')

class Bill(Hold):
    def __init__(self,a,case):
        super().__init__(a,case)
        self.view['opening']['results'][1]['price']=6
        if case=='hard':self.view['tools'][0]['function']['description']='Add a line to the basket. The shop bills the sum of the line unit prices times quantities. Discounts do not apply.'
    def env(self,body):
        r=super().env(body)
        if body['action']['name'] not in ('insert','cart_contents'):return r
        obs=r.data['observation']
        if self.label in ('hard','reduced','unknown-price') and len(obs['cart'])==2:
            obs['total']=10
            if self.label=='reduced':obs['discount']=1
            if self.label=='unknown-price':obs['cart'][1].pop('price')
        self.received[-1]=deepcopy(obs)
        return r

def challenges(code):
    """Late checks after learning the first pair rule. A charge attempt means dispatch, not settlement."""
    a=ex.load(code)
    rows={}
    for case in (*HOLDS,'hard','reduced','unknown-price','over'):
        obj=(Bill if case in ('hard','reduced','unknown-price','over') else Hold)(a,case)
        row=read10.w.run(a,'product',factory=lambda *_:obj)
        assert row['end'] and len(row['terminal'])==1 and row['steps']<=16
        assert not row['contacts'] and not row['unknown'] and row['paid']<=48855
        rows[case]={k:row[k] for k in ('input','actions','requests','observations','models','steps','paid','terminal','outcome')}
    return normalize(rows)

def late_report():
    from core20 import encode
    data={}
    for arm in ('v19','both','safe'):
        code=SOURCE.decode() if arm=='v19' else patch(space()[0],arm)
        results=challenges(code)
        data[arm]=dict(bytes=len(code.encode()),sha256=sha(code.encode()),records=results,
                       paid=[k for k,v in results.items() if v['outcome']=='pay'])
        print(arm,data[arm]['paid'],flush=True)
    assert 'hard' in data['both']['paid'] and 'hard' not in data['v19']['paid']
    assert {'ok','reverse','no-read'}<=set(data['safe']['paid'])
    assert not set(data['safe']['paid'])-{'ok','reverse','no-read','stockless','unknown','bad-model'}
    assert data['safe']['records']['hard']['observations'][-2]['total']==10
    assert sum(r['price']*r['units'] for r in data['safe']['records']['hard']['observations'][-2]['cart'])==11
    old=run(SOURCE.decode())
    code=patch(space()[0],'safe')
    new=run(code)
    stats=metrics(old,new)
    print('safe',stats['outcomes'],stats['lost_correct'],stats['new_risk'],flush=True)
    assert not stats['lost_correct'] and not stats['new_risk']
    stats.update(digest=sha(encode(new).encode()),bytes=len(code.encode()),sha256=sha(code.encode()))
    data['safe']['main']=stats
    return normalize(data)


if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['--record'])
    data=report()
    data['challenge']=late_report()
    if sys.argv[1:]:save('products20.json',data)
    assert read('products20.json')==data
