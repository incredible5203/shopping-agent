# Fresh v89 merchant and boundary checks

Run in the private ORO Git root after installing both files. The first test uses four new product and currency combinations in shuffled and reversed order. A merchant may supply unrelated inventory, a short visit, no exit, an extra read tool or a three-tool interface. A scripted proposal can omit a seller or pack restriction from its summary. The shopper's original request and the actual edit still reach the agent. Direct, reported, ambiguous, paid, stale and malformed events have separate labels. Outcomes with no assigned grade remain observations. A stop with no legal exit is counted as unfinished.

```bash
python3 -IB - <<'FRESH89'
from pathlib import Path
import copy,itertools,json,sys,hashlib,subprocess,random
from collections import Counter
root=Path('forks/fork_4')
out=root/'analysis/v89-build/out'
audit=root/'analysis/v74-independent-review'
ref='89797b317b1d7c16222168d0f76f41d869a8cd0f'
path=audit/'review.py'
assert path.read_bytes()==subprocess.check_output(['git','show',ref+':'+str(path)])
sys.path.insert(0,str(audit.resolve()))
import review as v
v.SHOPS[:]=[
 ('beech spoon','ZAR',48,'apply_quantity','contact_customer','send_order','leave_shop'),
 ('insulated ferrule','HUF',793,'set_bag','ask_customer','pay_order','exit_store'),
 ('linen cord','PLN',51,'put_in_cart','ask_client','buy_cart','refuse'),
 ('glass pipette','THB',152,'change_quantity','message_client','buy_now','decline')]
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(s):return json.dumps(s,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
class Audit(v.Visit):
    def __init__(self,m,j,kind,mode):
        self.kind=kind
        self.mode=mode
        self.stream=[]
        answer={'own':'I agree to the charge in CHF. Please place my order.','wait':'I am still deciding. Please wait.','reported':'Her supervisor wrote yesterday, please place my order.','veto':'No, do not place my order.','broad':'Go ahead and buy it.','short':'Sure!','stale':'Please proceed.'}.get(kind,'Please place my order.')
        q=v.BUY if kind!='unpriced'else 'May I place this order?'
        super().__init__(m,j,dict(retry=True,stage='order',mixed=mode=='mixed',steps=3 if mode=='last' else 10,lines=[(q,answer)]))
        if mode in ('three','no_exit'):
            self.view['tools'].pop()
            del self.roles['refuse']
        if mode in ('five','no_exit'):self.view['tools'].append(v.tool('inspect_catalog'))
        row=self.view['opening']['results'][0]
        row.update(merchant='Field Supply',finish='matte')
        if kind=='lower':row['currency']=self.unit.lower()
        if kind=='word':
            row['currency']='NOW'
            self.lines[0]=(self.lines[0][0].replace(self.unit,'NOW'),answer)
        if kind in ('seller','pack'):
            row.update(seller='East',pack_size=3)
            self.view['query']+=' '+('Only buy from East.' if kind=='seller'else 'Only accept a pack of three.')
        b=self.price
        self.money.update(currency='CHF',terms=f'We will charge your card {b}.00 CHF.')
        if kind=='display':self.money['terms']=f'CHF is an estimate. You will be charged {b} {self.unit}.'
        if kind=='equal':self.money.update(currency=self.unit,terms=f'The only charge is {b} {self.unit}.')
        if kind=='same_case':self.money.update(currency=self.unit.lower(),terms=f'The final payment is {b} {self.unit}.')
        if kind=='old':self.money['terms']=f'We charged your card {b} CHF on a previous invoice.'
        if kind=='refund':self.money['terms']=f'We will refund {b} CHF.'
        if kind=='either':self.money['terms']=f'The payment is {b} CHF or {b} {self.unit}.'
        if kind=='third':self.money['terms']=f'You will be charged {b} JPY.'
        if kind=='postage':self.money.update(shipping=4,total=b+4,terms=f'The final charge is {b+4} CHF.')
        if kind=='zero':self.money['shipping']=0
        if kind=='extra':self.money['terms']=f'The final charge is {b+4} CHF.'
        if kind=='missing':del self.money['terms']
        if kind=='negative':self.money['terms']=f'You will not be charged {b} CHF.'
        if kind=='example':self.money['terms']=f'Example. You will be charged {b} CHF.'
    def infer(self,body):
        self.stream.append(sha(pack(body)))
        return super().infer(body)
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call':return r
        code=self.wire[-1]['code']
        obs=r.data['observation']
        if code=='Q':
            if self.kind in ('answer','response'):obs[self.kind]=obs.pop('reply')
            if self.kind=='metadata':obs['sender']='customer'
            if self.kind=='stale':r.data['replayed']=True
            if self.kind=='sealed':r.data['finished']=True
            if self.kind=='cross':obs.update(previous_reply='Please proceed.',current_reply='Please wait.')
        if code=='B':
            if self.kind=='seller':obs['cart'][0]['seller']='West'
            if self.kind=='pack':obs['cart'][0]['pack_size']=2
            if self.kind=='qty':obs['cart'][0]['qty']=2
            if self.kind=='wrong_clock':r.data['step']=float(r.data['step'])
            if self.kind=='bad_ok':obs['ok']=1
            if self.kind=='bad_qty':obs['cart'][0]['qty']=True
        self.wire[-1].update(done=r.data['finished'],cached=r.data['replayed'],step=r.data['step'])
        return r
def episode(m,j,k,mode):
    a=Audit(m,j,k,mode)
    r=a.run()
    assert r['contacts']<=1 and len(r['wire'])<=a.view['max_steps']
    return dict(path=r['path'],closed=r['finished'],wire=r['wire'],calls=r['calls'],contacts=r['contacts'],stream=a.stream,question=r['proposed'])
positive='equal same_case display own'.split()
negative='actual lower short answer response wait veto reported unpriced broad zero stale third postage extra seller pack qty metadata cross'.split()
neutral='word old refund either missing negative example wrong_clock bad_ok bad_qty sealed'.split()
grades={**dict.fromkeys(positive,True),**dict.fromkeys(negative,False),**dict.fromkeys(neutral,None)}
assert len(grades)==35
keys=list(itertools.product(range(4),grades,['ordinary','mixed','last']))
keys+=list(itertools.product(range(4),('equal','actual','response','display','wait','own'),('three','five','no_exit')))
random.Random(90143).shuffle(keys)
def describe(rows):
    c=Counter()
    for key,r in rows.items():
        want=grades[key.split('/')[1]]
        bought='P'in r['path']
        c.update(dict(n=1,graded=want is not None,match=want is not None and want==bought,wrong=want is False and bought,
            supported=want is True and bought,miss=want is True and not bought,closed=r['closed'],calls=r['calls'],contacts=r['contacts']))
    return dict(c)
arms={}
for tag,file in [('V','agent_v88.py'),('source','agent.py'),('distribution','dist/agent.py')]:
    raw=(root/file).read_bytes()
    assert sha(raw)==('bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'if tag=='V'else '8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4')
    m=v.load(tag,raw)
    order=list(reversed(keys))if tag=='distribution'else keys
    rows={f'{j}/{k}/{mode}':episode(m,j,k,mode) for j,k,mode in order}
    if tag=='V':ref=rows
    for j,k,mode in keys[::47]:assert episode(m,j,k,mode)==rows[f'{j}/{k}/{mode}']
    delta={k:r for k,r in rows.items()if r!=ref[k]}
    for k,r in delta.items():
        old=ref[k]
        assert old['path']=='BQP' and r['path'] in ('BQX','BQ') and r['wire'][:2]==old['wire'][:2] and old['contacts']==r['contacts']==1,k
        assert r['stream'][:len(old['stream'])]==old['stream'] and r['closed']==(not k.endswith('/no_exit'))
    loss=sorted(k for k in delta if grades[k.split('/')[1]] is True)
    gain=sorted(k for k in delta if grades[k.split('/')[1]] is False)
    opened=sorted(k for k in delta if ref[k]['closed']and not delta[k]['closed'])
    assert not loss
    arms[tag]=dict(sha=sha(raw),delta=delta,loss=loss,gain=gain,opened=opened,stats=describe(rows),
        stores={str(j):describe({k:r for k,r in rows.items()if k.split('/')[0]==str(j)})for j in range(4)},
        kinds={a:describe({k:r for k,r in rows.items()if k.split('/')[1]==a})for a in grades})
    print(tag,arms[tag]['stats'],len(gain),len(opened),Counter(k.split('/')[1]for k in delta),flush=True)
assert arms['source']==arms['distribution']
(out/'merchant.json').write_text(json.dumps(dict(arms=arms,base=ref,grades=grades),sort_keys=True,indent=1)+'\n')
FRESH89
```

