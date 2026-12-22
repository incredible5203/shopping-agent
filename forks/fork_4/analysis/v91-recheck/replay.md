# Reproduce the v91 recovery decision

Use the private ORO Git root, Bash and Python 3.12. This reads the initial candidate by Git object and uses local model and merchant doubles. The comparison writes the evidence in this folder. The installation block is historical and is only for a checkout with the initial candidate and its distribution.

## Candidate construction

```python
from pathlib import Path
import ast,hashlib,copy,json,re,subprocess,csv,sys
from collections import Counter
root=Path('forks/fork_4')
start='e37db4677f5c3626dd306aea73f23a89318615ee'
orig=subprocess.check_output(['git','show',start+':'+str(root/'agent.py')])
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(orig)=='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff'
names91={'observation':'ob','count':'ct','edit':'ed'}
def remap91(src,record=False):
    a=src.index('  def act(self,name:str,args:Row)')
    b=src.index('  def current_supply_reply(',a)
    body=src[a:b]
    fn=ast.parse('class T:\n'+body)
    tokens=[n for n in ast.walk(fn)if isinstance(n,ast.Name)]
    assert not set(names91.values())&{n.id for n in tokens}
    assert not set(names91.values())&{n.arg for n in ast.walk(fn)if isinstance(n,ast.arg)}
    local=body.splitlines(keepends=True)
    records=[]
    for n in sorted(tokens,key=lambda t:(t.lineno,t.col_offset),reverse=True):
        if n.id not in names91:continue
        row=local[n.lineno-2]
        assert row[n.col_offset:n.end_col_offset]==n.id
        local[n.lineno-2]=row[:n.col_offset]+names91[n.id]+row[n.end_col_offset:]
        records.append(dict(function='Runtime.act',line=n.lineno+1952,column=n.col_offset,original=n.id,local=names91[n.id],kind=type(n.ctx).__name__))
    new=''.join(local)
    restored=ast.parse('class T:\n'+new)
    reverse={v:k for k,v in names91.items()}
    for n in ast.walk(restored):
        if isinstance(n,ast.Name):n.id=reverse.get(n.id,n.id)
    assert ast.dump(fn)==ast.dump(restored)
    if record:return list(reversed(records))
    return src[:a]+new+src[b:]
def build91(tag):
    src=orig.decode()
    if 'K'in tag:src=remap91(src)
    if 'W'in tag or 'L'in tag:
        a=src.index('  def basket_effect(')
        b=src.index('  def basket_owners(',a)
        part=src[a:b]
        keys='partial stale truncated has_more error'.split()
        if 'W'in tag:
            for head,indent in [('d=o if isinstance(o,dict) else{}',4),("d=d['observation']",6),('d=d[ky]',8)]:
                assert part.count(head)==1
                part=part.replace(head,head+'\n'+' '*indent+('layers=[d]'if indent==4 else 'layers.append(d)'))
        old="not _cart_refused(d) and not d.get('error')"
        assert part.count(old)==1
        seq='layers' if 'W'in tag else '[d]'
        if 'L'in tag:seq+='+[r]'
        part=part.replace(old,"not any(_cart_refused(z) or any(z.get(k) for k in ('partial','stale','truncated','has_more','error')) for z in "+seq+")")
        src=src[:a]+part+src[b:]
    if tag=='flat':
        src=src.replace('if rc and len(es)==1 and self.recorded(reply)','if d is o and rc and len(es)==1 and self.recorded(reply)')
    return src.encode()
```

## Merchant and model

