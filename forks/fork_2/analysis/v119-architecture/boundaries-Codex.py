"""Independent component contracts at the seller and buyer boundaries. Never issues a real call."""
from pathlib import Path
from itertools import product
from collections import Counter
import json,re,runpy,sys
from fractions import Fraction
from decimal import Decimal
from copy import deepcopy
K=Path(__file__).resolve().parent
M=runpy.run_path(str(K.parent/'v111-plan/race61/measure-Codex.py'))
load,shop,put=(M[k]for k in ('load','shop','put'))
I='sku-81'
def card(**kw):
    return dict(item_id=I,title='Blue jug',category='Jugs',price='0.29 USD',in_stock=True,**kw)
def episode(m,text='Buy a jug with material: steel.'):
    s=shop(m,text)
    s.items=[m.Item('jug','Jugs',1,['material: steel'])]
    s.price_key,s.stock_key='price','in_stock'
    return s
def row(group,key,wanted,observed,trial,**why):
    return dict(group=group,key=key,expected=wanted,baseline=observed,trial=trial,trace=why)
def price(m):
    s=episode(m)
    s.absorb(m._restore(card(attributes=dict(material='steel',color='blue'))))
    s.cart_lines={I:1}
    s.cart_at=s.cart_seen_at=1
    for cents,strict,offset in product(range(1,201),(True,False),(-1,0,1)):
        usd=f'{cents//100}.{cents%100:02d}'
        s.cart_view=dict(total=usd+' USD',lines=[dict(item_id=I,quantity=1,price=usd+' USD')])
        limit=cents+offset
        s.spending_limits={('total',m.CENTS):dict(scope='total',unit=m.CENTS,strict=strict,unknown=False,cap=limit)}
        amount,unit=s.payable_amount(s.cart_lines)
        x=s.convert_money(amount,unit,m.CENTS)
        assert unit=='USD'
        reason=s.spending_hold(s.cart_lines,True)
        exact=Decimal(s.cart_view['total'].split()[0])*100
        expected=cents<limit if strict else cents<=limit
        yield row('price',f'{cents}/{strict}/{offset}',expected,not reason,exact<limit if strict else exact<=limit,
                usd=usd,converted=x,cap=limit,strict=strict,reason=reason)
    for code,quote,expected in [
        ('direct',{'total':'0.29 USD'},29),('declared',{'total':'29 US cents'},29),
        ('waived',{'total':'0 USD'},0),('foreign',{'total':'29 EUR'},None),
        ('dual',{'final_total':'0.29 USD','amount_due':'0.30 USD'},None),
        ('empty',{'total':None},None),('fee',{'shipping_fee':'0.01 USD'},30),
        ('optional',{'optional_fee':'0.01 USD'},29)]:
        s.cart_view=dict(lines=[dict(item_id=I,quantity=1,price='0.29 USD')],**quote)
        due=s.payable_amount(s.cart_lines)
        num=s.convert_money(*due,m.CENTS)
        observed=None if num is None else round(num,7)
        # No inferred equivalence of final_total and amount_due outside this stated fixture.
        raw=[Decimal(v.split()[0])*(100 if v.endswith('USD')else 1)if v and v.endswith(('USD','US cents'))else None for k,v in quote.items()if k in ('total','final_total','amount_due')]
        fixed=(raw[0] if len(set(raw))==1 else None) if raw else Decimal(29)+Decimal(quote.get('shipping_fee','0').split()[0])*100
        yield row('quote',code,expected,observed,None if fixed is None else int(fixed),view=s.cart_view,due=due)