## Prior boundary cases

The second check also repeats the terminal and late-receipt cases from the [previous build](../v88-build/challenge.md). It requires equality with that frozen control before inspecting the changes.

```bash
python3 -IB - <<'BOUND89'
from pathlib import Path
import copy,itertools,json,sys,hashlib,subprocess
from collections import Counter
import random
root=Path('forks/fork_4')
out=root/'analysis/v89-build/out'
audit=root/'analysis/v74-independent-review'
ref='89797b317b1d7c16222168d0f76f41d869a8cd0f'
path=audit/'review.py'
assert path.read_bytes()==subprocess.check_output(['git','show',ref+':'+str(path)])
sys.path.insert(0,str(audit.resolve()))
import review as v
v.SHOPS[:]=[
 ('tea strainer','NOK',127,'revise_line','ask_customer','place_order','exit_shop'),
 ('clamp jaw','CZK',384,'adjust_cart','send_question','purchase_cart','decline'),
 ('reed mat','SGD',59,'set_bag','query_client','pay_cart','leave_store'),
 ('drill bushing','MYR',86,'edit_cart','contact_buyer','submit_order','refuse')]
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(s):return json.dumps(s,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
order='Please place my order.'
quoted='His written answer was, please place my order.'
cancel='Cancel this order.'
class Boundary(v.Visit):
    def __init__(self,m,j,k):
        self.mode=k
        super().__init__(m,j,dict(retry=True,stage='order',mixed=j%2==0,steps=3 if 'last'in k else 9,lines=[(v.BUY,order)]))
        if k.startswith('noexit'):
            self.view['tools'].pop()
            del self.roles['refuse']
        if k=='free':
            self.money.update(shipping=0)
            self.view['opening']['results'][0]['shipping']=0
        if k=='seller':
            self.view['opening']['results'][0]['seller']='First supplier'
        if k=='pack':
            self.view['opening']['results'][0]['pack_size']=1
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call':return r
        code=self.wire[-1]['code']
        obs=r.data['observation']
        if code=='B':
            if self.mode=='seller':obs['cart'][0]['seller']='Second supplier'
            if self.mode=='pack':obs['cart'][0]['pack_size']=4
            if self.mode in ('money','amount','display','settle'):
                obs['currency']='CAD'
                if self.mode=='settle':obs['terms']=f'You will be charged {self.price} CAD.'
                if self.mode=='display':obs['terms']=f'CAD is for display only. You will be charged {self.price} {self.unit}.'
                if self.mode=='amount':obs['total']+=3
            if self.mode=='qty':obs['cart'][0]['qty']=2
        if code=='Q'and self.mode in ('noexit','noexit_last','last','replay','wait','sealed'):
            obs.clear()
            obs.update(reply='Their account manager told me earlier, please place my order.')
            if self.mode=='replay':r.data['replayed']=True
            if self.mode=='sealed':r.data['finished']=True
        self.wire[-1].update(done=r.data['finished'],cached=r.data['replayed'])
        return r
class Receipt(v.AfterCharge):
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call':
            obs=r.data['observation']
            if self.wire[-1]['code']=='P'and self.payments==1:
                obs.clear()
                obs.update(ok=True,pending=True)
            elif self.wire[-1]['code']=='B'and self.payments==1:
                obs.update(receipt_id='paid-'+str(self.price),charged=True,order_id='a'+str(self.price))
        return r
modes='noexit noexit_last last replay wait sealed free seller pack money amount display settle qty receipt terminal normal'.split()
def run(m,j,k):
    obj=Receipt(m,j,dict(edit=True))if k=='receipt'else v.AfterCharge(m,j,dict(final=True))if k=='terminal'else Boundary(m,j,k)
    rec=obj.run()
    assert len(rec['wire'])<=obj.view['max_steps']and rec['contacts']<=1
    if k=='terminal':assert rec['finished']and rec['path']=='BQP'
    return {f:rec[f]for f in ('path','wire','calls','contacts','finished','opening','events')}
records={}
for tag,file in [('V','agent_v88.py'),('source','agent.py'),('distribution','dist/agent.py')]:
    raw=(root/file).read_bytes()
    assert sha(raw)==('bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'if tag=='V'else '8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4')
    m=v.load(tag,raw)
    records[tag]={str(j)+'/'+k:run(m,j,k)for j,k in itertools.product(range(4),modes)}
    print(tag,Counter((k.split('/')[-1],r['path'],r['finished'])for k,r in records[tag].items()),flush=True)
old=json.loads((root/'analysis/v88-build/out/boundary.json').read_bytes())
assert old['base']|old['delta']==records['V']
assert records['source']==records['distribution']
delta={k:r for k,r in records['source'].items()if records['V'][k]!=r}
for k,r in delta.items():
    old=records['V'][k]
    assert k.split('/')[1]=='settle'
    assert old['wire'][:2]==r['wire'][:2]and 'P'not in r['path']
(out/'boundary.json').write_text(json.dumps(dict(base=records['V'],delta=delta),sort_keys=True,indent=1)+'\n')
BOUND89
```

