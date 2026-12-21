# Physical choice, authority and control tests

Run from the project root. Each decision job loads the actual file, requires the selected trial to match the bytes, and compares the output to the pinned decision. CPU checks preserve decision flags and sample size while measuring fresh timing. Keep scratch folders separate for each file and job.

## Decision and aggregation

```bash
set -eo pipefail
prop=$(cat <<'PROP81'
from pathlib import Path
import sys,json,hashlib,subprocess,re
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v84-plan'
label,job=sys.argv[1:]
dest=root/'analysis/v84-build/out'
here=Path('/tmp/oro-f4-v1/v84-build/property')/label
path=root/('dist/agent.py' if label=='distribution' else 'agent.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(x):
    raw=x.read_bytes()
    assert raw==subprocess.check_output(['git','show','f934134191d12ddbcd3c5d509fb6d9832dfe98b7:'+str(x)])
    return raw
decision=json.loads(pinned(p/'out/verified.json'))
doc=pinned(p/'replay.md')
assert sha(doc)==decision['recipe']
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
env={}
scratch='v84-build/property/'+label+'/'+job
s=cells['common'].replace("assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()","assert len(base)==899994").replace('v84-study',scratch)
exec(s,env)
raw=path.read_bytes()
assert not path.is_symlink() and sha(raw)==decision['trial'] and env['trial']('CDAS')==raw
gen=env['trial']
seen=[]
def actual(t):
    if t!='CDAS':return gen(t)
    b=path.read_bytes()
    assert b==raw
    seen.append(t)
    return b
env['trial']=actual
body=cells[job].replace('v84-study',scratch)
if job=='histories':
    body=body.replace("(lab/'replay.md').read_text()","(root/'analysis/v84-build/replay.md').read_text()")
if job=='actors':
    body=body.replace("raw=(lab/'replay.md').read_bytes()","raw=(root/'analysis/v84-build/replay.md').read_bytes()")
exec(body,env)
checks={}
for f in sorted(env['out'].glob('*.json')):
    n=f.name
    data=(p/'out'/n).read_bytes()
    assert sha(data)==decision['evidence'][n]
    prior=json.loads(data)
    outcome=json.loads(f.read_bytes())
    if n=='cost.json':
        from statistics import median
        assert prior.keys()==outcome.keys()
        for k,r in outcome.items():
            assert r['flags']==prior[k]['flags'] and all(len(times)==12 for times in r['ns'].values())
            assert r['delta']==median(r['ns']['CDAS'])-median(r['ns']['V'])<20000000
        (dest/('cpu-'+label+'.json')).write_bytes(f.read_bytes())
    else:assert prior==outcome,(label,job,n)
    checks[n]=sha(data)
assert len(checks)==(2 if job in ('terms','direct','actors','histories')else 1) and seen and path.read_bytes()==raw
(here/(job+'.ok')).write_text(json.dumps(checks))
print(job,len(checks),len(seen))
PROP81
)
property81(){
    local d=/tmp/oro-f4-v1/v84-build/property/$1
    mkdir -p "$d"
    if test -f "$d/$2.ok";then return 0;fi
    if python3 -IB - "$1" "$2" <<< "$prop" > "$d/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -7 "$d/$2.log"|cut -c1-168; return 1;fi
}
export prop
export -f property81
for job in chains transfer reserve envelopes terms subjects ledger continuity malformed origin holdout direct chosen approval decision notices observers permutations actors amounts clock finance archive histories revision stores carry; do for label in source distribution;do echo "$label" "$job";done;done | xargs -P 4 -n2 bash -c 'property81 "$0" "$1"'
```