def dimensions(m):
    # Independent positive witnesses, negative witnesses and missing/ambiguous evidence.
    cases=[('over 1 kg','1 kg',False),('under 10 V','10 V',False),('at least 1 kg','1000 g',True),
        ('at least 0.5 kg','499 g',False),('at least 5 cm','50 mm',True),('over 1 m','100 cm',False),
        ('at most 1 L','1001 ml',False),('at least 1 L','1000 ml',True),('at least 32 MB','32 Mb',False),
        ('at least 1 GB','1 GiB',True),('at least 1 GiB','1 GB',False),('at least 1 GB','1000 MB',True),
        ('at most 32 GB','16 GB/s',None),('at most 32 GB','16-64 GB',None),('at least 2 kg','2',None),
        ('at least 2 W','2 V',None),('at most 1 L','0.5 kg',None),('under 10 V','9.999 V',True),
        ('at least 32 MB','32 MB',True),('under 1 kg','1000 g',False),('over 0.1 m','100.0001 mm',True),
        ('at most 2 kg','2 kg or 5 kg',None),('at least 1 m','1 m',True),('at least 1 W','1 W',True)]
    labels={'kg':('mass',1000),'g':('mass',1),'V':('voltage',1),'W':('power',1),'cm':('length',10),'mm':('length',1),
        'm':('length',1000),'L':('volume',1000),'ml':('volume',1),'MB':('bits',8000000),'Mb':('bits',1000000),
        'GB':('bits',8000000000),'GiB':('bits',8*2**30)}
    def quantity(text):
        h=re.fullmatch(r'([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]+)',text)
        if h and h[2]in labels:
            family,scale=labels[h[2]]
            return family,Fraction(h[1])*scale
    for k,(cond,value,want)in enumerate(cases):
        s=episode(m)
        s.items[0].musts=['measure: '+cond]
        s.absorb(m._restore(card(attributes={'measure':value,'color':'blue'})))
        holds=s.need_holds(I,'measure: '+cond,True)
        review=s.review_requirement(I,1,'measure: '+cond,{I:1},False)
        op,num,unit=cond.rsplit(' ',2)
        d,x=quantity(num+' '+unit)
        other=quantity(value)
        trial=None
        if other and d==other[0]:
            y=other[1]
            trial={'over':y>x,'under':y<x,'at most':y<=x,'at least':y>=x}[op]
        assert trial==want
        yield row('unit-proof',str(k),want is True,holds,trial is True,want=want,interpreted=trial,need=cond,value=value,
            review=review,near=s.near_states(I,'measure: '+cond),rough=m._near_within(cond,value))
    for a,b,want in [('1 kg','1000 g',True),('1000 kg','1 g',False),('1 kg','999 g',False),('1 V','1 W',False),
        ('1 MB','1 Mb',False),('1 m','100 cm',True),('1 L','1000 ml',True),('1 GiB','1 GB',False)]:
        x,y=m._y(a)[0],m._y(b)[0]
        yield row('link-equality',a+'='+b,want,m._same_amount(x,y),quantity(a)==quantity(b),parsed=[x,y])
def revisions(m):
    v={'material':'steel','color':'blue'}
    entries=[('same',dict(attributes=v),'replace',True),('same_key',dict(attributes=dict(v,material='plastic')),'replace',False),
             ('renamed',dict(facets=dict(v,material='plastic')),'replace',False),
             ('renamed_good',dict(facets=v),'replace',True),('missing',dict(attributes={'color':'blue'}),'replace',None),
             ('partial',dict(attributes={'color':'red'}),'patch',True),('stock_patch',dict(in_stock=False),'patch',True),
             ('flat',dict(material='plastic',color='blue'),'replace',False),('small',dict(attributes={'material':'plastic'}),'replace',False),
             ('alternate',dict(facets={'material':'plastic'}),'patch',False),('unknown',dict(facets={'color':'red'}),'unknown',None),
             ('dual',dict(attributes=v,facets=dict(v,material='plastic')),'replace',None),
             ('shipping',dict(attributes=dict(v,material='plastic'),shipping=dict(material='steel',speed='fast',origin='NY')),'replace',False)]
    for name,change,mode,want in entries:
        s=episode(m)
        first=card(attributes=deepcopy(v))
        s.absorb(m._restore(first))
        before=deepcopy(s.record(I))
        assert s.need_holds(I,'material: steel',True)
        update=card()|deepcopy(change) if mode=='replace'else dict(item_id=I,**deepcopy(change))
        s.absorb(m._restore(update))
        now=s.need_holds(I,'material: steel',True)
        cold=episode(m)
        cold.absorb(m._restore(update))
        fresh=cold.need_holds(I,'material: steel',True)
        # Fixture declares its product namespaces independently of block size.
        fields=[update]+[update[n]for n in ('attributes','facets')if n in update]
        values={b['material']for b in fields if 'material'in b}
        if not values and mode=='patch':values={v['material']}
        candidate=(values=={'steel'})if len(values)==1 and mode!='unknown'else None
        assert candidate==want
        yield row('revision-proof',name,want is True,now,candidate is True,status=want,mode=mode,old=before,
                  current=update,retained=s.record(I),fresh=fresh,review=s.review_requirement(I,1,'material: steel',{I:1},False),
                  available=s.buyable(I),pairs=s.prop_pairs(I,'material',True),seen=s.observed_attrs.get(I),rev=s.rows_rev)
    for order,size in product([True,False],(1,2,3)):
        for actual,other in [('steel','plastic'),('plastic','steel')]:
            s=episode(m)
            blocks=[('attributes',dict(material=actual,color='blue')),('shipping',dict(list(dict(material=other,speed='fast',origin='NY').items())[:size]))]
            if not order:blocks.reverse()
            rec=card(**dict(blocks))
            s.absorb(m._restore(rec))
            yield row('namespace',f'{order}/{size}/{actual}',actual=='steel',s.need_holds(I,'material: steel',True),
                      rec['attributes']['material']=='steel',source=blocks,chosen=m._g(s.record(I)),pairs=s.prop_pairs(I,'material',True))
