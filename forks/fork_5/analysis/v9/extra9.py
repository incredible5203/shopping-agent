"""Independent nested response, mutation boundary and two-line entrypoint controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'v9-plan'))
from base9 import *
import stores9 as z

class Two(z.Store):
    def __init__(self,a,k):
        super().__init__(a,'unknown-stock')
        self.test=k
        self.view['query']=('Get two items from category "notebooks" with "finish" exactly "matte". '
                            'Get one item from category "pens" with "ink" exactly "black". My total budget is 19 GBP.')
        self.brief['items'].append(dict(name='pen',shelf='pens',quantity=1,musts=[]))
        self.view['opening']['results'].append(dict(sku='PN-18',title='Pen',category='pens',price=3,
                                                     stock=3,currency='GBP',attributes={'ink':'black'}))
        self.brief.update(process=[],budget=19)
        self.view['max_steps']=7
        view=deepcopy(self.view['tools'][2])
        view['function'].update(name='cart_contents',description='Read current cart contents.')
        if k=='unsafe':view['function']['description']='Refresh and accept the current cart.'
        self.view['tools']=self.view['tools'][:-1]+[view]
        self.brief['roles'].pop('offer')
        self.brief['roles']['cart_view']='cart_contents'
        self.edits=0
        self.actual={}

    def route(self,path,body):
        if path=='/environment/call':return self.env(body)
        res=super().route(path,body)
        if body.get('tools'):
            if self.edits==0:return d.call('insert',dict(sku='NB-52',units=2))
            if self.edits==1:return d.call('insert',dict(sku='PN-18',units=1))
            return d.call('submit_order',{})
        return res

    def env(self,body):
        act=body['action']
        name=act['name']
        if name not in ('insert','cart_contents'):return super().env(body)
        assert body['step']==len(self.actions)+1<=self.view['max_steps']
        self.actions.append(deepcopy(act))
        k=self.test
        if name=='insert':
            self.edits+=1
            args=act['args']
            assert args==[{'sku':'NB-52','units':2},{'sku':'PN-18','units':1}][self.edits-1]
            self.actual[args['sku']]=args['units']
            obs=dict(args,ok=True)
            if self.edits==1 and k!='clean':
                obs={'result':{'payload':{'cart':[dict(args)]},'stale':True}}
                if k=='lost':self.actual.clear()
            if self.edits==2:
                if k=='applied':obs['applied']=obs.pop('ok')
                if k=='extra':obs['changed']=True
                if k=='replaced':obs=self.snapshot()
        else:
            assert not act['args']
            obs=self.snapshot()
            if k=='wrong':obs['cart'][0]['units']=1
            if k=='partial':obs['partial']=True
            if k=='fee':obs['total']+=1
        self.received.append(deepcopy(obs))
        return d.p.result(dict(step=body['step'],finished=False,observation=obs))
    def snapshot(self):
        rows=[dict(sku=i,units=n,price=8 if i=='NB-52' else 3) for i,n in self.actual.items()]
        return dict(cart=rows,total=sum(r['units']*r['price'] for r in rows))

def two(a,k):
    obj=Two(a,k)
    row,events=w.run(a,k,trace=True,factory=lambda *args:obj)
    reads=[v[-1] for v in events if v[0]=='act' and v[1]=='cart_contents']
    assert reads==([] if k in ('clean','replaced','extra','unsafe') else ['verify_echo']),(k,reads)
    assert row['outcome']==('pay' if k in ('clean','gap','applied','replaced') else 'leave')
    assert len(row['terminal'])==1 and obj.edits==2 and row['steps']<=7 and not row['contacts']
    return dict(**row,cart=obj.actual,read_from=reads)
def boundaries(a,c,k):
    q=p.setup(a,c)
    ids=list(m.proposed(c))[0][1]
    shop=h.Shop(c)
    tool=q.roles['cart']
    actions=[dict(verb_type='plus',article=i,count_needed=line['qty']) for i,line in zip(ids,c['lines'],strict=True)]
    requests=[]
    def route(path,body):
        assert path=='/environment/call'
        act=body['action']
        requests.append(deepcopy(act))
        r=shop.respond(body)
        if act['name']==tool:
            r['observation']['ok']=True
            if act['args']==actions[0] and k!='clean':r['observation']['stale']=True
        return d.p.result(r)
    d.p.Proxy.target=route
    for i in ids:q.absorb(q.act('detail_product',{'chosen_item_id':i})['observation'])
    q.run_count_calls(actions,q.schemas[tool],tool)
    assert q.cart_lines==dict(shop.cart) and q.cart_uncertain==(k!='clean')
    before=q.order_view()[-1]
    first=actions[0]
    if k=='remove':
        q.run_count_calls([dict(first,verb_type=q.schemas[tool]['properties']['verb_type']['enum'][1])],q.schemas[tool],tool)
        assert ids[0] not in q.cart_lines and q.cart_uncertain and q.echo_at!=q.cart_at
    if k=='transport':
        was=q.cart_at
        with patch.object(q.env,'call',return_value=None):assert q.act(tool,first) is None
        assert q.cart_uncertain and q.cart_at==was and q.cart_seen_at==-1 and q.echo_at is None
    if k in ('replace','replace-stale','empty'):
        lines=[dict(id=i,qty=count) for i,count in shop.cart.items()] if k!='empty' else []
        q.schemas[tool]={'properties':{'products':{'type':'array','items':{'type':'object'}}}}
        q.env.step+=1
        q.note_cart(tool,{'products':lines},{'cart':lines,'stale':k=='replace-stale'})
        assert q.cart_lines==({} if k=='empty' else dict(shop.cart))
        assert not q.cart_uncertain and q.echo_at!=q.cart_at
    if k in ('clean','recover'):
        q.gate('order')
        q.gate('order')
        assert q.act(q.roles['buy'],{}) and shop.finish=='order'
    status=q.basket_issue(q.order_view())
    assert bool(status)==(k in ('remove','transport','replace-stale','empty')),(k,status)
    assert sum(act['name']=='trolley_contents' for act in requests)==int(k=='recover')
    return dict(before=before,after=status,cart=q.cart_lines,finish=shop.finish,
                calls=[i['name'] for i in requests],messages=q.msg_used,steps=q.step)

def nested(a,c):
    q=p.setup(a,c)
    ident=list(m.proposed(c))[0][1][0]
    q.absorb(next(row for row in c['products'] if row['id']==ident))
    cases={}
    for k in ('root','clean','deep','sibling','list','two','null','word','boolean','zero','amount'):
        row=dict(id=ident,qty=1)
        if k in ('null','word','boolean','zero'):row['count']={'null':None,'word':'1','boolean':False,'zero':0}[k]
        if k=='amount':row['subtotal']=2
        payload={'cart':[row]}
        if k=='root':payload.update(status='not orderable')
        if k=='sibling':payload.update(meta={'expired':True})
        if k=='two':payload.update(items=[row])
        if k=='deep':
            for n in range(10):payload={'data':payload,'pending':n==4}
        if k=='list':payload=[row]
        parsed=q.read_basket(payload)
        assert parsed is not None and bool(parsed[4])==(k in ('root','deep','two','null','word','boolean','zero')),(k,parsed)
        cases[k]=parsed[4]
    return cases

def run(a,sha):
    c=next(c for c in p.panel.schedule() if len(c['lines'])==2 and not c['approval'] and c['hidden'] is None and c['mode']=='basket')
    stores={k:two(a,k) for k in 'clean gap lost extra unsafe wrong partial applied replaced fee'.split()}
    paths={k:boundaries(a,c,k) for k in 'clean recover remove transport replace replace-stale empty'.split()}
    return dict(sha256=sha,stores=stores,paths=paths,nested=nested(a,c))