```bash
python3 -IB - <<'AGG81'
from pathlib import Path
import hashlib,json
root=Path('forks/fork_4')
p=root/'analysis/v84-plan/out'
z=root/'analysis/v84-build/out'
base=Path('/tmp/oro-f4-v1/v84-build/property')
def read(p):return json.loads(p.read_bytes())
def sha(data):return hashlib.sha256(data).hexdigest()
decision=read(p/'verified.json')
jobs='chains transfer reserve envelopes terms subjects ledger continuity malformed origin holdout direct chosen approval decision notices observers permutations actors amounts clock finance archive histories revision stores carry'.split()
reports={}
for label,name in [('source','agent.py'),('distribution','dist/agent.py')]:
    record={}
    for k in jobs:
        checks=read(base/label/(k+'.ok'))
        assert len(checks)==(2 if k in ('terms','direct','actors','histories') else 1)
        for path,h in checks.items():
            assert h==sha((p/path).read_bytes())==decision['evidence'][path]
        record[k]=checks
    assert len({path for d in record.values()for path in d})==31
    pin=sha((root/name).read_bytes())
    assert pin==decision['trial']
    reports[label]=dict(path=str(root/name),sha=pin,checks=record)
assert reports['source']['checks']==reports['distribution']['checks']
(z/'properties.json').write_text(json.dumps(reports,sort_keys=True,indent=2)+'\n')
print({k:sorted(r)for k,r in record.items()})
AGG81
```

## Merchant and speech controls