def items(m):
    for text,part,other,link,want in [
        ('Buy a red camera and a camera case.','color: red','material: glass',True,2),
        ('Buy a camera and a camera case.','color: red','color: blue',True,2),
        ('Buy one camera and another camera.','color: red','finish: matte',False,2),
        ('Buy one camera with color: red and finish: matte.','color: red','finish: matte',False,1),
        ('Buy one camera.','color: red','color: red',False,1),
        ('Buy a red camera and a blue camera.','color: red','color: blue',False,2)]:
        s=shop(m,text)
        brief=dict(items=[dict(name='camera',shelf='Camera gear',musts=[part]),dict(name='camera case'if link else'camera',shelf='Camera gear',musts=[other])],
                   fits=[{'item':2,'with':1}]if link else [])
        def compute(preserve):
            x=shop(m,text)
            if preserve:x.merge_twins=lambda:{1:1,2:2}
            became=x.read_items(deepcopy(brief))
            x.bind_fits(brief,became)
            x.unmix()
            return dict(lines=len(x.items),needs=x.needs_now(),became=list(became.values()),links=x.bound)
        a=compute(False)
        b=compute(bool(brief['fits']or re.search(r'\banother\b',text)))
        yield row('merge',text,want,a['lines'],b['lines'],brief=brief,old_state=a,new_state=b,never_merge=compute(True))
    for request,name,want in [('Buy 3 x jars.','jars',3),('Buy 3 jars.','jars',3),('Buy three jars.','jars',3),
        ('Buy 2 packs of 6 jars.','packs',2),('Buy a 3 L jug.','jug',1),('Buy 2 × jars.','jars',2),('Buy 3x jars.','jars',3),
        ('Buy a set of 4 jars.','set',1),('Buy 2 jars and a lid.','jars',2)]:
        s=shop(m,request)
        s.read_items(dict(items=[dict(name=name,quantity=1)]))
        h=re.match(r'Buy (three|[1-9]\d?) (?:[x×] )?'+re.escape(name)+r'\b',request)
        count=(3 if h[1]=='three'else int(h[1]))if h else s.items[0].qty
        yield row('count',request,want,s.items[0].qty,count,brief_name=name,brief_count=1,written=s.written_quantity(name))
def cart(m):
    for options,op,before in product((['add','remove'],['remove','add']),('add','remove'),(1,3)):
        s=episode(m)
        s.roles={'cart':'Change'}
        s.schemas={'Change':{'properties':{'item_id':dict(type='string'),'quantity':dict(type='integer',minimum=1),'operation':dict(type='string',enum=options)}}}
        s.absorb(m._restore(card(attributes={'material':'steel','color':'blue'})))
        s.cart_lines={I:before}
        args=dict(item_id=I,quantity=1,operation=op)
        target=before+(1 if op=='add'else -1)
        s.note_cart('Change',args,dict(ok=True))
        signed={'add':1,'remove':-1}[args['operation']]*args['quantity']
        yield row('cart-delta',str(options)+'/'+op+'/'+str(before),target,s.cart_lines.get(I,0),max(0,before+signed),args=args,
            enum=options,pending=s.pending_write,held=s.held_cart(),receipt=s.payment_receipt)
def main(q,out):
    allrows={}
    for arm in ['base','joined','explicit_duty_check','joined_explicit_duty','local_explicit_pause']:
        m=load(q,arm)
        rows=[r for fn in (price,dimensions,revisions,items,cart)for r in fn(m)]
        assert len({(r['group'],r['key'])for r in rows})==len(rows)
        if arm=='base':allrows=rows
        else:assert allrows==rows
    counts={}
    for r in allrows:
        c=counts.setdefault(r['group'],Counter())
        a=r['expected']==r['baseline']
        b=r['expected']==r['trial']
        c.update(n=1,baseline=int(a),trial=int(b),gain=int(not a and b),lost=int(a and not b))
    print(counts)
    M2=runpy.run_path(str(K.parent/'v119-plan/conditions-Codex.py'))
    M2['save'](out,'boundaries',dict(rows=allrows),dict(by=counts))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
