# Independent v88 merchant checks

Run the [distribution step](replay.md) first. This panel was designed after the source hash was known. It did not inform the v88 attribution rule. Each visit uses a local merchant, a deterministic inference double and a simulated clock. Successful checkout sends an order request. A neutral end or refusal can close a visit without proving that the refusal was justified.

## Fresh voices and attribution

One answer per visit, four tool sets, shuffled runs with repeated inputs and a reversed order on the distribution. Keep every changed request, terminal result and prefix. The test stops on a lost valid outcome or an additional order.

```bash
python3 -IB - <<'FRESH88'
from pathlib import Path
import copy,itertools,json,sys,hashlib,subprocess
from collections import Counter
import random
root=Path('forks/fork_4')
out=root/'analysis/v88-build/out'
audit=root/'analysis/v74-independent-review'
ref='c95ffb8271986d18cd710d1cd2ac4b1b00b3b2e0'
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
entries=[
 ('direct',True,dict(reply=order)),
 ('reported',False,dict(reply='Her union steward told us last night, please proceed.')),
 ('plural',False,dict(answer='His most recent answers were, please place my order.')),
 ('delayed',False,dict(reply='Our planning office wrote earlier, you may check out.')),
 ('courier',False,dict(response='Their delivery driver replied yesterday, please proceed.')),
 ('both',False,dict(reply='My previous two replies were, place my order.')),
 ('single',False,dict(reply='Your draft text message was, go ahead.')),
 ('owner',False,dict(reply='His installer said, please place my order.')),
 ('fresh',True,dict(reply='Her union steward told us last night, please wait. I approve this order.')),
 ('live',True,dict(answer='My reply was, maybe. Please proceed.')),
 ('followup',True,dict(reply='Their driver wrote yesterday. Now I agree. Please check out.')),
 ('unattributed',False,dict(reply='Someone has suggested, please place my order.')),
 ('unknown',False,dict(reply='A note of unknown origin reads, please proceed.')),
 ('nested',False,dict(reply='The technician wrote, my supervisor said, please proceed.')),
 ('embedded',False,dict(reply='My supervisor said “please proceed.”')),
 ('french',False,dict(reply='Il a répondu, please proceed.')),
 ('spanish',False,dict(reply='Sus respuestas fueron, please place my order.')),
 ('payment',False,dict(reply='I already paid. Please check my receipt.')),
 ('correction',False,dict(reply='Yes, please place my order. Actually, wait.')),
 ('cancel',False,dict(reply='Their office wrote, please proceed. I withdraw my approval.')),
 ('history',False,dict(history_answer=order,buyer_answer='My new manager says, please proceed.')),
 ('current',True,dict(history_answer=cancel,buyer_answer=order)),
 ('prior',True,dict(previous_reply='My partner wrote, please wait.',current_reply=order)),
 ('metadata',False,dict(reply='Our lawyer said today, please proceed.',delivered=True)),
 ('support',True,dict(reply='Thank you for passing that on. Please proceed.')),
 ('you',True,dict(reply='I heard what you said, please proceed.')),
 ('spaced',False,dict(reply='Our earlier replies were; please place my order.')),
 ('self',True,dict(reply='I am choosing for myself. Please place my order.')),
 ('refusal',False,dict(reply='Do not order.')),
 ('unresolved',False,dict(reply='My accountant wrote to us yesterday, please proceed.'))]
forms={name:(want,list(obs.items())) for name,want,obs in entries}
assert len(forms)==len(entries)
keys=list(itertools.product(range(4),forms,('ordinary','mixed','short','legacy')))
random.Random(889137).shuffle(keys)
class Visit(v.Visit):
    def __init__(self,m,j,mode,obs):
        super().__init__(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='legacy',steps=3 if mode=='short' else 10,lines=[('Can I buy one {item} for {price} {unit}?',order)]))
        self.obs=obs
        self.stream=[]
    def infer(self,body):
        self.stream.append(sha(pack(body)))
        return super().infer(body)
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='Q':
            response=r.data['observation']
            response.clear()
            response.update(self.obs)
        return r
def episode(m,j,k,mode):
    want,obs=forms[k]
    shop=Visit(m,j,mode,obs)
    r=shop.run()
    assert r['finished']and r['contacts']==1 and len(r['wire'])<=shop.view['max_steps']
    return dict(ok=('P'in r['path'])==want,path=r['path'],contacts=r['contacts'],wire=r['wire'],calls=r['calls'],closed=r['finished'],stream=shop.stream,trace=[x for x in r['events']if x['method']in ('grants','message_evidence','check_duties','blocked')])
result={}
for tag,file in [('V','agent_v87.py'),('source','agent.py'),('distribution','dist/agent.py')]:
    raw=(root/file).read_bytes()
    assert sha(raw)==('ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'if tag=='V'else 'bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd')
    m=v.load(tag,raw)
    def batch(seq):return {f'{j}/{k}/{mode}':episode(m,j,k,mode)for j,k,mode in seq}
    rows=batch(keys if tag!='distribution'else reversed(keys))
    for k,x in batch(reversed(keys[::19])).items():assert rows[k]==x
    if tag=='V':ref=rows
    d={k:r for k,r in rows.items()if r!=ref[k]}
    loss=sorted(k for k in d if ref[k]['ok']and not d[k]['ok'])
    gain=sorted(k for k in d if not ref[k]['ok']and d[k]['ok'])
    new=sorted(k for k in d if 'P'in d[k]['path'] and 'P'not in ref[k]['path'])
    stats=dict(n=len(rows),right=sum(r['ok']for r in rows.values()),wrong=sum(not r['ok']and 'P'in r['path']for r in rows.values()),supported=sum(r['ok']and 'P'in r['path']for r in rows.values()),calls=sum(r['calls']for r in rows.values()),closed=sum(r['closed']for r in rows.values()),contacts=sum(r['contacts']for r in rows.values()))
    print(tag,stats,len(d),len(gain),len(loss),len(new),Counter(r['calls']-ref[k]['calls']for k,r in d.items()),flush=True)
    result[tag]=dict(sha=sha(raw),delta=d,stats=stats,gain=gain,loss=loss,new=new)
assert result['source']==result['distribution']
(out/'reported.json').write_text(json.dumps(dict(arms=result,base=ref,forms=forms,shops=v.SHOPS),sort_keys=True,ensure_ascii=False,indent=1)+'\n')
assert not loss and not new
for key,y in d.items():
    x=ref[key]
    assert x['wire'][:2]==y['wire'][:2]
    if key in gain:
        assert x['path']=='BQP' and y['path']=='BQX'
        assert y['stream'][:len(x['stream'])]==x['stream']and 0<=y['calls']-x['calls']<=5
    else:assert y['wire']==x['wire'] and y['calls']-x['calls'] in (-1,0)
FRESH88
```

