# Independent visit tests for v91

From the private ORO Git root run the following isolated Bash blocks. The first loads the archived initial bytes twice, in forward and reverse order, to reconstruct the pre-correction measurements. The second runs the accepted source and distribution paths independently. Both use local doubles. No recorded response is replayed after a changed inference request. The [layer study](../v91-recheck/replay.md) supplies the shared visit and correction rules.

## Initial measurements

```bash
python3 -IB - <<'FRESH91'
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
old=(root/'agent_v90.py').read_bytes()
raw=subprocess.check_output(['git','show','e37db4677f5c3626dd306aea73f23a89318615ee:'+str(root/'agent.py')])
assert sha(raw)=='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff'and sha(old)=='943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac'
arms={}
for tag,b in [('V',old),('source',raw),('distribution',raw)]:
    m=v.load(tag,b)
    rows=collect(m,keys if tag!='distribution'else list(reversed(keys)))
    if tag=='V':ref=rows
    counts=Counter()
    for k,r in rows.items():
        j,t,kind,mode=k.split('/')
        p='P' in r['path']
        graded=mode in ('normal','aware','wrong','short','no_exit')and kind in required+supported
        counts.update(dict(n=1,graded=graded,wrong=graded and p and kind in required,miss=graded and not p and kind in supported,supported=graded and p and kind in supported,closed=r['closed'],calls=r['calls'],contacts=r['contacts']))
    d={k:r for k,r in rows.items()if r!=ref[k]}
    changed=sorted(k for k,r in d.items()if any(r[a]!=ref[k][a]for a in ('wire','stream','path','closed','calls','contacts','messages')))
    opened=sorted(k for k,r in d.items()if not r['closed'] and ref[k]['closed'])
    arms[tag]=dict(sha=sha(b),stats=counts,delta=d,changed=changed,opened=opened,paths=Counter(r['path']for r in rows.values()))
    print(tag,counts,len(d),len(changed),len(opened),arms[tag]['paths'],flush=True)
    for k in sorted(required+supported+reads):print(k,Counter(r['path']for x,r in rows.items()if '/'+k+'/'in x),flush=True)
assert arms['source']==arms['distribution']
save('initial',dict(base=ref,arms=arms,required=required,supported=supported,unknown=unknown,reads=reads))
FRESH91
```

## Corrected physical visits and layer checks

```bash
python3 -IB - <<'CONFIRM91'
from pathlib import Path
import subprocess,re,sys
doc=Path('forks/fork_4/analysis/v91-recheck/replay.md')
assert doc.read_bytes()==subprocess.check_output(['git','show','22750fcc0d40c8e5dd112ba2504eca40dff9119c:'+str(doc)])
parts91=re.findall(r"^\x60{3}python\n(.*?)\n\x60{3}",doc.read_text(),re.S|re.M)
exec(parts91[0])
exec(parts91[1])
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()==build91('KWL')
assert sha(raw)=='84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387' and len(raw)==899924
def summarize(records):
    counts=Counter()
    for k,r in records.items():
        j,t,kind,mode=k.split('/')
        p='P' in r['path']
        graded=mode in ('normal','aware','wrong','short','no_exit')and kind in required+supported
        counts.update(dict(n=1,graded=graded,wrong=graded and p and kind in required,miss=graded and not p and kind in supported,supported=graded and p and kind in supported,closed=r['closed'],calls=r['calls'],contacts=r['contacts']))
    return dict(counts)
def episode91(side):
    b=(root/('dist/agent.py' if side=='distribution' else 'agent.py')).read_bytes()
    assert b==raw
    m=v.load(side,b)
    rows=collect(m,keys if side=='source'else list(reversed(keys)))
    init=json.loads((proof/'initial.json').read_bytes())
    ref=init['base']
    initial=ref|init['arms']['source']['delta']
    delta={k:r for k,r in rows.items() if digest(r)!=digest(ref[k])}
    revised={k:r for k,r in rows.items() if digest(r)!=digest(initial[k])}
    assert len(revised)==16
    for k,r in revised.items():
        assert k.split('/')[2] in ('read_nested','read_nested_err')and r['path']=='BRX' and initial[k]['path']=='BRQP'
        assert digest(r['wire'][:2])==digest(initial[k]['wire'][:2]) and r['closed']
    for k,r in delta.items():
        assert digest(r['wire'][0])==digest(ref[k]['wire'][0]) and r['stream'][:3]==ref[k]['stream'][:3]
        assert r['contacts']<=ref[k]['contacts']
    print(side,summarize(rows),len(delta),len(revised),flush=True)
    return dict(stats=summarize(rows),sha=sha(b),delta=delta,revised=sorted(revised),groups={name:summarize({k:r for k,r in rows.items()if k.split('/')[2]==name}) for name in sorted({k.split('/')[2]for k in rows})},stores={j:summarize({k:r for k,r in rows.items()if k.startswith(str(j)+'/')})for j in range(4)},opened=sorted(k for k,r in rows.items()if not r['closed']and ref[k]['closed']),paths=Counter(x['path']for x in rows.values()))
from concurrent.futures import ProcessPoolExecutor
with ProcessPoolExecutor(max_workers=2)as pool:
    left,right=pool.map(episode91,('source','distribution'))
assert left==right
save('challenge',left)
exec(parts91[2])
trial=json.loads((root/'analysis/v91-recheck/out/layers.json').read_bytes())
expected=trial['base']|trial['arms']['KWL']['delta']
layer={}
for label,path in [('source',root/'agent.py'),('distribution',root/'dist/agent.py')]:
    prog=path.read_bytes()
    assert prog==raw
    m=v.load(label,prog)
    cases=[(j,f,'read_'+k,'normal')for j,f,k in itertools.product((0,3),('seller','pack_size'),modes)]
    data=collect(m,cases if label=='source'else list(reversed(cases)))
    assert digest(data)==digest(expected)
    layer[label]=dict(rows=len(data),digest=digest(data),sha=sha(prog))
save('layer-check',layer)
print(layer)
CONFIRM91
```
