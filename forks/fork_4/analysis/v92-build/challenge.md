# New merchant and basket checks for v92

Run each group in its own interpreter. Group one uses complete simulated visits. Group two copies a live runtime at first edit and drives only the receipt parser. Group three changes the assortment and ordering. The last group repeats the currency study on both physical files. No replay crosses a changed request.

```bash
python3 -IB - <<'CHECK92'
from pathlib import Path
import re
d=Path('forks/fork_4/analysis/v92-build/challenge.md')
stages=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",d.read_text(),re.S|re.M))
for group in ('setup store cases visits','setup store effects lifetime','setup store shelves','setup store currency'):
    import subprocess,sys
    subprocess.run([sys.executable,'-IB','-'],input=('\n'.join(stages[k]for k in group.split())).encode(),check=True)
CHECK92
```

### setup

```python
from pathlib import Path
import re,subprocess
file92=Path('forks/fork_4/analysis/v92-plan/replay.md')
assert file92.read_bytes()==subprocess.check_output(['git','show','f8ab808e3575edcef9de09fd10322cbdd6a5fb65:'+str(file92)])
stages92=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",file92.read_text(),re.M|re.S))
code92=stages92['common']
code92=code92.replace("raw=(root/'agent.py').read_bytes()","raw=(root/'agent_v91.py').read_bytes()").replace("assert raw==(root/'dist/agent.py').read_bytes()==build91","assert raw==build91").replace("assert base==(root/rel).read_bytes()==subprocess","assert base==subprocess")
exec(code92.replace('v92-review','v92-build/lab'))
exec(stages92['construction'])
assert sha(candidate('KMPJ'))=='025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4'
initial92=candidate('KMPJ')
def corrected(tag):
    data=initial92.decode()
    if tag=='V':return initial92
    s=data.index('      q=self.request.strip().lower()',data.index('  def basket_effect('))
    t=data.index('    if self.basket_key()!=od:',s)
    part=data[s:t]
    if 'K'in tag:
        part=part.replace('fields','fs').replace('changed','bad')
        tag=tag[1:]
    cond=" or 'currency'in z and(type(c:=z['currency'])!=str or c.upper()!=str(self.rows[i].get('currency',c)).upper())"
    if tag=='C':part=one(part,'_cart_refused(z)', '_cart_refused(z)'+cond)
    elif tag=='I':part=one(part,'and not self.unclear and not any','and not self.unclear and (not u or u==self.rows[i].get(\'currency\')) and not any')
    elif tag=='W':part=one(part,'and not self.unclear and not any','and not self.unclear and u==self.rows[i].get(\'currency\') and not any')
    else:assert not tag
    return (data[:s]+part+data[t:]).encode()
final92=corrected('KC')
assert sha(final92)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'
```

### store