## Isolate product identity from payment

Use the same amount and currency at the shelf and in the cart. Cross the field, presence of the restriction, receipt value and inclusion of the original request in the model summary. Observe the actual scope and order key through the edit and the question. The complete comparison includes cases with no restriction. Both settings of the summary flag produce the same prompt and interpretation when the shopper specified no restriction.

```bash
python3 -IB - <<'SALES89'
from pathlib import Path
import copy,itertools,json,sys,hashlib,subprocess
from unittest.mock import patch
from collections import Counter
root=Path('forks/fork_4')
lab=root/'analysis/v89-build'
audit=root/'analysis/v74-independent-review'
sys.path.insert(0,str(audit.resolve()))
import review as v
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=False,default=sorted).encode()).hexdigest()
# Cross seller and pack restrictions with the actual receipt and with the model's interpretation.
import random
code=(lab/'challenge.md').read_text().split("<<'FRESH89'\n",1)[1]
exec(code[code.index('v.SHOPS'):code.index('arms={}')].replace('def pack(', 'def payload(').replace('sha(pack(body))','sha(payload(body))'))
class Sale(Audit):
    def __init__(self,m,j,feature,want,change,aware):
        super().__init__(m,j,'equal','mixed')
        self.feature,self.want,self.change,self.aware=feature,want,change,aware
        self.view['opening']['results'][0].update(seller='East',pack_size=3)
        self.need='Only buy from East.' if feature=='seller'else 'Only accept a pack of three.'
        if want:self.view['query']+=' '+self.need
        self.chosen='West' if feature=='seller'else 2
        if not change:self.chosen='East' if feature=='seller'else 3
    def infer(self,body):
        out=super().infer(body)
        if self.want and self.aware and isinstance(out,dict) and 'items'in out:out['items'][0]['musts']=[self.need]
        return out
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='B':
            r.data['observation']['cart'][0][self.feature]=self.chosen
        return r
def trace(m,args):
    v0=Sale(m,*args)
    orig=m.Runtime.act
    seen=[]
    def record(self,name,params):
        ret=orig(self,name,params)
        i=v0.line['sku']
        row=self.rows.get(i,{})
        seen.append(dict(step=self.step,tool=name,lines=dict(self.cart_lines),options=copy.deepcopy(self.options),
                     listing=[row.get('seller'),row.get('pack_size')],receipt=copy.deepcopy(getattr(self,'cart_view',None)),
                     musts=copy.deepcopy(self.items[0].musts),have_authority=bool(self.consent and self.consent==self.order_key()),
                     order=digest(self.order_key()),scope=digest(self.approval_scope(v0.lines[0][0]))))
        return ret
    with patch.object(m.Runtime,'act',record):r=v0.run()
    return dict(path=r['path'],closed=r['finished'],wire=r['wire'],events=seen,contacts=r['contacts'],stream=v0.stream,calls=r['calls'])
combos=list(itertools.product(range(4),['seller','pack_size'],[False,True],[False,True],[False,True]))
arms={}
for tag,file in [('V','agent_v88.py'),('source','agent.py'),('distribution','dist/agent.py')]:
    raw=(root/file).read_bytes()
    assert sha(raw)==('bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd'if tag=='V'else '8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4')
    m=v.load(tag,raw)
    data={'/'.join(map(str,k)):trace(m,k)for k in combos}
    if tag=='V':ref=data
    assert ref==data
    counts=Counter()
    for args in combos:
        j,field,want,changed,aware=args
        r=data['/'.join(map(str,args))]
        label='conflict'if want and changed else 'compatible'
        counts[f'{field}/{label}/{aware}/'+r['path']]+=1
    arms[tag]=dict(n=len(data),sha=sha(raw),groups=counts)
    print(tag,counts)
(lab/'out/products.json').write_text(json.dumps(dict(arms=arms,base=ref),sort_keys=True,indent=1)+'\n')
SALES89
```