```bash
set -eo pipefail
merchant=$(cat <<'CHECKMERCHANT'
from pathlib import Path
import json,re,hashlib,sys,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v78-plan'
here=root/'analysis/v84-build'
file,job=sys.argv[1:]
work=Path('/tmp/oro-f4-v1/v84-build/merchant')/file
work.mkdir(parents=True,exist_ok=True)
path=root/('dist/agent.py'if file=='distribution'else 'agent.py')
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(p/'replay.md').read_bytes()
rec=json.loads((p/'out/verified.json').read_bytes())
assert raw==subprocess.check_output(['git','show','70411b715aa1a5d1a7171adad4569ce7c6731e2f:'+str(p/'replay.md')])
assert rec['recipe']==sha(raw)
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.S|re.M))
env={}
common=chunks['common'].replace("assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()","assert len(base)==899930").replace("/tmp/oro-f4-v1/v78-study",str(work))
exec(common,env)
gen=env['trial']
b=path.read_bytes()
assert not path.is_symlink() and gen('UFC')==(root/'agent_v78.py').read_bytes() and sha(b)=='3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'
def original(d):
    if type(d)==list:return [original(x)for x in d]
    if type(d)==dict:
        u={k:original(v)for k,v in d.items()}
        for k in ('nbytes','bytes'):
            if u.get(k)==899972:u[k]=899593
        return u
    return rec['candidate']['sha']if d=='3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'else d
def trial(t):
    if t!='UFC':return gen(t)
    z=path.read_bytes()
    assert z==b
    return z
env['trial']=trial
def prior(name):
    x=(p/'out'/(name+'.json')).read_bytes()
    assert sha(x)==rec['evidence'][name+'.json']
    return json.loads(x)
cases={'fraction':'fraction','transfer':'transfer','syntax':'syntax','verbatim':'verbatim',
       'baskets':'final-edits','nested':'final-trees','replies':'final-intents','subtotal':'final-roles','split':'final-priority'}
proposal=root/'analysis/v80-plan'
def plan80(key):
    p80=proposal/'out/verified.json'
    assert p80.read_bytes()==subprocess.check_output(['git','show','aa9806c944dde4797c442c20e8e53b03c0384390:'+str(p80)])
    data=(proposal/'out'/(key+'.json')).read_bytes()
    assert sha(data)==json.loads(p80.read_bytes())['evidence'][key+'.json']
    return json.loads(data)
if job=='syntax':
    exec(chunks[job].split('res={}')[0],env)
    cases80=plan80('syntax')
    before=env['probe'](env['v'].load('V',(root/'agent_v79.py').read_bytes()))
    actual=env['probe'](env['v'].load('SEN',trial('UFC')))
    record=dict(n=len(actual),sha=env['digest'](actual),changed={k:[before[k],v]for k,v in actual.items()if before[k]!=v})
    assert env['digest'](before)==cases80['V']['sha'] and record==cases80['SEN']
    digest=sha(json.dumps(record,sort_keys=True).encode())
elif job in cases:
    src=chunks[job].replace("V F FC UFC DFC","V UFC").replace("V F C FC U UF UC UPC UFC DFC","V UFC")
    exec(src,env)
    name=cases[job]
    result=json.loads((work/'out'/(name+'.json')).read_bytes())
    ref=prior(name)
    if job=='fraction':
        for d in ref.values():d['arms']={k:d['arms'][k] for k in ('V','UFC')}
    if job=='transfer':ref['arms']={k:ref['arms'][k] for k in ('V','UFC')}
    assert original(result)==ref,job
    digest=sha(json.dumps(original(result),sort_keys=True).encode())
else:
    assert job=='challenge'
    src=chunks['quotes']
    exec(src[:src.index('def extra')],env)
    v=env['v']
    v.SHOPS[:]=[
        ('strainer, 9 cm','SGD',17,'set_line','contact_buyer','buy_now','exit_store'),
        ('carry bag for 8 sgd','HKD',68,'update_cart','ask_buyer','order','leave_shop'),
        ('sensor 3 × 2','EUR',52,'set_quantity','message_user','place_order','refuse'),
        ('map roll','BHD',13,'set_cart','ask_customer','checkout','decline')]
    def fresh():
        for j,(item,unit,p0,*_)in enumerate(v.SHOPS):
            code=unit.lower()
            other='sgd'if code!='sgd'else 'hkd'
            for mode,kw in [('plain',{}),('mixed',dict(mixed=True)),('classic',dict(classic=True,steps=3))]:
                for label,price,goal,reply in [
                  ('prefix-good',code+' '+str(p0)+'.00','buy','Yes.'),
                  ('comma-good',str(p0)+',00 '+code,'buy','Yes.'),
                  ('both-good',code+' '+str(p0)+',00 now','buy','Yes.'),
                  ('both-other',other+' '+str(p0)+',70 now','block','Yes.'),
                  ('prefix-other',other+' '+str(p0),'block','Yes.'),
                  ('comma-other',str(p0)+',20 '+other,'block','Yes.'),
                  ('cancel',code+' '+str(p0)+',00','stop','No. Cancel this purchase.'),
                  ('hold',str(p0)+' '+code,'stop','Please wait. I have not decided.'),
                  ('quoted',code+' '+str(p0),'stop','The vendor said yes. I do not approve.'),
                  ('later',code+' '+str(p0)+',00','stop','That is correct, but do not place the order.'),
                  ('pair-good',str(2*p0)+' '+code,'buy','Yes.'),
                  ('pair-drift',other+' '+str(p0)+',30','block','Yes.'),
                  ('thousand','1,0'+str(p0)+' '+other,'block','Yes.'),
                  ('upper',str(p0+2)+' '+other+' NOW','block','Yes.'),
                  ('unknown','zar '+str(p0),'block','Yes.'),
                  ('extra',code+' '+str(p0+1)+',500','block','Yes.')]:
                    pair=label.startswith('pair-')
                    q='Can I place the order for '+('2 'if pair else '1 ')+'{item} for '+price+'?'
                    yield f'{j}/{mode}/{label}',j,dict(stage='order',pair=pair,lines=[(q,reply)],goal=goal,**kw)
    results={}
    items=list(fresh())
    for tag in ('V','UFC'):
        m=v.load(tag,trial(tag))
        data={r[0]:env['probe'](m,r)for r in items}
        assert data=={r[0]:env['probe'](m,r)for r in reversed(items)}
        if tag=='V':ref=data
        delta={k:r for k,r in data.items() if r!=ref[k]}
        losses=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
        added=[k for k in delta if data[k]['wrong']and not ref[k]['wrong']]
        assert not losses and not added
        results[tag]=dict(stats=env['stats'](data),delta=delta,loss=losses,harm=added,sha=sha(trial(tag)))
        print(tag,results[tag]['stats'],flush=True)
    obj=dict(shops=v.SHOPS,base=ref,arms=results)
    last=json.loads((root/'analysis/v79-build/out/merchants-source.json').read_bytes())
    assert json.loads(json.dumps(obj['shops']))==last['shops'] and ref==last['base'] and results['V']==last['arms']['V']
    sen=plan80('chosen')['SEN']
    assert data==last['base']|last['arms']['UFC']['delta']|sen['delta']
    assert results['UFC']['stats']==sen['stats'] and len(sen['gain'])==12 and not sen['loss'] and not sen['harm']
    raw=(json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=1)+'\n').encode()
    (here/'out'/('merchants-'+file+'.json')).write_bytes(raw)
    digest=sha(raw)
assert path.read_bytes()==b
(work/(job+'.ok')).write_text(digest)
print(file,job,digest)
CHECKMERCHANT
)
run_merchant81(){
    local folder=/tmp/oro-f4-v1/v84-build/merchant/$1
    mkdir -p "$folder"
    if test -f "$folder/$2.ok";then return 0;fi
    if python3 -IB - "$1" "$2" <<< "$merchant" > "$folder/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -9 "$folder/$2.log"|cut -c1-150;return 1;fi
}
export merchant
export -f run_merchant81
for part in fraction challenge transfer syntax verbatim baskets nested replies subtotal split;do for file in source distribution;do echo "$file" "$part";done;done | xargs -P 2 -n2 bash -c 'run_merchant81 "$0" "$1"'
python3 -IB - <<'MERCHANTS78'
from pathlib import Path
import json
folder=Path('/tmp/oro-f4-v1/v84-build/merchant')
out=Path('forks/fork_4/analysis/v84-build/out')
names='fraction challenge transfer syntax verbatim baskets nested replies subtotal split'.split()
record={}
for label in ('source','distribution'):
    d={}
    for job,name in zip(names,'fraction challenge transfer syntax verbatim final-edits final-trees final-intents final-roles final-priority'.split(),strict=True):
        d[name]=(folder/label/(job+'.ok')).read_text()
    record[label]=d
assert record['source']==record['distribution']
(out/'challenge.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
MERCHANTS78
```