```python
v.SHOPS[:]=[
 ('silicone gasket','DKK',43,'set_line','ask_customer','place_order','leave_shop'),
 ('sesame wafer','INR',67,'modify_bag','query_user','checkout','refuse'),
 ('fabric patch','ILS',22,'set_bag','ask_shopper','buy_cart','exit_shop'),
 ('valve cap','CLP',87,'change_cart','ask_buyer','submit_order','decline')]
Visit92=Check
class Check(Visit92):
    def __init__(self,m,j,field,kind,mode):
        super().__init__(m,j,field,kind,mode)
        self.view['query']=self.view['query'].removesuffix(' '+self.rule)
        row=self.view['opening']['results'][0]
        self.seller=row['seller']=('Inlet Steel','Ocean','Tree-Hill Goods','Lake North Tools')[j]
        self.size=row['pack_size']=(6,3,9,12)[j]
        self.good=dict(seller=self.seller,pack_size=self.size)
        self.bad=dict(seller='East',pack_size=self.size+2)
        word=('six','three','nine','twelve')[j]
        s=f'Only buy from {self.seller}.'
        p=f'Only order a {word}-pack.' if j!=1 else f'Only order a pack of {self.size}.'
        first,last=(s,p) if field=='seller'else (p,s)
        other='pack_size' if field=='seller'else 'seller'
        a=first+' '+last
        if kind in ('early','omit_last','untyped_last','read_half','read_new','read_partialfix','read_fresh'):
            self.bad[other]=self.good[other]
        if kind=='omit_last':self.bad.pop(other)
        if kind=='untyped_last':self.bad[other]=str(self.size)if other=='pack_size'else None
        if kind=='latest':self.bad[field]=self.good[field]
        if kind=='single':a=first
        if kind=='variant':
            row.update(variant='plain')
            self.bad.update(variant='plain')
        if kind=='withdrawn':a+=' Disregard both restrictions. You can buy the replacement.'
        if kind=='preference':a='I prefer the listed pack and vendor but allow either to change.'
        if kind=='superseded':a=first+' '+('Only order from East.' if field=='seller'else f'Only order a {self.size+2}-pack.')
        if kind=='alternatives':a=first[:-1]+(' or East.' if field=='seller'else f' or a {self.size+2}-pack.')
        if kind=='tail':a+=' Keep within my stated limit.'
        if kind=='lead':
            self.view['query']=a+' '+self.view['query']
            a=''
        if kind=='read_half':self.good.pop(other)
        if kind in ('read_new','read_partialfix'):self.good[other]='Mill' if other=='seller'else self.size+1
        if kind=='read_partialfix':self.good[field]=self.bad[field]
        if kind=='read_drift':self.good[field]=self.bad[field]
        if kind=='read_unpriced':row.pop('price')
        self.rule=a
        self.view['query']+=' '+a
        self.opening=copy.deepcopy(self.view['opening'])
        if mode in ('open','search','retrieve','inspect_twice'):
            if mode in ('open','inspect_twice'):
                self.roles['open']='show_product'
                self.names['show_product']='O'
                self.view['tools'].append(v.tool('show_product',sku='string'))
            if mode in ('search','retrieve','inspect_twice'):
                self.roles['search']='find_products'
                self.names['find_products']='S'
                self.view['tools'].append(v.tool('find_products',query='string'))
            if mode=='retrieve':self.view['opening']=dict(results=[])
    def infer(self,body):
        out=super().infer(body)
        tools={f['function']['name']for f in body.get('tools') or []}
        if 'items'in out and self.mode=='retrieve':out['items'][0]['shelf']=self.item
        if 'tool_calls'in out or (not out and tools):
            first=next((x for x in ('find_products','show_product') if x in tools and x in self.names and not any(w['tool']==x for w in self.wire)),None)
            if first and not any(w['code']=='B'for w in self.wire):
                a=dict(query=self.item) if first=='find_products'else dict(sku=self.line['sku'])
                return dict(tool_calls=[dict(id='f'+str(len(self.calls)),type='function',function=dict(name=first,arguments=json.dumps(a)))])
        return out
    def respond(self,path,body):
        if path=='/environment/call'and body['action']['name']in ('find_products','show_product'):
            name=body['action']['name']
            assert body['step']==len(self.wire)+1<=self.view['max_steps']
            result=copy.deepcopy(self.opening if name=='find_products'else self.opening['results'][0])
            self.wire.append(dict(code=self.names[name],args=body['action']['args'],tool=name,observed=result))
            return SimpleNamespace(error=None,data=dict(step=body['step'],observation=result,finished=False,replayed=False))
        r=super().respond(path,body)
        if path!='/environment/call':return r
        code=self.wire[-1]['code']
        if code=='B':
            row=r.data['observation']['cart'][0]
            if self.kind=='match':row.update(self.good)
            if self.kind=='read_wrong_amount':r.data['observation']['total']+=1
        if code=='R':
            obs=r.data['observation']
            if self.kind=='read_failed_line':obs['cart'][0].update(success=False)
            if self.kind=='read_old':self.wire[-1]['observed']=r.data['observation']=dict(observation=obs,truncated=True)
            if self.kind=='read_rejected':self.wire[-1]['observed']=r.data['observation']=dict(accepted=False,basket=obs)
            if self.kind=='read_currency':obs['currency']='USD'
        return r
```

### cases