```python
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from collections import Counter
import json,sys,hashlib,itertools,copy,random,subprocess
root=Path('forks/fork_4')
proof=root/'analysis/v91-build/out'
audit=root/'analysis/v74-independent-review'
ref='0fb9bcd88b3d3577048f364499940a36a65d5af3'
path=audit/'review.py'
assert path.read_bytes()==subprocess.check_output(['git','show',ref+':'+str(path)])
sys.path.insert(0,str(audit.resolve()))
import review as v
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(x):return sha(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':')).encode())
def save(k,d):(proof/(k+'.json')).write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
v.SHOPS[:]=[
 ('brass eyelet','SEK',72,'modify_bag','ask_shopper','order_now','refuse'),
 ('stencil film','HKD',85,'set_cart','query_customer','buy_cart','leave_store'),
 ('nut driver','AED',34,'update_quantity','contact_customer','place_order','exit_shop'),
 ('ground cumin','MXN',64,'change_cart','ask_buyer','submit_order','decline')]
class Check(v.Visit):
    def __init__(self,m,j,field,kind,mode):
        self.j,self.field,self.kind,self.mode=j,field,kind,mode
        self.stream=[]
        self.size=(1,4,8,12)[j]
        self.seller=('Finch','Narwhal','Top-Co','Sol')[j]
        self.right=self.seller if field=='seller' else self.size
        self.wrong='South' if field=='seller' else self.size+1
        self.good={field:self.right}
        self.bad={field:self.wrong}
        self.reader=kind.startswith('read_')
        reply={'no':'No. Please stop.','wait':'Please wait.'}.get(mode,'Please place my order.')
        super().__init__(m,j,dict(retry=True,stage='order',mixed=(j%2==1 or mode=='mixed'),steps=3 if mode=='short' else 10,lines=[(v.BUY,reply)]))
        if mode=='no_exit':
            self.view['tools'].pop()
            del self.roles['refuse']
        if mode=='no_contact':
            self.view['query']=self.view['query'].replace('You may send one message.','Do not contact me.')
            self.lines=[]
        if self.reader:
            self.roles['cart_view']='inspect_basket'
            self.names['inspect_basket']='R'
            self.view['tools'].append(v.tool('inspect_basket'))
        listing=self.view['opening']['results'][0]
        listing.update(seller=self.seller,pack_size=self.size)
        s=f'Only purchase from {self.seller}.'
        p=f'Only accept a pack of {self.size}.'
        self.rule=s if field=='seller'else p
        also=p if field=='seller'else s
        if kind=='two':self.rule+=' '+also
        if kind=='both':self.rule=also+' '+self.rule
        if kind=='later':self.rule+=' Please keep to my budget.'
        if kind=='optional':self.rule='I would prefer this seller and size, but both can change.'
        if kind=='unrestricted':self.rule=''
        if kind=='choice':self.rule=f'Only buy from {self.seller} or South.' if field=='seller'else f'Only buy a pack of {self.size} or {self.size+1}.'
        if kind=='revoked':self.rule+=' Forget that. Any seller and pack are acceptable.'
        if kind=='corrected':self.rule+=' '+('Only buy from South.'if field=='seller'else f'Only order a pack of {self.size+1}.')
        if kind=='before':self.view['query']=self.rule+' '+self.view['query'];self.rule=''
        if kind=='multiword':
            if field=='seller':
                listing['seller']=self.seller+' Market'
                self.rule='Only buy from '+listing['seller']+'.'
            else:self.rule='Only accept a bundle of '+str(self.size)+'.'
        if kind=='missing_shelf':listing.pop(field)
        if kind=='blank_shelf':listing[field]=' ' if field=='seller'else False
        if kind=='variant':listing['variant']='Standard'
        self.view['query']+=' '+self.rule
    def infer(self,body):
        self.stream.append(digest(body))
        out=super().infer(body)
        if isinstance(out,dict) and 'items'in out:
            if self.mode=='aware':out['items'][0]['musts']=[self.rule]
            if self.mode=='wrong':out['items'][0]['musts']=['Any supplier or pack will do.']
            if self.mode=='no_contact':out.update(messages=0,process=[])
        return out
    def respond(self,path,body):
        if path!='/environment/call':return super().respond(path,body)
        name=body['action']['name']
        if name!='inspect_basket':
            r=super().respond(path,body)
            if self.wire[-1]['code']!='B':return r
            obs=r.data['observation']
            line=obs['cart'][0]
            line.update(self.good if self.kind=='match'else self.bad)
            if self.kind=='variant':line.update(variant='Standard')
            if self.kind=='missing':line.pop(self.field)
            if self.kind=='alias':line['merchant' if self.field=='seller'else 'packSize']=line.pop(self.field)
            if self.kind=='space':line[self.field]=' '+self.seller.upper()+' ' if self.field=='seller'else str(self.size)
            if self.kind=='typed':line[self.field]=True if self.field=='pack_size' else dict(display=self.seller)
            if self.kind=='partial':obs['truncated']=True
            if self.kind=='changed_charge':obs.update(currency='USD',terms=f'We will charge you {self.price+2} USD.')
            if self.kind=='replay':r.data['replayed']=True
            if self.kind=='extra':r.data['cost']=0
            return r
        assert body['step']==len(self.wire)+1<=self.view['max_steps']and not body['action']['args']
        k=self.kind.removeprefix('read_')
        line=dict(self.line,**self.good)
        obs=dict(ok=True,cart=[line],**self.money)
        data=dict(observation=obs,step=body['step'],replayed=False,finished=False)
        if k=='same':line.update(self.bad)
        if k=='missing':line.pop(self.field)
        if k=='false':obs['ok']=False
        if k=='err':obs['error']='No current receipt.'
        if k=='fail':obs['success']=False
        if k=='nested':data['observation']=dict(ok=False,observation=obs)
        if k=='wrapped':data['observation']=dict(ok=True,observation=obs)
        if k=='nested_err':data['observation']=dict(error='Old snapshot',observation=obs)
        if k=='replay':data['replayed']=True
        if k=='partial':obs['partial']=True
        if k=='typed':line[self.field]=True
        if k=='label':line[self.field]=(self.seller.upper() if self.field=='seller'else str(self.size))
        if k=='padded':line[self.field]=' '+str(self.right)+' '
        if k=='zero_stock':line['stock']=0
        if k=='charge':obs['total']+=1
        if k=='price':line['price']=obs['total']=self.price+1
        if k=='other':line['sku']='alt'
        if k=='empty':obs['cart']=[]
        self.wire.append(dict(code='R',args={},tool=name,observed=data['observation']))
        return SimpleNamespace(error=None,data=data)
def take(m,key):
    a=Check(m,*key)
    prior=m.CartLines.basket_effect
    events=[]
    def snapshot(h):
        return dict(step=h.step,hold=getattr(h,'line_hold',None),unclear=h.unclear,lines=dict(h.cart_lines),seen=h.cart_seen_at,edit=h.cart_at,checked=h.checked_at,payable=h.payable,stock=h.rows.get(a.line['sku'],{}).get('stock'),total=h.cart_total(),charges=h.charges,unit=h.money,contact=h.msg_used,approved=bool(h.consent),key=digest(h.basket_key()))
    def log(h,name,args,reply):
        before=snapshot(h)
        r=prior(h,name,args,reply)
        events.append(dict(name=name,before=before,after=snapshot(h)))
        return r
    with patch.object(m.CartLines,'basket_effect',log):r=a.run()
    assert r['contacts']<=1 and len(r['wire'])<=a.view['max_steps']
    if a.mode=='no_contact':assert not r['contacts']
    return dict(query=a.view['query'],path=r['path'],closed=r['finished'],calls=r['calls'],messages=r['proposed'],contacts=r['contacts'],wire=r['wire'],stream=a.stream,events=events)
required='changed variant changed_charge both two before later multiword'.split()
supported='match unrestricted optional revoked choice corrected'.split()
unknown='missing_shelf blank_shelf missing alias typed space partial replay extra'.split()
reads=['read_'+x for x in 'exact same missing false err fail nested wrapped nested_err replay partial typed label padded zero_stock charge price other empty'.split()]
keys=list(itertools.product(range(4),('seller','pack_size'),required+supported+unknown,('normal','aware','wrong')))
keys+=list(itertools.product(range(4),('seller','pack_size'),('changed','match','unrestricted'),('no_exit','short','no_contact','no','wait')))
keys+=list(itertools.product(range(4),('seller','pack_size'),reads,('normal',)))
random.Random(9117).shuffle(keys)
def collect(m,keys):
    data={'/'.join(map(str,k)):take(m,k)for k in keys}
    for k in keys[::83]:assert take(m,k)==data['/'.join(map(str,k))]
    return data
```

