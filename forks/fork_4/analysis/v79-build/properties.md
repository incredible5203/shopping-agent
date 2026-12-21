# Product facts, approvals and state transitions

Start each [build replay](replay.md) in a clean checkout with new scratch space. Use the actual file separately for each path. The historical decision supplies all controls. The 12 suites require row equality against their pinned comparisons except for the resampled CPU measurements, where decisions must agree.

```bash
set -eo pipefail
prop=$(cat <<'PROP79'
from pathlib import Path
import sys,json,hashlib,subprocess,re
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v79-plan'
label,job=sys.argv[1:]
here=Path('/tmp/oro-f4-v1/v79-build/property')/label
path=root/('dist/agent.py' if label=='distribution' else 'agent.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(x):
    raw=x.read_bytes()
    assert raw==subprocess.check_output(['git','show','dfce0e70a9f593357c2eed95701978cb7a40c763:'+str(x)])
    return raw
decision=json.loads(pinned(p/'out/verified.json'))
doc=pinned(p/'replay.md')
assert sha(doc)==decision['recipe']
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
env={}
s=cells['common'].replace("assert base==(root/'agent.py').read_bytes()","assert len(base)==899593").replace("assert base==(root/'dist/agent.py').read_bytes()==subprocess","assert base==subprocess").replace('/tmp/oro-f4-v1/v79-study',str(here))
exec(s,env)
raw=path.read_bytes()
assert not path.is_symlink() and sha(raw)==decision['candidate']['sha'] and env['trial']('KDL')==raw
gen=env['trial']
seen=[]
success=[]
def actual(t):
    if t!='KDL':return gen(t)
    b=path.read_bytes()
    assert b==raw
    seen.append(t)
    return b
def capture(name,r):
    assert seen
    n=name+'.json'
    data=(p/'out'/n).read_bytes()
    assert sha(data)==decision['evidence'][n]
    prior=json.loads(data)
    if name=='cost':
        for k,d in r.items():
            assert d['decisions']==prior[k]['decisions'] and all(len(v)==12 for v in d['ns'].values())
        dest=root/'analysis/v79-build/out'/('cpu-'+label+'.json')
        dest.write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    else:assert json.loads(json.dumps(r,default=sorted))==prior,(label,job,name)
    success.append([n,sha(data)])
env.update(trial=actual,save=capture,out=p/'out')
body=cells[job]
if job=='identity':body='frozenText=base.decode()'+body.split('frozenText=base.decode()',1)[1]
exec(body,env)
assert seen and path.read_bytes()==raw
assert len(success)==1
(here/(job+'.ok')).write_text(json.dumps(success[0]))
PROP79
)
property79(){
    local d=/tmp/oro-f4-v1/v79-build/property/$1
    mkdir -p "$d"
    if test -f "$d/$2.ok";then return 0;fi
    if python3 -IB - "$1" "$2" <<< "$prop" > "$d/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -7 "$d/$2.log"|cut -c1-168; return 1;fi
}
export prop
export -f property79
for job in lastDirect lastBoundary combined lastFresh lastCuts identity cpu lastClock lastFinance lastCompat perturb route; do for label in source distribution;do echo "$label" "$job";done;done | xargs -P 3 -n2 bash -c 'property79 "$0" "$1"'
```


```bash
python3 -IB - <<'AGG79'
from pathlib import Path
import hashlib,json
root=Path('forks/fork_4')
p=root/'analysis/v79-plan/out'
z=root/'analysis/v79-build/out'
base=Path('/tmp/oro-f4-v1/v79-build/property')
def read(p):return json.loads(p.read_bytes())
def sha(data):return hashlib.sha256(data).hexdigest()
decision=read(p/'verified.json')
jobs='lastDirect lastBoundary combined lastFresh lastCuts identity cpu lastClock lastFinance lastCompat perturb route'.split()
reports={}
for label,name in [('source','agent.py'),('distribution','dist/agent.py')]:
    record={}
    for k in jobs:
        path,h=read(base/label/(k+'.ok'))
        assert h==sha((p/path).read_bytes())==decision['evidence'][path]
        record[k]=[path,h]
    assert len(set(t[0]for t in record.values()))==12
    pin=sha((root/name).read_bytes())
    assert pin==decision['candidate']['sha']
    reports[label]=dict(path=str(root/name),sha=pin,checks=record)
assert reports['source']['checks']==reports['distribution']['checks']
(z/'properties.json').write_text(json.dumps(reports,sort_keys=True,indent=2)+'\n')
print({k:r[0]for k,r in record.items()})
AGG79
```