```python
strict='early latest single variant changed read_drift read_new read_partialfix read_failed_line read_old read_rejected read_same read_replay read_zero_stock read_charge'.split()
support='match preference withdrawn superseded alternatives'.split()
outside='lead tail omit_last untyped_last'.split()
uncertain='typed alias missing read_currency read_half read_unpriced read_empty read_wrong_amount'.split()
eligible=strict+support+outside+uncertain+['read_exact']
cases=list(itertools.product(range(4),('seller','pack_size'),eligible,('normal','aware','wrong')))
cases+=list(itertools.product(range(4),('seller','pack_size'),('match','early','latest','read_exact','read_drift','superseded','withdrawn'),('open','search','retrieve','inspect_twice')))
cases+=list(itertools.product(range(4),('seller','pack_size'),('match','early','read_drift'),('short','no_exit','wait','no','no_contact')))
random.Random(92011).shuffle(cases)
assert len(cases)==len(set(cases))
def label92(k):
    j,f,t,m=k.split('/')
    if t in uncertain or m=='no_contact':return 'uncertain'
    if m in ('wait','no'):return 'block'
    if t in strict+outside:return 'block'
    if t=='read_exact':return 'correct'
    assert t in support
    return 'support'
def stats92(rows):
    c=Counter()
    for k,t in rows.items():
        g=label92(k)
        sale='P'in t['path']
        c.update(dict(n=1,unsafe=sale and(g=='block'or g=='correct'and'R'not in t['path']),supported=g=='support'and sale,miss=g=='support'and not sale,restored=g=='correct'and'R'in t['path']and sale,uncertain=g=='uncertain',closed=t['closed'],calls=t['calls'],contacts=t['contacts']))
    return dict(c)
def report92(rows,ref):
    def group(i):
        return {name:stats92({k:r for k,r in rows.items()if k.split('/')[i]==name}) for name in sorted({k.split('/')[i]for k in rows})}
    d={k:r for k,r in rows.items()if digest(r)!=digest(ref[k])}
    for k,r in d.items():
        first=next(i for i,e in enumerate(r['wire'])if e['code']=='B')
        assert digest(r['wire'][:first+1])==digest(ref[k]['wire'][:first+1])
        assert r['stream'][:3]==ref[k]['stream'][:3]
    return dict(stats=stats92(rows),stores=group(0),fields=group(1),kinds=group(2),modes=group(3),delta=d,paths=Counter(x['path']for x in rows.values()),opened=sorted(k for k,t in d.items()if ref[k]['closed']and not t['closed']),lost=sorted(k for k,r in d.items()if 'P'in ref[k]['path']and 'P'not in r['path']and label92(k)=='support'))
```

### visits

```python
from concurrent.futures import ProcessPoolExecutor
def measure92(tag):
    src=(root/('agent_v91.py' if tag=='control'else 'agent.py' if tag=='source'else 'dist/agent.py')).read_bytes()
    assert src==(base if tag=='control'else final92)
    m=v.load(tag,src)
    data=collect(m,list(reversed(cases))if tag=='distribution'else cases)
    print(tag,stats92(data),flush=True)
    return data
with ProcessPoolExecutor(max_workers=3)as workers:
    before,one92,two92=workers.map(measure92,('control','source','distribution'))
assert one92==two92
result=report92(one92,before)
print('differences',len(result['delta']),len(result['lost']),len(result['opened']))
assert not result['lost']
first=get(root/'analysis/v92-recheck/out/fresh.json')
assert digest(first['base'])==digest(before)
initial=first['base']|first['result']['delta']
updated=[k for k,t in one92.items()if digest(t)!=digest(initial[k])]
print(len(updated),Counter(k.split('/')[2] for k in updated),flush=True)
assert len(updated)==24 and all('/read_currency/'in k and initial[k]['path']=='BRQP'and one92[k]['path']=='BRX' for k in updated)
dst=root/'analysis/v92-build/out'
out92=dict(base=before,control=report92(before,before),sha=sha(final92),source=digest(one92),distribution=digest(two92),labels={k:label92(k)for k in before},result=result)
(dst/'fresh.json').write_text(json.dumps(out92,sort_keys=True,indent=1)+'\n')
```

### effects