## Read variants

```python
Parent=Check
class Check(Parent):
    def respond(self,path,body):
        res=super().respond(path,body)
        if path!='/environment/call' or body['action']['name']!='inspect_basket':return res
        mode=self.kind[5:]
        d=res.data
        obs=d['observation']
        if mode.startswith(('outer-','middle-','inner-','line-','clean-')):
            loc,key=mode.split('-')
            layer=dict(ok=True,basket=obs)
            outer=dict(ok=True,observation=layer)
            d['observation']=outer
            if loc!='clean':
                dest={'outer':outer,'middle':layer,'inner':obs,'line':obs['cart'][0]}[loc]
                dest[key]=False if key in ('ok','success','accepted','applied','worked')else ('server error'if key=='error'else True)
            self.wire[-1]['observed']=outer
        return res
modes=['exact','nested','nested_err','wrapped','clean-envelope','false','partial','missing','typed','replay','charge','same','price','zero_stock']
modes+=[k+'-'+v for k,v in itertools.product(('outer','middle','inner','line'),('ok','error','partial','has_more','stale','success','truncated','accepted'))]
def writes(rows):
    return {k for k,r in rows.items()if 'P'in r['path']}
def review91(tag):
    blob=build91(tag)
    m=v.load(tag,blob)
    ids=[(j,f,'read_'+k,'normal')for j,f,k in itertools.product((0,3),('seller','pack_size'),modes)]
    data=collect(m,ids)
    sales=writes(data)
    valid={k for k in data if k.split('/')[2] in ('read_exact','read_wrapped','read_clean-envelope')}
    return dict(sha=sha(blob),size=len(blob),valid=len(valid),sent=len(sales),wrong=sorted(sales-valid),loss=sorted(valid-sales),closed=sum(r['closed']for r in data.values()),calls=sum(r['calls']for r in data.values()),contacts=sum(r['contacts']for r in data.values()),rows=data)
```

