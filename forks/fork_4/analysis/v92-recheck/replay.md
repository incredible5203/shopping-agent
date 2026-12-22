# Currency correction before the v92 freeze

Run from the private Git root in a disposable checkout. The input is reconstructed from the v91 archive. Use the existing recheck output directory. The last block installs the corrected working file only when the exact original experiment is present.

## Alternatives

```bash
python3 -IB - <<'CURRENCY92'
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
    src=corrected(tag)
    data=collect(v.load(tag,src),cases)
    wrong=[k for k,r in data.items() if 'P'in r['path']and k.split('/')[2]in nok]
    loss=[k for k,r in data.items() if 'P'not in r['path']and k.split('/')[2]in ok]
    print(tag,len(src),len(wrong),len(loss),Counter(k.split('/')[2]for k in wrong+loss),flush=True)
    return dict(rows=data,sha=sha(src),size=len(src),wrong=wrong,loss=loss)
tags='V K C I W KC'.split()
with ProcessPoolExecutor(max_workers=5)as pool:arms=dict(zip(tags,pool.map(measure,tags)))
assert arms['K']['rows']==arms['V']['rows'] and arms['C']['rows']==arms['KC']['rows']
assert not arms['KC']['wrong']and not arms['KC']['loss'] and arms['I']['wrong'] and arms['W']['loss']
before=arms['V']['rows']
for a in arms.values():
    rows=a.pop('rows')
    a['delta']={k:t for k,t in rows.items()if before[k]!=t}
    for k,t in a['delta'].items():assert t['wire'][:2]==before[k]['wire'][:2]
dst=root/'analysis/v92-recheck/out'
(dst/'currency.json').write_text(json.dumps(dict(base=before,arms=arms),sort_keys=True,indent=1)+'\n')
CURRENCY92
```

## Installation

```bash
python3 -IB - <<'CORRECT92'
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
assert initial92==subprocess.check_output(['git','show','f038d179951e6f86120cbb33f15a8c0b8d0c0ad3:forks/fork_4/agent.py'])==(root/'agent.py').read_bytes()
assert not (root/'agent_v92.py').exists()
result=corrected('KC')
assert sha(result)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'and len(result)==899992
refc=get(root/'analysis/v92-recheck/out/currency.json')['arms']['KC']
assert not refc['wrong'] and not refc['loss'] and refc['sha']==sha(result)
compile(result,'agent.py','exec')
(root/'agent.py').write_bytes(result)
print(sha(result),len(result))
CORRECT92
```