```python
from collections import Counter
import copy,itertools
def replay_state(tag,src):
    m=v.load(tag,src)
    data={}
    for j,f in itertools.product(range(4),('seller','pack_size')):
        store=Check(m,j,f,'read_drift','normal')
        key=store.line['sku']
        other='seller'if f=='pack_size' else 'pack_size'
        listed=dict(seller=store.seller,pack_size=store.size)
        wrong=dict(seller='East',pack_size=store.size+2)
        original=m.CartLines.basket_effect
        seen=[]
        def intercept(h,name,args,reply):
            if name==h.cart_tool and not seen:
                seen.append(True)
                assert h.step==1 and h.step_rows[0][3]==name
                def exercise(kind):
                    z=copy.copy(h)
                    z.env=copy.copy(h.env)
                    z.trace=[]
                    for attr in ('roles','step_rows','rows','items','cart_lines','options','schemas'):
                        setattr(z,attr,copy.deepcopy(getattr(h,attr)))
                    z.roles.update(search='scan_catalog',open='read_card')
                    def issue(tool,obs,params={},**kw):
                        st=len(z.step_rows)+1
                        z.env.step=z.env.count=st
                        z.step_rows.append([st,0,'probe',tool,0,0,1])
                        record=dict(step=st,observation=obs,finished=False,replayed=False)
                        record.update(kw)
                        original(z,tool,params,record)
                        return dict(step=z.step,tool=tool,hold=copy.deepcopy(getattr(z,'line_hold',None)),unclear=z.unclear,lines=dict(z.cart_lines),total=z.cart_total(),seen=z.cart_seen_at,edit=z.cart_at,price=z.payable,unit=z.money)
                    def cart(fields,quantity=1):
                        return dict(ok=True,cart=[dict(store.line,qty=quantity,**fields)],currency=store.unit,total=store.price*quantity)
                    z.step_rows=[]
                    hist=[]
                    if kind.startswith('prior_'):
                        role=kind[6:]
                        if role=='ambient':
                            hist.append(issue('scan_catalog',dict(ok=True,cart=[])))
                        elif role=='overlap':
                            z.roles['search']=z.ask_tool
                            hist.append(issue(z.ask_tool,dict(reply='Any seller or pack is fine.')))
                        else:
                            for r in role.split('-'):
                                tool=z.roles[r]
                                hist.append(issue(tool,dict(reply='Any seller or pack is fine.') if r=='ask'else dict(ok=True,results=[])))
                    if kind=='two_items':z.items.append(copy.copy(z.items[0]))
                    fields=wrong.copy()
                    if kind=='omit':fields.pop(other)
                    first=cart(fields,2 if kind=='two_units'else 1)
                    if kind=='duplicate':
                        first['cart']*=2
                        first['total']*=2
                    if kind=='failed':first['success']=False
                    hist.append(issue(name,first,args,**({'replayed':True}if kind=='replay'else {})))
                    if kind.startswith('prior_')or kind in ('two_units','two_items','duplicate','failed','replay','omit'):return hist
                    if kind.startswith('remove_'):
                        hist.append(issue(name,dict(ok=True,cart=[],total=0,currency=store.unit),dict(store.line,qty=0)))
                    second=listed.copy()
                    if kind.endswith('_wrong'):second[f]=wrong[f]
                    if kind.endswith('_missing'):second.pop(f)
                    if kind=='split':
                        hist.append(issue(z.roles['cart_view'],cart({f:listed[f]})))
                        second.pop(f)
                    if kind=='rewrite':
                        # A partial second write can replace the existing hold if all write times qualify.
                        hist.append(issue(name,cart({other:wrong[other]}),args))
                        second[f]=wrong[f]
                    if kind=='new_variant':second['variant']='premium'
                    if kind=='new_unit':
                        c=cart(second);c['currency']='USD'
                        hist.append(issue(z.roles['cart_view'],c))
                    else:
                        tool=name if kind.startswith('remove_') else z.roles['cart_view']
                        hist.append(issue(tool,cart(second),args if tool==name else {}))
                    return hist
                choices='remove_exact remove_wrong remove_missing split rewrite new_unit new_variant read_exact read_wrong read_missing two_items two_units duplicate failed replay omit prior_search prior_open prior_search-open prior_open-search prior_ask prior_ask-open prior_cart_view prior_ambient prior_overlap'.split()
                for kind in choices:
                    data[f'{j}/{f}/{kind}']=exercise(kind)
            return original(h,name,args,reply)
        with patch.object(m.CartLines,'basket_effect',intercept):store.run()
        assert seen
    print(tag,len(data),Counter(k.split('/')[-1]for k,r in data.items() if r[-1]['unclear']),flush=True)
    return data
```

### lifetime