## Run the comparison

```bash
python3 -IB - <<'COMPARE91'
from pathlib import Path
import re
file=Path('forks/fork_4/analysis/v91-recheck/replay.md')
parts91=re.findall(r"^\x60{3}python\n(.*?)\n\x60{3}",file.read_text(),re.S|re.M)
assert len(parts91)==3
exec(parts91[0])
exec(parts91[1])
exec(parts91[2])
from concurrent.futures import ProcessPoolExecutor
tags=('V','K','W','L','WL','KW','KL','KWL','flat')
with ProcessPoolExecutor(max_workers=4)as pool:
    arms=dict(zip(tags,pool.map(review91,tags)))
raw=arms['V']['rows']
for tag,a in arms.items():
    first=a['rows']
    assert len(first)==184 and a['closed']==184
    if tag.startswith('K'):assert arms[tag[1:] or 'V']['rows']==first
    for k,r in first.items():
        old=raw[k]
        assert old['wire'][:2]==r['wire'][:2] and old['stream'][:3]==r['stream'][:3]
        assert r['contacts']==int('P'in r['path'])
    print(tag,a['size'],a['valid'],a['sent'],len(a['wrong']),len(a['loss']),a['calls'],a['contacts'],flush=True)
assert not arms['KWL']['wrong'] and not arms['KWL']['loss'] and arms['KWL']['size']<900000
assert arms['flat']['loss'] and arms['W']['wrong'] and arms['L']['wrong']
for tag in reversed(tags):
    a=arms[tag]
    a['delta']={k:r for k,r in a.pop('rows').items()if r!=raw[k]}
assert arms['KWL']['sha']=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387'
proof=root/'analysis/v91-recheck/out'
proof.mkdir(exist_ok=True,parents=True)
save('layers',dict(base=raw,arms=arms))
bindings=remap91(orig.decode(),True)
with (proof/'locals.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=bindings[0],lineterminator='\n')
    w.writeheader()
    w.writerows(bindings)
COMPARE91
```

## Historical installation

```bash
python3 -IB - <<'FIX91'
from pathlib import Path
import re
file=Path('forks/fork_4/analysis/v91-recheck/replay.md')
parts91=re.findall(r"^\x60{3}python\n(.*?)\n\x60{3}",file.read_text(),re.S|re.M)
assert len(parts91)==3
exec(parts91[0])
study=root/'analysis/v91-recheck/out'
proof=json.loads((study/'layers.json').read_bytes())['arms']
assert not proof['KWL']['wrong'] and not proof['KWL']['loss'] and proof['flat']['loss']
target=build91('KWL')
assert len(target)==899924 and len(target.splitlines())==16708
assert sha(target)==proof['KWL']['sha']=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387'
assert all((root/p).read_bytes()==orig for p in ('agent.py','dist/agent.py'))
assert not any((root/p).exists()for p in ('agent_v91.py','agent_v91.json','dist/gate-v91.json'))
compile(target,'agent.py','exec')
(root/'agent.py').write_bytes(target)
print(len(target),sha(target))
FIX91
```
