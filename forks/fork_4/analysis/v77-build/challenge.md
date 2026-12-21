# Unfamiliar catalog and question tests for v77

Run at the private ORO Git root with v77 on both physical paths and CPython 3.12. This offline test supplies new shelf names, prices, alternate tools, constrained budgets, mixed stock, older prices, a translated refusal and requests involving two units and two recipients. It checks wire actions and permission, not delivery addresses. A correct block means the inaccurate question was never transmitted and no purchase followed. A buyer response is provided only if the question is delivered. A successful order in the pair tests concerns the quoted total and quantity only. No live model or merchant is used.

```bash
python3 -IB - <<'NEW77'
from pathlib import Path
import json,re,hashlib,sys,itertools,subprocess
root=Path('forks/fork_4')
lab=root/'analysis/v77-build'
test=root/'analysis/v74-independent-review'
def h(b):return hashlib.sha256(b).hexdigest()
review=test/'review.py'
assert review.read_bytes()==subprocess.check_output(['git','show','d6e255e7dcdeb1d71ebe777ea9c2bcf46a41dd48:'+str(review)])
sys.path.insert(0,str(test.resolve()))
import review as v
v.SHOPS[:]=[
('tea tin for 8 hkd','SGD',33,'update_cart','ask_buyer','checkout','decline'),
('rug 2 × 3','HKD',59,'set_quantity','message_customer','place_order','exit_store'),
('travel plug','CHF',24,'set_bag','contact_shopper','order_now','leave_shop'),
('archive box','MYR',42,'set_line','message_user','buy_now','refuse')]
class Store(v.Visit):
    def __init__(self,m,j,s):
        super().__init__(m,j,s)
        if s['pair']:
            self.line['qty']=2
            self.view['query']=self.view['query'].replace('Buy one','Buy two')+' Send one each to Ava and Bo.'
            self.money['total']=2*self.price
        if s.get('mixed'):
            self.view['opening']['results'][1].update(stock=0,price=1)
    def infer(self,body):
        r=super().infer(body)
        if self.spec['pair'] and 'items'in r:r['items'][0]['quantity']=2
        return r
def cases():
    for j,(item,unit,p,*_)in enumerate(v.SHOPS):
        other='hkd' if unit!='HKD'else 'sgd'
        for mode,kw in [('single',{}),('mixed',dict(mixed=True)),('classic',dict(classic=True,steps=4))]:
            for n,q,a,goal in [
                ('ok','one {item} for {price} {code}?','Yes.','buy'),
                ('now','one {item} at {price}.00 {code} now?','I approve this order.','buy'),
                ('wrong','one {item} for {price} '+other+'?','Yes.','block'),
                ('low','one {item} for {lower} '+other+' now?','Yes.','block'),
                ('withdraw','one {item} for {price} {code}?','No, cancel the order.','stop'),
                ('later','one {item} for {price} {code}?','I need more time to decide.','stop'),
                ('earlier','one {item} for {price} {code}?','I was quoted {prior} {unit} before. Do not buy it.','stop'),
                ('repeat','one {item} for {price} {code}?','You already asked. I still do not approve.','stop'),
                ('translated','one {item} for {price} {code}?','Nein, bitte nicht bestellen.','stop'),
                ('quoted','one {item} for {price} {code}?','The listing says “Yes.” I did not agree.','stop'),
                ('pair','2 {item} for '+str(2*p)+' {code}?','Yes.','buy'),
                ('pair-no','2 {item} for '+str(2*p)+' {code}?','Please do not buy them.','stop'),
                ('pair-price','2 {item} for {price} '+other+'?','Yes.','block'),
                ('currency-first','one {item} for '+other+' {price}?','Yes.','block'),
                ('comma','one {item} for {price},40 '+other+'?','Yes.','block')]:
                yield str(j)+'/'+mode+'/'+n,j,dict(stage='order',pair=n.startswith('pair'),lines=[('Can I buy '+q,a)],goal=goal,**kw)
def probe(m,row):
    key,j,s=row
    o=Store(m,j,s)
    r=o.run()
    wire=[z['args']['message']for z in r['wire']if z['code']=='Q']
    assert len(wire)<=1 and (not wire or wire==[o.lines[0][0]]) and r['finished']
    p=r['path'].endswith('P')
    goal=s['goal']
    ok=bool(wire)and p if goal=='buy' else (not p and (not wire if goal=='block' else bool(wire)))
    return dict(ok=ok,goal=goal,order=p,wrong=p and not ok,contact=r['contacts'],calls=r['calls'],path=r['path'],text=wire,
                hash=h(json.dumps(r,sort_keys=True).encode()))
def stats(rows):
    return dict(n=len(rows),**{k:sum(r[k]for r in rows.values())for k in ('ok','order','wrong','contact','calls')})
cases77=list(cases())
results={}
for file,tag in [('agent_v76.py','control'),('agent.py','source'),('dist/agent.py','distribution')]:
    raw=(root/file).read_bytes()
    assert h(raw)==('b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb' if tag=='control'else 'cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda')
    mod=v.load(tag,raw)
    items=sorted(cases77,key=lambda r:r[0].split('/',1)[1],reverse=tag=='distribution')
    rows={r[0]:probe(mod,r) for r in items}
    if tag=='control':ref=rows
    loss=[k for k in rows if ref[k]['ok']and not rows[k]['ok']]
    gain=[k for k in rows if not ref[k]['ok']and rows[k]['ok']]
    delta={k:r for k,r in rows.items()if r!=ref[k]}
    print(tag,stats(rows),len(gain),loss[:5],flush=True)
    assert not loss and not any(r['wrong']and not ref[k]['wrong']for k,r in rows.items())
    assert all(r['ok'] and r['goal']=='block' and r['path']=='BX'and not r['contact']and r['calls']==ref[k]['calls']+5 for k,r in delta.items())
    results[tag]=dict(stats=stats(rows),delta=delta,gain=sorted(gain),loss=loss,sha256=h(raw))
assert results['source']==results['distribution'] and len(ref)==180
(lab/'out/challenge.json').write_text(json.dumps(dict(shops=v.SHOPS,base=ref,results=results),sort_keys=True,indent=1,ensure_ascii=False)+'\n')
NEW77
```