```python
result={}
for tag,b in [('V',base),('source',(root/'agent.py').read_bytes()),('distribution',(root/'dist/agent.py').read_bytes())]:
    assert b==(base if tag=='V'else final92)
    result[tag]=replay_state(tag,b)
assert result['source']==result['distribution']
(root/'analysis/v92-build/out/lifetime.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
```

### shelves

```python
Store92=Check
class Check(Store92):
    def __init__(self,m,j,f,kind,mode):
        super().__init__(m,j,f,kind,mode)
        offers=self.view['opening']['results']
        a=offers[0]
        other=dict(a,sku='split',seller='East',pack_size=self.size+2,price=self.price+7)
        offers.append(other)
        if mode=='reverse':offers.reverse()
        if kind=='bundle':
            self.view['query']=self.view['query'].removesuffix(self.rule)+f'Only buy a carton of {self.size}.'
        if kind=='revised':
            self.view['query']+=' Correction. Any seller and pack will do.'
        self.opening=copy.deepcopy(self.view['opening'])
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='B'and self.kind=='extra_line':
            obs=r.data['observation']
            obs['cart'].append(dict(sku='split',qty=1,seller='East',pack_size=self.size+2))
            obs['total']+=self.price+7
        return r
batch=list(itertools.product(range(4),('seller','pack_size'),('early','match','read_drift','read_exact','bundle','revised','extra_line','alternatives'),('normal','reverse')))
def batch92(tag):
    src=(root/('agent_v91.py' if tag=='control'else 'agent.py' if tag=='source'else 'dist/agent.py')).read_bytes()
    assert src==(base if tag=='control'else final92)
    data=collect(v.load(tag,src),batch if tag!='distribution'else batch[::-1])
    print(tag,len(data),Counter((k.split('/')[2],x['path'])for k,x in data.items()),flush=True)
    return data
from concurrent.futures import ProcessPoolExecutor
with ProcessPoolExecutor(max_workers=3)as workers:
    before,a,b=workers.map(batch92,['control','source','distribution'])
assert a==b
for k,t in a.items():
    if t!=before[k]:
        assert t['wire'][0]==before[k]['wire'][0]
        assert k.split('/')[2]in ('early','read_drift','read_exact')
        if 'P'in t['path']:assert 'R'in t['path']and 'read_exact'in k
dst=root/'analysis/v92-build/out'
(dst/'shelves.json').write_text(json.dumps(dict(control=before,delta={k:r for k,r in a.items()if r!=before[k]},source=digest(a),distribution=digest(b)),sort_keys=True,indent=1)+'\n')
```

### currency

```python
from concurrent.futures import ProcessPoolExecutor
Merchant=Check
class Check(Merchant):
    def __init__(self,m,j,field,kind,mode):
        super().__init__(m,j,field,'read_exact','normal')
        self.form=kind
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call' or self.wire[-1]['code']!='R':return r
        form=self.form
        c=r.data['observation']
        if form=='absent':c.pop('currency')
        elif form=='wrapped_good':c=dict(currency=self.unit,observation=c)
        elif form=='outer':c=dict(currency='USD',observation=c)
        elif form=='basket':c=dict(currency='USD',basket=c)
        elif form=='inner':c['currency']='USD'
        elif form=='line':
            c.pop('currency')
            c['cart'][0]['currency']='USD'
        elif form=='conflict':c['cart'][0]['currency']='USD'
        elif form=='malformed':c=dict(currency=True,observation=c)
        elif form=='blank':c=dict(currency='',observation=c)
        elif form=='case':c['currency']=self.unit.lower()
        elif form=='exact':pass
        else:raise ValueError(form)
        self.wire[-1]['observed']=r.data['observation']=c
        return r
ok='exact absent case wrapped_good'.split()
nok='outer inner basket line conflict malformed blank'.split()
cases=list(itertools.product(range(4),('seller','pack_size'),ok+nok,('normal',)))
def measure(tag):
    src=(root/('agent.py' if tag=='source'else 'dist/agent.py')).read_bytes()
    assert src==final92
    data=collect(v.load(tag,src),cases)
    wrong=[k for k,r in data.items() if 'P'in r['path']and k.split('/')[2]in nok]
    loss=[k for k,r in data.items() if 'P'not in r['path']and k.split('/')[2]in ok]
    print(tag,len(src),len(wrong),len(loss),Counter(k.split('/')[2]for k in wrong+loss),flush=True)
    return dict(rows=data,sha=sha(src),size=len(src),wrong=wrong,loss=loss)
expected=get(root/'analysis/v92-recheck/out/currency.json')
checks={}
for side in ('source','distribution'):
    d=measure(side)
    assert not d['wrong'] and not d['loss'] and digest(d['rows'])==digest(expected['base']|expected['arms']['KC']['delta'])
    data=d.pop('rows')
    checks[side]=dict(d,digest=digest(data),count=len(data),closed=sum(t['closed']for t in data.values()))
assert checks['source']==checks['distribution']
(root/'analysis/v92-build/out/currency.json').write_text(json.dumps(checks,sort_keys=True,indent=1)+'\n')
```

