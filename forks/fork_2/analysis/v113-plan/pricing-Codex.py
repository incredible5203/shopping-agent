"""Trace quote completeness, alias conflicts and sequential repricing independently of the adviser."""
from copy import deepcopy
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
M=runpy.run_path(str(K.parent/'v111-plan/race61/measure-Codex.py'))
def probe(m,mode):
    s=M['shop'](m,'Buy a vial and a gasket. Do not edit my cart.')
    s.items=[m.Item('vial','vials',1,[]),m.Item('gasket','gaskets',2,[])]
    s.roles=dict(cart='change',cart_view='show')
    s.id_key='item_id'
    s.rows={'x1':dict(item_id='x1',price=123),'x2':dict(item_id='x2',price=37)}
    s.cart_at=-1;s.cart_seen_at=1
    held={'x1':1,'x2':2}
    v=dict(lines=[dict(item_id=i,quantity=n)for i,n in held.items()],total=197)
    line=v['lines'][0];r=s.rows['x1']
    if mode=='missing seller':r.pop('price')
    if mode=='mixed':line['price']=123
    if mode=='stale':r['price']=125
    if mode=='new total':r['price']=125;v['total']=199
    if mode=='mapped':s.price_key='listing_cost';r['listing_cost']=r.pop('price')
    if mode=='conflict':r['unit_price']=124
    if mode=='bad line':line.update(price=123,unit_price=125)
    if mode=='bad input':line['price']='ask us'
    if mode=='unknown':v['lines'].append(dict(item_id='z',quantity=1))
    if mode=='zero':r['price']=0;v['total']=74
    if mode=='bool':r['price']=False;v['total']=74
    if mode=='above':v['total']=198
    if mode=='below':v['total']=196
    if mode=='fee':v.update(shipping_fee=7,total=204)
    if mode=='fees missing':v['shipping_fee']=7
    if mode=='paged':v['has_more']=True
    if mode=='closed':v['has_more']=False
    if mode=='currency':r['price']={'amount':123,'unit':'USD'}
    if mode=='reversed':v['lines'].reverse()
    if mode=='extra quantity':line['quantity']=2
    if mode=='other id':line['item_id']='x2'
    s.cart_view=v
    before=deepcopy([s.rows,held,v])
    mapped=s.line_payment('x1',held,False)
    seller=s.transaction_price(r,'')
    quote=s.quote_lines('show',v,held,False,priced=True)
    normal=s.quote_lines('show',v,held,False)
    assert [s.rows,held,v]==before
    return dict(rows=s.rows,raw=v,held=held,key=s.price_key,mapped=mapped,seller=seller,strict=quote,normal=normal)
def main(q,out):
    m=M['load'](q,'selected')
    positive='ordinary/mixed/new total/mapped/zero/fee/closed/reversed'.split('/')
    negative='missing seller/stale/conflict/bad line/bad input/unknown/bool/above/below/fees missing/paged/currency/extra quantity/other id'.split('/')
    result={i:probe(m,i)for i in positive+negative}
    print('positive',[(k,bool(v['strict']))for k,v in result.items()if k in positive])
    print('unexpected',[(k,v['strict'])for k,v in result.items()if k in negative and v['strict']])
    (out/'pricing-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
