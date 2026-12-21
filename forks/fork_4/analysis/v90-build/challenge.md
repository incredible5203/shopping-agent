# Independent v90 merchant checks

Run from the private ORO Git root in the environment described in [replay](replay.md). All visits use a deterministic model double. Compare v89 with both files, reverse the physical distribution order and repeat selected cases. Preserve observed requests and argument values before the changed action. A conditional exit and a completed refusal are recorded separately.

## New shops and billing formats

Cross four products with 43 forms of evidence in ordinary, mixed and last-step visits. Then vary the tool set for seven selected forms. Labels are assigned before evaluation. Decimal separators, invalid types, unrecognized units, rebates and uncertain terms include observational cases. No outcome is credited for them.

```bash
python3 -IB - <<'FRESH90'
from pathlib import Path
import copy,itertools,json,sys,hashlib,subprocess,random
from collections import Counter
root=Path('forks/fork_4')
out=root/'analysis/v90-build/out'
audit=root/'analysis/v74-independent-review'
ref='5b81262d90e15301cfe8ff2755083a1619c58cc7'
path=audit/'review.py'
assert path.read_bytes()==subprocess.check_output(['git','show',ref+':'+str(path)])
sys.path.insert(0,str(audit.resolve()))
import review as v
v.SHOPS[:]=[
 ('cork trivet','BRL',72,'set_quantity','contact_customer','buy_now','decline'),
 ('hose union','ILS',124,'update_bag','query_client','place_order','exit_store'),
 ('darning yarn','TWD',325,'apply_item','ask_buyer','buy_cart','leave_shop'),
 ('culture dish','CZK',99,'set_cart','message_buyer','order_cart','decline')]
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(s):return json.dumps(s,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
class Audit(v.Visit):
    def __init__(self,m,j,kind,mode):
        self.kind,self.mode,self.stream=kind,mode,[]
        text={'own':'I agree to the charge in AUD. Please place my order.','wait':'Hold on. Do not order yet.',
          'quote':'My colleague said yesterday, please place my order.','broad':'Go ahead and buy it.',
          'more':'I checked that myself. Please place my order.'}.get(kind,'Please place my order.')
        question=v.BUY if kind!='unpriced' else 'May I place this order?'
        super().__init__(m,j,dict(retry=True,stage='order',mixed=mode=='mixed',steps=3 if mode=='last' else 11,lines=[(question,text)]))
        if mode in ('three','no_exit'):
            self.view['tools'].pop()
            del self.roles['refuse']
        if mode in ('five','no_exit'):self.view['tools'].append(v.tool('inspect_product'))
        row=self.view['opening']['results'][0]
        row.update(merchant='Sundry Market',surface='smooth')
        if kind=='lower':row['currency']=self.unit.lower()
        if kind=='token':
            row['currency']='NOW'
            self.lines[0]=(self.lines[0][0].replace(self.unit,'NOW'),text)
        b=self.price
        cur='AUD'
        t=f'The only charge will be {b+2}.35 AUD.'
        if kind in ('exact','int','float'):t=f'We will charge you {b}.00 AUD.'
        if kind in ('below','low_free'):t=f'You will be charged {b-2}.90 AUD!'
        if kind=='cent':t=f'The final payment is {b}.01 AUD. No alternative currency is available!'
        if kind=='case':t=f'  We WILL charge your card {b+1} aud.  '
        if kind=='token':t=f'The payment is {b+1} AUD.'
        if kind=='equal':cur=self.unit
        if kind in ('equal','display','rebate'):t=f'You will be charged {b} {self.unit}.'
        if kind=='rebate':cur=self.unit;t=f'The charge is {b-1} {self.unit}.'
        if kind=='third':t=f'The charge is {b+2} EUR.'
        if kind=='prior':t=f'Last week you paid {b+1} AUD.'
        if kind=='hold':t=f'This is only a pending hold of {b+1} AUD.'
        if kind=='return':t=f'We will return {b+1} AUD.'
        if kind=='option':t=f'If you choose AUD, we will charge you {b+1} AUD.'
        if kind=='comma':t=f'The only charge will be {b+2},35 AUD.'
        if kind=='negative':t='The charge is -2 AUD.'
        if kind=='nothing':t='We will charge you 0 AUD.'
        if kind=='precision':t=f'The charge is {b}.001 AUD.'
        self.money.update(currency=cur,terms=t)
        if kind in ('int','float','both','low_free','false','null','string','paid_fee','negative_fee','otherkey'):
            self.money['shipping']={'float':0.0,'both':0.0,'false':False,'null':None,'string':'0','paid_fee':2,'negative_fee':-2}.get(kind,0)
        if kind=='otherkey':self.money['handling']=0
        if kind=='paid_fee':self.money['total']+=2
    def infer(self,body):
        self.stream.append(sha(pack(body)))
        return super().infer(body)
    def respond(self,path,body):
        z=super().respond(path,body)
        if path!='/environment/call':return z
        d=z.data
        obs=d['observation']
        if self.wire[-1]['code']=='Q':
            if self.kind in ('response','answer'):obs[self.kind]=obs.pop('reply')
            if self.kind=='metadata':obs['sender']='buyer'
            if self.kind=='stale':d['replayed']=True
            if self.kind=='ended':d['finished']=True
        if self.wire[-1]['code']=='B':
            if self.kind=='bool_qty':obs['cart'][0]['qty']=True
            if self.kind=='two':obs['cart'][0]['qty']=2
            if self.kind=='clock':d['step']=1.0
        self.wire[-1].update(done=d['finished'],cached=d['replayed'],step=d['step'])
        return z
def episode(m,j,k,mode):
    a=Audit(m,j,k,mode)
    r=a.run()
    assert r['contacts']<=1 and len(r['wire'])<=a.view['max_steps']
    return dict(path=r['path'],closed=r['finished'],wire=r['wire'],calls=r['calls'],contacts=r['contacts'],stream=a.stream,question=r['proposed'])
positive='own equal display'.split()
negative='exact int float above below both low_free cent case lower answer response broad more metadata stale unpriced third paid_fee wait quote two'.split()
neutral='token prior hold return option comma negative nothing precision false null string negative_fee otherkey clock bool_qty ended rebate'.split()
grades={**dict.fromkeys(positive,True),**dict.fromkeys(negative,False),**dict.fromkeys(neutral,None)}
keys=list(itertools.product(range(4),grades,['ordinary','mixed','last']))
keys+=list(itertools.product(range(4),('equal','display','own','wait','above','int','low_free'),('three','five','no_exit')))
random.Random(25093).shuffle(keys)
def describe(rows):
    c=Counter()
    for key,r in rows.items():
        want=grades[key.split('/')[1]]
        bought='P'in r['path']
        c.update(dict(n=1,graded=want is not None,match=want is not None and want==bought,wrong=want is False and bought,
            supported=want is True and bought,miss=want is True and not bought,closed=r['closed'],calls=r['calls'],contacts=r['contacts']))
    return dict(c)
arms={}
for tag,file in [('V','agent_v89.py'),('source','agent.py'),('distribution','dist/agent.py')]:
    raw=(root/file).read_bytes()
    assert sha(raw)==('8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4'if tag=='V'else '943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac')
    m=v.load(tag,raw)
    order=list(reversed(keys))if tag=='distribution'else keys
    rows={f'{j}/{k}/{mode}':episode(m,j,k,mode) for j,k,mode in order}
    if tag=='V':ref=rows
    for j,k,mode in keys[::47]:assert episode(m,j,k,mode)==rows[f'{j}/{k}/{mode}']
    delta={k:r for k,r in rows.items()if r!=ref[k]}
    for k,r in delta.items():
        old=ref[k]
        assert k.split('/')[1] in 'int float above below both low_free cent case lower answer response token'.split(),k
        assert r['calls']==old['calls']+(6 if k.endswith('/no_exit')else 3)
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
FRESH90
```