## Owner states, questions, amounts and receipts

```bash
python3 -IB - <<'PRESSURE82'
from pathlib import Path
import copy,itertools,json,hashlib,sys,re
from unittest.mock import patch
root=Path('forks/fork_4')
dest=root/'analysis/v84-build/out'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
def blocks(p):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.S|re.M))
past=blocks(root/'analysis/v77-state/replay.md')
exec(past['shops'])
def take(a):
    b=copy.copy(a)
    for k in ('rows','cart_lines','items','options','removed','replaced','brief','uncertain_terms','revised_fields'):
        setattr(b,k,copy.deepcopy(getattr(a,k)))
    return b
def sample(m):
    o=episode(m,0,'same','30 SGD',{})
    orig=m.Runtime.act
    held={}
    def capture(a,name,args):
        if not held and name==a.buy_tool and a.consent:
            held['a']=a
            held['fields']=take(a)
        return orig(a,name,args)
    with patch.object(m.Runtime,'act',capture):assert o.run()['path']=='BQP'
    a=held['fields']
    assert a.consent==a.order_key() and a.basket_ok()
    return a
def pressure(m):
    a=sample(m)
    result={}
    for owners,mode in itertools.product((1,2,3),('same','conflict','release','restore','duplicate','other','absent','selected','stale','free','grey','alias','many','compressed','shallow')):
        b=take(a)
        i=next(iter(b.cart_lines))
        item=b.items[0]
        item.musts=['color: green']
        item.told=[]
        item.dropped=[]
        if owners>1:
            b.items.append(copy.deepcopy(item))
            b.items[1].musts=['color: blue']
            if owners==3:b.items.append(copy.deepcopy(item))
            b.cart_lines[i]=owners
        b.rows[i]['color']='green'if mode=='same'else 'blue'
        if mode in ('grey','alias'):
            item.musts=['color: grey']
            if mode=='alias':b.rows[i]['color']='gray'
        if mode=='absent':b.rows[i].pop('color')
        if mode=='selected':b.options[i]=[('color','green')]
        if mode=='many':item.musts+=['height: '+str(j) for j in range(50)]
        if mode in ('compressed','shallow'):
            b.rows[i].update({f'attr_{n}':'information'*40 for n in range(58)})
            if mode=='shallow':b.rows[i].pop('color')
        history=[]
        for action in {'release':['drop'],'restore':['drop','add'],'duplicate':['drop','drop','add'],'other':['drop','add']}.get(mode,[]):
            need='color: blue' if mode=='other'and action=='add'else 'color: green'
            b.change_needs({action:[dict(item=1,need=need)]},[],history)
        if mode!='stale':b.consent=b.order_key()
        if mode=='free':b.consent='';b.process=[]
        def mark():return repr((b.items,b.rows,b.options,b.cart_lines,b.consent,b.version,b.order_key()))
        snap=mark()
        flags=[b.basket_ok() for _ in range(3)]
        assert len(set(flags))==1 and mark()==snap
        result[f'{owners}/{mode}']=dict(allow=flags[0],active=m._requested(item),dropped=item.dropped,history=history,current=b.consent==b.order_key())
    return result
result={}
for tag,name,pin in [('V','agent_v83.py','36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'),('source','agent.py','3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'),('distribution','dist/agent.py','3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f')]:
    raw=(root/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin
    rows=pressure(v.load(tag,raw))
    result[tag]=rows
    print(tag,[k for k,x in rows.items() if not x['allow']],flush=True)
assert result['source']==result['distribution']
for k,x in result['source'].items():
    assert result['V'][k]==x
    if k=='1/restore':assert not x['allow']and x['active']==['color: green']
    if k in ('1/release','1/other'):assert x['allow']
assert result['V']==json.loads((root/'analysis/v83-build/out/state-transitions.json').read_bytes())['source']
(dest/'state-transitions.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
PRESSURE82
python3 -IB - <<'ENDPOINTS82'
from pathlib import Path
import copy,itertools,json,hashlib,sys
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
dest=root/'analysis/v84-build/out'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
v.SHOPS[:]=[
 ('map tube','AED',57,'set_line','ask_customer','place_order','refuse'),
 ('silk robe','SEK',72,'set_cart','message_user','buy_now','exit_store')]
yes='I approve this order.'
go='Please proceed.'
q='May I order one {item} for {price} {unit}?'
other='The service counter said, please proceed.'
forms={
    'standard':(True,q,dict(reply=yes)),
    'after':(True,q,dict(reply='They wrote, the size is available. Please proceed.')),
    'live':(True,q,dict(previous_answer=other,current_reply=go)),
    'reversed':(True,q,dict(customer_response=go,earlier_reply=other)),
    'quoted':(False,q,dict(reply=other)),
    'separate':(False,q,dict(reply='They replied; please proceed.')),
    'disputed':(False,q,dict(answer='I approve the other amount, only if shipping is free.')),
    'cents':(False,q,dict(reply='I approve 16.30 USD.')),
    'wrong':(False,q,dict(reply='I approve 61 AED.')),
    'statement':(False,q.replace('?','.'),dict(reply=go)),
    'bang':(False,q.replace('?','!'),dict(reply='They wrote, go ahead.')),
    'notice':(False,q,dict(delivered=True)),
    'acknowledge':(False,q,dict(reply='Message received.')),
    'condition':(False,q,dict(previous_reply=yes,shopper_answer='Wait.')),
    'conflict':(False,q,dict(history_answer=go,current_response='Hold off.',user_reply=other)),
    'withdraw':(False,q,dict(reply='Please cancel this order.'))}
def one(m,j,k,mode):
    want,question,response=forms[k]
    item=v.Visit(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short'else 9,lines=[(question,yes)]))
    start=item.respond
    def receive(path,body):
        r=start(path,body)
        if path=='/environment/call'and item.wire[-1]['code']=='Q':
            obs=r.data['observation']
            obs.clear()
            obs.update(copy.deepcopy(response))
        return r
    item.respond=receive
    r=item.run()
    path=r['path']
    assert path.count('P')<=1 and r['finished']and len(path)<=item.view['max_steps']
    row=r['opening']['results'][0]
    assert row['stock']==4 and row['sku']==item.line['sku']
    for w in r['wire']:
        if w['code']=='B':
            assert w['args']==item.line and w['observed']==dict(ok=True,cart=[item.line],**item.money)
        if w['code']=='P':assert w['observed']==dict(ok=True)
    return dict(ok=want==('P'in path),want=want,order='P'in path,path=path,calls=r['calls'],contacts=r['contacts'],wire=r['wire'],stock=row['stock'],finished=r['finished'])
def stats(data):
    return dict(n=len(data),ok=sum(x['ok']for x in data.values()),wrong=sum(not x['ok']and x['order']for x in data.values()),supported=sum(x['ok']and x['order']for x in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','finished')})
cases=list(itertools.product(range(2),forms,('plain','mixed','short')))
arms={}
for tag,name,pin in [('V','agent_v83.py','36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'),('source','agent.py','3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'),('distribution','dist/agent.py','3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f')]:
    p=root/name
    raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin and not p.is_symlink()
    m=v.load(tag,raw)
    data={'/'.join(map(str,c)):one(m,*c)for c in (reversed(cases) if tag=='distribution' else cases)}
    if tag=='V':ref=data
    d={k:x for k,x in data.items() if x!=ref[k]}
    loss=sorted(k for k in d if ref[k]['ok']and not d[k]['ok'])
    gain=sorted(k for k in d if d[k]['ok']and not ref[k]['ok'])
    assert not loss and not any(x['order']and not ref[k]['order']for k,x in d.items())
    assert p.read_bytes()==raw
    arms[tag]=dict(sha=pin,delta=d,loss=loss,gain=gain,stats=stats(data))
    print(tag,stats(data),len(d),len(gain),flush=True)
assert arms['source']==arms['distribution']
(dest/'endpoints.json').write_text(json.dumps(dict(base=ref,arms=arms,forms=forms),sort_keys=True,indent=1)+'\n')
ENDPOINTS82
set -euo pipefail
extra82=$(cat <<'FRESHSTORES82'
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,hashlib,copy,random
from unittest.mock import patch
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v84-build'
def sha(b):return hashlib.sha256(b).hexdigest()
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
v.SHOPS[:]=[
 ('bamboo whisk','NOK',31,'edit_cart','ask_buyer','buy_now','decline'),
 ('steel basket','HKD',85,'set_line','contact_customer','checkout','leave_shop'),
 ('wool scarf','NZD',52,'set_bag','message_user','place_order','refuse'),
 ('camping lantern','EUR',44,'set_quantity','ask_customer','pay_cart','exit_store')]
yes='I confirm this order.'
go='Please go ahead.'
report='A service agent replied, please proceed.'
forms={
    'direct':(True,dict(reply=yes)),
    'live':(True,dict(previous_response=report,actual_reply=go)),
    'reverse':(True,dict(current_answer=go,earlier_reply=report)),
    'echo':(True,dict(prior_reply=report,current_reply=go,client_answer=yes)),
    'separate':(True,dict(reply='The technician replied, it fits. Please proceed.')),
    'buyer':(True,dict(answer='I checked my last email, go ahead.')),
    'amount':(True,dict(reply='The amount she wrote, please proceed.')),
    'plural_buyer':(True,dict(response='They said, it fits. Please proceed.')),
    'shared_price':(True,dict(answer='The price we said, go ahead.')),
    'plural_report':(False,dict(answer='They wrote, go ahead.')),
    'bare':(True,dict(response='Yes.')),
    'reply':(False,dict(response=report)),
    'prior':(False,dict(reply='My previous reply was, please proceed.')),
    'quoted':(False,dict(reply='An inspector wrote; go ahead.')),
    'current':(False,dict(previous_reply=yes,buyer_answer=report)),
    'multi':(False,dict(old_answer=go,current_reply=yes,shopper_response=report)),
    'stop':(False,dict(current_reply='Do not order.',previous_reply=report)),
    'fee':(False,dict(answer='Only if there is no handling fee, please proceed.')),
    'hidden':(False,dict(reply='The delivery team said, go ahead.')),
    'former':(False,dict(former_answer=report,new_reply='I will decide tomorrow.',customer_response='Wait.')),
    'ambiguous':(False,dict(history_answer=go,current_response='Hold off.',user_reply=report)),
    'role':(False,dict(reply='They replied, please proceed.')),
    'example':(False,dict(reply='An example from the order desk, please proceed.')),
    'cancel':(False,dict(reply='Cancel this order.')),
}
def case(m,j,key,mode):
    want,response=forms[key]
    q='May I order one {item} for {price} {unit}?'
    o=v.Visit(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short'else 10,lines=[(q,yes)]))
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='Q':
            obs=r.data['observation']
            obs.clear()
            obs.update(copy.deepcopy(response))
        return r
    o.respond=send
    r=o.run()
    paid='P'in r['path']
    assert r['finished']and r['contacts']==1
    return dict(ok=paid==want,paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],events=[x for x in r['events']if x['method']in ('grants','message_evidence')],fields=list(response),want=want)
def exercise(m):
    cases=list(product(range(4),forms,('plain','mixed','short')))
    one=lambda t:{'/'.join(map(str,c)):case(m,*c)for c in t}
    rows=one(cases)
    shuffled=list(cases)
    random.Random(8239).shuffle(shuffled)
    assert rows==one(shuffled)==one(reversed(cases))
    return rows
def audit(tag,code,ref):
    data=exercise(v.load(tag,code))
    if ref is None:ref=data
    delta={k:r for k,r in data.items() if r!=ref[k]}
    loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
    gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
    harm=[k for k in data if data[k]['paid']and not ref[k]['paid']]
    stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok'] and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
    print(tag,stats,len(gain),len(loss),Counter(k.split('/')[1]for k in gain),Counter(k.split('/')[1]for k in loss),flush=True)
    return ref,dict(stats=stats,sha=sha(code),delta=delta,gain=gain,loss=loss,harm=harm)
if __name__=='__main__':
    tag=sys.argv[1]
    src=root/({'V':'agent_v83.py','source':'agent.py','distribution':'dist/agent.py'}[tag])
    raw=src.read_bytes()
    assert sha(raw)==('36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6' if tag=='V'else '3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f')
    control=lab/'out/fresh-stores-V.json'
    ref=None if tag=='V'else json.loads(control.read_bytes())['base']
    ref,stats=audit(tag,raw,ref)
    assert src.read_bytes()==raw
    if tag=='V':stats['base']=ref
    (lab/'out'/('fresh-stores-'+tag+'.json')).write_text(json.dumps(stats,sort_keys=True,ensure_ascii=False,indent=1)+'\n')
FRESHSTORES82
)
python3 -IB - V <<< "$extra82"
python3 -IB - source <<< "$extra82"
python3 -IB - distribution <<< "$extra82"
cmp forks/fork_4/analysis/v84-build/out/fresh-stores-{source,distribution}.json
```