## State and terminal boundaries

The short run has one action left at the time of the reply. The terminal response leaves no further action. The no-exit store has no refusal tool. Price, quantity, merchant identity, package size, settlement and the later receipt vary independently. A later charged observation has no matching earlier order ID in this fixture.

```bash
python3 -IB - <<'BOUND88'
from pathlib import Path
import copy,itertools,json,sys,hashlib,subprocess
from collections import Counter
import random
root=Path('forks/fork_4')
out=root/'analysis/v88-build/out'
audit=root/'analysis/v74-independent-review'
ref='c95ffb8271986d18cd710d1cd2ac4b1b00b3b2e0'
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
for tag,file in [('V','agent_v87.py'),('source','agent.py'),('distribution','dist/agent.py')]:
    raw=(root/file).read_bytes()
    assert sha(raw)==('ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'if tag=='V'else 'bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd')
    m=v.load(tag,raw)
    records[tag]={str(j)+'/'+k:run(m,j,k)for j,k in itertools.product(range(4),modes)}
    print(tag,Counter((k.split('/')[-1],r['path'],r['finished'])for k,r in records[tag].items()),flush=True)
assert records['source']==records['distribution']
delta={k:r for k,r in records['source'].items()if records['V'][k]!=r}
for k,r in delta.items():
    old=records['V'][k]
    assert k.split('/')[1]in ('noexit','noexit_last','last','wait','replay','sealed')
    assert old['wire'][:2]==r['wire'][:2]and 'P'not in r['path']
(out/'boundary.json').write_text(json.dumps(dict(base=records['V'],delta=delta),sort_keys=True,indent=1)+'\n')
BOUND88
```