## Earlier payment and completion boundaries

Check the inherited 68 visits, including a late receipt and the absence of an exit. Preserve the existing adverse cases.

```bash
python3 -IB - <<'BOUND90'
from pathlib import Path
import copy,itertools,json,sys,hashlib,subprocess
from collections import Counter
import random
root=Path('forks/fork_4')
out=root/'analysis/v90-build/out'
audit=root/'analysis/v74-independent-review'
ref='5b81262d90e15301cfe8ff2755083a1619c58cc7'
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
for tag,file in [('V','agent_v89.py'),('source','agent.py'),('distribution','dist/agent.py')]:
    raw=(root/file).read_bytes()
    assert sha(raw)==('8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4'if tag=='V'else '943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac')
    m=v.load(tag,raw)
    records[tag]={str(j)+'/'+k:run(m,j,k)for j,k in itertools.product(range(4),modes)}
    print(tag,Counter((k.split('/')[-1],r['path'],r['finished'])for k,r in records[tag].items()),flush=True)
old=json.loads((root/'analysis/v89-build/out/boundary.json').read_bytes())
assert old['base']|old['delta']==records['V']
assert records['source']==records['distribution']
delta={k:r for k,r in records['source'].items()if records['V'][k]!=r}
assert not delta
(out/'boundary.json').write_text(json.dumps(dict(base=records['V'],delta=delta),sort_keys=True,indent=1)+'\n')
BOUND90
```

## Product identity

Hold price and currency fixed. Cross the receipt with the presence of the restriction and the model's retention of that requirement. Reuse the v89 merchants from their original recipe for a direct event comparison.

```bash
python3 -IB - <<'SALES90'
from pathlib import Path
import copy,itertools,json,sys,hashlib,subprocess
from unittest.mock import patch
from collections import Counter
root=Path('forks/fork_4')
lab=root/'analysis/v90-build'
audit=root/'analysis/v74-independent-review'
sys.path.insert(0,str(audit.resolve()))
import review as v
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=False,default=sorted).encode()).hexdigest()
# Cross seller and pack restrictions with the actual receipt and with the model's interpretation.
import random
code=(root/'analysis/v89-build/challenge.md').read_text().split("<<'FRESH89'\n",1)[1]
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
for tag,file in [('V','agent_v89.py'),('source','agent.py'),('distribution','dist/agent.py')]:
    raw=(root/file).read_bytes()
    assert sha(raw)==('8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4'if tag=='V'else '943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac')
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
SALES90
```