## Counterfactual payment and request audits

```bash
set -eo pipefail
prop=$(cat <<'PROP81'
from pathlib import Path
import sys,json,hashlib,subprocess,re
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v84-plan'
label,job=sys.argv[1:]
dest=root/'analysis/v84-build/out'
here=Path('/tmp/oro-f4-v1/v84-build/property')/label
path=root/('dist/agent.py' if label=='distribution' else 'agent.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(x):
    raw=x.read_bytes()
    assert raw==subprocess.check_output(['git','show','f934134191d12ddbcd3c5d509fb6d9832dfe98b7:'+str(x)])
    return raw
decision=json.loads(pinned(p/'out/verified.json'))
doc=pinned(p/'replay.md')
assert sha(doc)==decision['recipe']
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
env={}
scratch='v84-build/property/'+label+'/'+job
s=cells['common'].replace("assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()","assert len(base)==899994").replace('v84-study',scratch)
exec(s,env)
raw=path.read_bytes()
assert not path.is_symlink() and sha(raw)==decision['trial'] and env['trial']('CDAS')==raw
gen=env['trial']
seen=[]
def actual(t):
    if t!='CDAS':return gen(t)
    b=path.read_bytes()
    assert b==raw
    seen.append(t)
    return b
env['trial']=actual
env['p']=p
if job=='meter':
    src=cells[job].replace("d=get(out/'transfer.json')","d=get(p/'out/transfer.json')")
    exec(src,env)
    assert seen and json.loads((env['out']/'meter.json').read_bytes())==json.loads(pinned(p/'out/meter.json'))
else:
    env['base']=actual('CDAS')
    exec(cells['payment'],env)
    a=json.loads((env['out']/'payment.json').read_bytes())
    b=json.loads(pinned(p/'out/payment.json'))
    assert a['base']==b['base'] and set(a['arms'])==set(b['arms'])
    assert a['arms']['V']['sha']==sha(raw)
    for k,item in a['arms'].items():
        before=b['arms'][k]
        assert item==dict(before,sha=item['sha'],size=before['size']-22)
for k in (job,):
    (dest/(k+'84-'+label+'.json')).write_bytes((env['out']/(k+'.json')).read_bytes())
assert path.read_bytes()==raw
print(job,label,'exact')
PROP81
)
for job in payment meter;do
    for label in source distribution;do python3 -IB - "$label" "$job" <<< "$prop";done
    cmp "forks/fork_4/analysis/v84-build/out/${job}84-"{source,distribution}.json
done
```
