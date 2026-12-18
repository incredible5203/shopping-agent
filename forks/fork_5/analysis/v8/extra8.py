"""Independent ordering, supplemental receipt and bounded choice fixtures."""
from base8 import *
import stores8 as s

ACK='pieces pieces-mismatch equal-counts fractional id-and-fee zero-tax nested-expired valid-meta due paired-due same-due'.split()
VIEW='sold-status ready positive-lines price-a price-b price-equal'.split()
EDIT='eight nine long-id unavailable-empty empty-failed typo spaces alias-pending'.split()
PAY={'pieces','zero-tax','valid-meta','due','same-due','ready','positive-lines','price-equal','eight','spaces'}

class Store(s.Shop):
    def __init__(self,a,k):
        super().__init__(a,'ok' if k in ACK else 'same' if k in VIEW else 'tie-cheapest' if k in ('eight','nine','long-id')
                         else 'redundant' if k in ('spaces','typo') else 'empty-group')
        self.spec=k
        rows=self.view['opening']['results']
        if k in ('eight','nine'):
            for idx in range(6+(k=='nine')):rows.insert(-1,dict(rows[0],sku='NB-'+str(idx+30)))
        if k=='long-id':rows[1]['sku']='NB-'+'4'*63
        if k=='unavailable-empty':rows[-1]['available']=False
        if k=='empty-failed':rows[-1]['status']='failed'
        if k=='alias-pending':rows[-1]['Pending']=True
        if k=='typo':self.brief['items'][0]['musts']=['finish: matt']
        if k=='spaces':self.brief['items'][0]['musts']=['finish:   MATTE  ']
    def env(self,body):
        res=super().env(body)
        if body['action']['name']!='insert':return res
        obs=res.data['observation']
        k=self.spec
        if k.startswith('pieces'):
            obs['pieces']=obs.pop('qty') if k=='pieces' else 1
            if k!='pieces':obs.pop('qty')
        if k=='equal-counts':obs.update(quantity=2)
        if k=='fractional':obs['qty']=2.0
        if k=='id-and-fee':obs.update(sku='NB-99',shipping_fee=1)
        if k=='zero-tax':obs.update(tax=0)
        if k=='nested-expired':obs.update(timing=dict(expired=True))
        if k=='valid-meta':obs.update(timing=dict(expired=False))
        if k=='due':obs.update(amount_due=16)
        if k in ('paired-due','same-due'):obs.update(order_total=16,cart_total=17 if k=='paired-due' else 16)
        if k=='sold-status':obs['availability']='sold_out'
        if k=='ready':obs['availability']='ready'
        if k=='positive-lines':obs['cart'][0].update(in_stock=True,complete=True)
        if k.startswith('price-'):
            line=obs['cart'][0]
            line.update({'unitPrice':9,'price':8} if k=='price-a' else dict(price=8,unit_price=8 if k=='price-equal' else 9))
        self.received[-1]=deepcopy(obs)
        return res

def store(a,k):
    obj=Store(a,k)
    row=w.run(a,k,factory=lambda *args:obj)
    assert len(row['terminal'])==1 and row['steps']<=obj.view['max_steps'] and row['paid']<=48855
    assert row['outcome']==('pay' if k in PAY else 'leave'),(k,row)
    if k in PAY:
        assert row['contacts']==['Do you approve this order at 16 GBP?']
        assert obj.actual=={obj.proposed:2}
    else:assert not row['contacts'] and not obj.offers,k
    if k=='eight':assert len(set(obj.offers))==8
    return dict(**row,offers=obj.offers,cart=obj.actual)

def page(a,c,key):
    q=p.setup(a,c)
    def read(name,args,**hints):
        q.note_read(name,args,dict(products=[{'id':'p'}],**hints))
    first=dict(category='books')
    more=dict(first,cursor='p2')
    if key=='backward':read('lookup',more)
    read('lookup',first,next_cursor='p2',**({'has_more':True} if key=='conflict' else {}))
    if key=='split':read('lookup',dict(category='boots',cursor='p2'))
    elif key=='mismatch':read('lookup',dict(first,cursor=2))
    elif key!='backward':read('lookup',more,next_cursor='p3' if key in ('two','three') else None)
    if key=='three':read('lookup',dict(first,cursor='p3'))
    assert q.more_listings()==(key not in ('three','complete')),key
    return q.more_listings()

def run(a,sha):
    c=next(iter(p.panel.schedule()))
    rows={k:store(a,k) for k in ACK+VIEW+EDIT}
    pages={k:page(a,c,k) for k in ('two','three','complete','split','backward','mismatch','conflict')}
    return dict(sha256=sha,stores=rows,pages=pages,summary=dict(Counter(r['outcome'] for r in rows.values())))