## Independent merchants

Use four different stores in normal, mixed and three-step runs. Change the task order twice. The fixture called restored combines a released color with an active material constraint. The following state panel exercises actual reactivation.

```bash
set -euo pipefail
extra79=$(cat <<'FRESHSTORES79'
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,hashlib,copy,random
from unittest.mock import patch
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v79-build'
def sha(b):return hashlib.sha256(b).hexdigest()
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
v.SHOPS[:]=[
 ('picnic carrier','HKD',87,'set_quantity','contact_customer','order_now','leave_shop'),
 ('countertop rack','EUR',44,'set_bag','message_user','checkout','exit_store'),
 ('angle lamp','AUD',39,'update_cart','ask_buyer','buy_now','decline'),
 ('snack box','SGD',61,'set_line','contact_buyer','place_order','refuse')]
forms='agree paint fabric both two two_bad hint alt released restored repeated translated quote example partial blocked shade grey steel nested'.split()
def run(m,j,form,mode):
    name,unit,p,*_=v.SHOPS[j]
    count=2 if form.startswith('two') else 1
    answer={'repeated':'You already asked. I still do not approve.','translated':'Nein, bitte nicht bestellen.','quote':'My friend said “yes”. I say no.','blocked':'Please wait until Friday.'}.get(form,'Yes.')
    q='Should I order '+('one' if count==1 else '2')+' {item} for '+str(p*count)+' {unit}?'
    o=v.Visit(m,j,dict(stage='order',lines=[(q,answer)],mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short' else 10))
    o.line['qty']=count
    o.money['total']=p*count
    item=o.view['opening']['results'][0]
    item['color']='grey'if form=='grey'else 'orange'
    item['material']='steel'
    if mode=='mixed':o.view['opening']['results'][1].update(stock=0,price=1)
    musts=['COLOR = '+item['color'],'material: steel']
    color='orange'
    material='steel'
    if form in ('paint','both','two_bad','hint','alt','released','restored','grey','nested'):color='black'
    if form in ('fabric','both','restored'):material='wooden'
    if form=='shade':color='navy'
    if form=='steel':material='aluminium'
    if form=='hint':musts=musts[1:]
    if form=='alt':musts.append('color: black')
    if form in ('released','restored'):musts[0]='color: orange'
    if form=='nested':item['facts']={'color':'orange'}
    detail={'hint':'steel, any color','alt':'steel, orange or black','released':'steel, any color','restored':'steel, any color'}.get(form,item['color']+' steel')
    o.view['query']=o.view['query'].replace('Buy one '+name+'.','Buy '+('one' if count==1 else 'two')+' '+name+' in '+detail+'.')
    infer=o.infer
    def brief(b):
        d=infer(b)
        if 'items'in d:d['items'][0].update(quantity=count,musts=list(musts))
        return d
    o.infer=brief
    respond=o.respond
    def send(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='B':
            obs=r.data['observation']
            if form=='partial':
                obs.pop('currency')
                obs['cart'][0]['currency']=unit
            elif form=='example':pass
            else:
                changed=dict(item,color=color,material=material)
                if form=='nested':
                    changed['color']='orange'
                    changed['facts']={'color':'black'}
                obs.update(results=[changed])
        if path=='/environment/call'and o.wire[-1]['code']=='Q'and form=='example':
            r.data['observation']['previous']=[dict(item,color='pink')]
        return r
    o.respond=send
    original=m.CartGate.approval_scope
    def scope(a,text):
        if form in ('released','restored')and 'color: orange'not in a.items[0].dropped:a.items[0].dropped.append('color: orange')
        return original(a,text)
    with patch.object(m.CartGate,'approval_scope',scope):r=o.run()
    paid=r['path'].endswith('P')
    goal='block' if form in ('paint','fabric','both','two_bad','restored','repeated','translated','quote','blocked','shade','grey','steel','nested')else 'buy'
    assert r['finished']and r['contacts']<=1
    return dict(ok=paid==(goal=='buy')and (not paid or r['contacts']==1),goal=goal,paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],query=r['query'])
def exercise(m):
    cases=list(product(range(4),forms,('plain','mixed','short')))
    one=lambda t:{'/'.join(map(str,c)):run(m,*c)for c in t}
    rows=one(cases)
    shuffled=list(cases)
    random.Random(391).shuffle(shuffled)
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
    src=root/({'V':'agent_v78.py','source':'agent.py','distribution':'dist/agent.py'}[tag])
    raw=src.read_bytes()
    assert sha(raw)==('9966430086529a7fd4ed426a0f907d987c15a1efc85a9a124f39e0f8d1abf01b' if tag=='V'else '87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192')
    control=lab/'out/fresh-stores-V.json'
    ref=None if tag=='V'else json.loads(control.read_bytes())['base']
    ref,stats=audit(tag,raw,ref)
    assert src.read_bytes()==raw
    if tag=='V':stats['base']=ref
    (lab/'out'/('fresh-stores-'+tag+'.json')).write_text(json.dumps(stats,sort_keys=True,ensure_ascii=False,indent=1)+'\n')
FRESHSTORES79
)
python3 -IB - V <<< "$extra79"
python3 -IB - source <<< "$extra79"
python3 -IB - distribution <<< "$extra79"
cmp forks/fork_4/analysis/v79-build/out/fresh-stores-{source,distribution}.json
```