## Independent requests arriving in reverse order

The full attribution replay produced one out-of-order pair on the distribution path. Recreate both schedules explicitly. Compare all remaining digests and the entire action record with the captured case.

```bash
python3 -IB - <<'ARRIVAL92'
from pathlib import Path
import sys,hashlib,subprocess,re,json
from statistics import median
root=Path('forks/fork_4')
p=root/'analysis/v91-plan'
label,job='distribution','attribution'
here=Path('/tmp/oro-f4-v1/v92-build/physical')/label
target=root/('agent.py' if label=='source' else 'dist/agent.py')
def sha(x):return hashlib.sha256(x).hexdigest()
raw=target.read_bytes()
def pin(k):
    t=(p/k).read_bytes()
    assert t==subprocess.check_output(['git','show','0fb9bcd88b3d3577048f364499940a36a65d5af3:'+str(p/k)])
    return t
meta=json.loads(pin('out/verified.json'))
assert not target.is_symlink() and sha(raw)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121' and meta['candidate']['sha']=='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff' and len(raw)==899992
doc=pin('replay.md')
assert sha(doc)==meta['recipe']
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.M|re.S))
setup=cells['common'].replace("base=(root/'agent.py').read_bytes()","base=(root/'agent_v90.py').read_bytes()").replace("assert base==(root/'dist/agent.py').read_bytes()==subprocess","assert base==subprocess").replace('v91-strict','v92-build/physical/'+label)
setup+="""\nphysical=Path("""+repr(str(target))+""")
from functools import lru_cache
reader=lru_cache(None)(trial)
reads=[]
def trial(tag):
    if tag!='KSP':return reader(tag)
    actual=physical.read_bytes()
    assert sha(actual)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'

    reads.append(tag)
    return actual
"""
env={}
exec(setup,env)
# The actor runner verifies the current files. Keep its v90 expected rows and use the v92 loader.
for panel in ('actors','histories'):
    old="(lab/'replay.md')"
    assert env['cases85'][panel].count(old)==1
    env['cases85'][panel]=env['cases85'][panel].replace(old,"(root/'analysis/v92-build/replay.md')")
assert sha(env['reader']('KSP'))==meta['candidate']['sha']

exec(cells['attribution'].split('\nresult={}')[0],env)
from unittest.mock import patch
def ordered(m,reverse):
    old=m._ModelLane.send
    def send(lane,ticket):
        if ticket.kind=='forbid':
            if reverse:
                lane.delayed=ticket
                return ticket
            r=old(lane,ticket)
            assert r.done.wait(10)
            return r
        q=getattr(lane,'delayed',None)
        if q:
            del lane.delayed
            a=old(lane,ticket)
            assert a.done.wait(10)
            old(lane,q)
            return a
        return old(lane,ticket)
    return patch.object(m._ModelLane,'send',send)

module=env['v'].load('KSP',raw)
rows=[]
for reverse in (False,True):
    with ordered(module,reverse):
        rows.append(env['episode'](module,3,'today','short'))
a,b=rows
k='3/today/short'
assert a==json.loads((p/'out/attribution.json').read_bytes())['base'][k]
assert dict(a,stream=b['stream'])==b and a['stream'][:2]==b['stream'][:2][::-1] and a['stream'][2:]==b['stream'][2:]
rec=dict(case=k,reference=a,observed=b)
dest=root/'analysis/v92-build/out/arrival.json'
if dest.exists():assert rec==json.loads(dest.read_bytes())
else:dest.write_text(json.dumps(rec,indent=1,sort_keys=True)+'\n')
print(k,a['path'],a['calls'])
ARRIVAL92
```