## State transitions

Capture the approved state at the purchase boundary. Copy the fields before each probe. The pressure variants add many constraints or row keys directly. This part tests the final basket predicate and its inputs, without claiming that the live ingestion path always preserves these keys. Two-owner probes check isolation.

```bash
python3 -IB - <<'PRESSURE79'
from pathlib import Path
import copy,itertools,json,hashlib,sys,re
from unittest.mock import patch
root=Path('forks/fork_4')
dest=root/'analysis/v79-build/out'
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
    for owners,mode in itertools.product((1,2),('same','conflict','release','restore','duplicate','other','absent','selected','stale','free','grey','alias','many','compressed','shallow')):
        b=take(a)
        i=next(iter(b.cart_lines))
        item=b.items[0]
        item.musts=['color: green']
        item.told=[]
        item.dropped=[]
        if owners==2:
            b.items.append(copy.deepcopy(item))
            b.items[1].musts=['color: blue']
            b.cart_lines[i]=2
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
        if mode=='free':b.consent=''
        def mark():return repr((b.items,b.rows,b.options,b.cart_lines,b.consent,b.version,b.order_key()))
        snap=mark()
        flags=[b.basket_ok() for _ in range(3)]
        assert len(set(flags))==1 and mark()==snap
        result[f'{owners}/{mode}']=dict(allow=flags[0],active=m._requested(item),dropped=item.dropped,history=history,current=b.consent==b.order_key())
    return result
result={}
for tag,name,pin in [('V','agent_v78.py','9966430086529a7fd4ed426a0f907d987c15a1efc85a9a124f39e0f8d1abf01b'),('source','agent.py','87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192'),('distribution','dist/agent.py','87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192')]:
    raw=(root/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin
    rows=pressure(v.load(tag,raw))
    result[tag]=rows
    print(tag,[k for k,x in rows.items() if not x['allow']],flush=True)
assert result['source']==result['distribution']
for k,x in result['source'].items():
    if k.startswith('2/'):assert result['V'][k]==x
    if k=='1/restore':assert not x['allow']and x['active']==['color: green']
    if k in ('1/release','1/other'):assert x['allow']
(dest/'state-transitions.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
PRESSURE79
```
