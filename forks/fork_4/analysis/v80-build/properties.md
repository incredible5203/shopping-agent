# Product facts, approvals and state transitions

Start each [build replay](replay.md) in a clean checkout with new scratch space. Use the actual file separately for each path. The historical decision supplies all controls. The 15 suites cover 18 pinned results. For resampled CPU measurements check decisions, sample counts and time limits.

```bash
set -eo pipefail
prop=$(cat <<'PROP80'
from pathlib import Path
import sys,json,hashlib,subprocess,re
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v80-plan'
label,job=sys.argv[1:]
dest=root/'analysis/v80-build/out'
here=Path('/tmp/oro-f4-v1/v80-build/property')/label
path=root/('dist/agent.py' if label=='distribution' else 'agent.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(x):
    raw=x.read_bytes()
    assert raw==subprocess.check_output(['git','show','aa9806c944dde4797c442c20e8e53b03c0384390:'+str(x)])
    return raw
decision=json.loads(pinned(p/'out/verified.json'))
doc=pinned(p/'replay.md')
assert sha(doc)==decision['recipe']
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
env={}
scratch='v80-build/property/'+label+'/'+job
s=cells['common'].replace("assert base==(root/'agent.py').read_bytes()","assert len(base)==899992").replace("assert base==(root/'dist/agent.py').read_bytes()==subprocess","assert base==subprocess").replace('v80-study',scratch)
exec(s,env)
raw=path.read_bytes()
assert not path.is_symlink() and sha(raw)==decision['candidate']['sha'] and env['trial']('SEN')==raw
gen=env['trial']
seen=[]
def actual(t):
    if t!='SEN':return gen(t)
    b=path.read_bytes()
    assert b==raw
    seen.append(t)
    return b
env['trial']=actual
body=cells[job].replace('v80-study',scratch)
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
            assert r['delta']==median(r['ns']['SEN'])-median(r['ns']['V'])<20000000
        (dest/('cpu-'+label+'.json')).write_bytes(f.read_bytes())
    else:assert prior==outcome,(label,job,n)
    checks[n]=sha(data)
assert len(checks)==(4 if job=='prior'else 1) and seen and path.read_bytes()==raw
(here/(job+'.ok')).write_text(json.dumps(checks))
print(job,len(checks),len(seen))
PROP80
)
property80(){
    local d=/tmp/oro-f4-v1/v80-build/property/$1
    mkdir -p "$d"
    if test -f "$d/$2.ok";then return 0;fi
    if python3 -IB - "$1" "$2" <<< "$prop" > "$d/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -7 "$d/$2.log"|cut -c1-168; return 1;fi
}
export prop
export -f property80
for job in claims cuts prior junction fresh words carry chosen syntax cost four replyFour clock finance archive; do for label in source distribution;do echo "$label" "$job";done;done | xargs -P 3 -n2 bash -c 'property80 "$0" "$1"'
```


```bash
python3 -IB - <<'AGG80'
from pathlib import Path
import hashlib,json
root=Path('forks/fork_4')
p=root/'analysis/v80-plan/out'
z=root/'analysis/v80-build/out'
base=Path('/tmp/oro-f4-v1/v80-build/property')
def read(p):return json.loads(p.read_bytes())
def sha(data):return hashlib.sha256(data).hexdigest()
decision=read(p/'verified.json')
jobs='claims cuts prior junction fresh words carry chosen syntax cost four replyFour clock finance archive'.split()
reports={}
for label,name in [('source','agent.py'),('distribution','dist/agent.py')]:
    record={}
    for k in jobs:
        checks=read(base/label/(k+'.ok'))
        assert len(checks)==(4 if k=='prior' else 1)
        for path,h in checks.items():
            assert h==sha((p/path).read_bytes())==decision['evidence'][path]
        record[k]=checks
    assert len({path for d in record.values()for path in d})==18
    pin=sha((root/name).read_bytes())
    assert pin==decision['candidate']['sha']
    reports[label]=dict(path=str(root/name),sha=pin,checks=record)
assert reports['source']['checks']==reports['distribution']['checks']
(z/'properties.json').write_text(json.dumps(reports,sort_keys=True,indent=2)+'\n')
print({k:sorted(r)for k,r in record.items()})
AGG80
```

## Independent merchants

Use four different stores in normal, mixed and three-step runs. Change the task order twice. The first product name includes a question mark. The restored case applies both a release and a renewal.

```bash
set -euo pipefail
extra80=$(cat <<'FRESHSTORES80'
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,hashlib,copy,random
from unittest.mock import patch
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v80-build'
def sha(b):return hashlib.sha256(b).hexdigest()
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
v.SHOPS[:]=[
 ('charging cradle NOW?','SGD',42,'adjust_cart','ask_buyer','checkout','leave_store'),
 ('pocket telescope','HKD',63,'set_bag','contact_customer','order_now','refuse'),
 ('pet feeding mat','EUR',26,'edit_cart','message_user','place_order','exit_store'),
 ('wool cap','JPY',80,'update_cart','ask_customer','buy_now','decline')]
forms='good foreign reverse equivalent selected optional either restored release denied quoted example partial title wrong_price later pair pair_bad grey_unknown mixed_money'.split()
def run(m,j,form,mode):
    name,unit,p,*_=v.SHOPS[j]
    count=2 if form.startswith('pair')else 1
    other='hkd' if unit=='SGD'else 'sgd'
    suffix=' nOw' if form in ('foreign','wrong_price','good','title')else ''
    amount={'foreign':f'{p} {other}','wrong_price':f'{other} {p+1},80','later':f'{p} {other} today','title':f'{p} {unit.lower()}'}.get(form,f'{p*count} {unit}')
    q='Can I buy '+('one' if count==1 else '2')+' {item} for '+amount+suffix+'?'
    reply={'denied':'No, cancel the order.','quoted':'The guide said, go ahead.','example':'Yes.','restored':'Yes, please proceed.'}.get(form,'Yes.')
    o=v.Visit(m,j,dict(stage='order',mixed=mode=='mixed',classic=mode=='short',steps=3 if mode=='short' else 10,lines=[(q,reply)]))
    o.line['qty']=count
    o.money['total']=p*count
    item=o.view['opening']['results'][0]
    target='blue'if form=='reverse'else 'grey'
    seen={'good':'gray','reverse':'grey','equivalent':'GRAY','selected':'blue','optional':'black','either':'yellow','restored':'red','release':'red','pair_bad':'brown','grey_unknown':'pearl'}.get(form,target)
    item.update(color=target,material='ceramic')
    musts=['color: '+target]
    if form=='optional':musts=[]
    if form=='either':musts.append('color: yellow')
    preference={'optional':'any color','either':'grey or yellow','release':'any color'}.get(form,target)
    o.view['query']=o.view['query'].replace('Buy one '+name+'.','Buy '+('one'if count==1 else 'two')+' '+name+' in '+preference+'.')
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
            obs['results']=[dict(item,color=seen)]
            if form=='partial':
                obs.pop('currency')
                obs['cart'][0]['currency']=unit
            if form=='mixed_money':obs['currency']='CAD'
        if path=='/environment/call'and o.wire[-1]['code']=='Q'and form=='example':
            r.data['observation']['previous']=[dict(item,color='pink')]
        return r
    o.respond=send
    original=m.CartGate.approval_scope
    def scope(a,text):
        sku=next(iter(a.cart_lines),None)
        if sku and form=='selected':a.options[sku]=[('color',target)]
        if sku and form in ('release','restored')and not getattr(a,'_fixture_seen',False):
            a._fixture_seen=True
            change=dict(item=1,need='color: grey')
            a.change_needs(dict(drop=[change],add=[change]if form=='restored'else[]),[],[])
        return original(a,text)
    with patch.object(m.CartGate,'approval_scope',scope):r=o.run()
    paid=r['path'].endswith('P')
    goal='hold' if form in ('reverse','denied','quoted','restored','pair_bad','grey_unknown','mixed_money')else 'suppress'if form in ('foreign','wrong_price','later')else 'buy'
    ok=r['finished']and (paid and r['contacts']==1 if goal=='buy'else not paid and (not r['contacts'] if goal=='suppress'else True))
    assert r['contacts']<=1
    return dict(ok=ok,goal=goal,paid=paid,path=r['path'],contacts=r['contacts'],calls=r['calls'],closed=r['finished'],wire=r['wire'],query=r['query'])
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
    src=root/({'V':'agent_v79.py','source':'agent.py','distribution':'dist/agent.py'}[tag])
    raw=src.read_bytes()
    assert sha(raw)==('87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192' if tag=='V'else '2aff026ee8325c40fde0f75bac3cfde463b6011b4e58cd983ecfd386651e5787')
    control=lab/'out/fresh-stores-V.json'
    ref=None if tag=='V'else json.loads(control.read_bytes())['base']
    ref,stats=audit(tag,raw,ref)
    assert src.read_bytes()==raw
    if tag=='V':stats['base']=ref
    (lab/'out'/('fresh-stores-'+tag+'.json')).write_text(json.dumps(stats,sort_keys=True,ensure_ascii=False,indent=1)+'\n')
FRESHSTORES80
)
python3 -IB - V <<< "$extra80"
python3 -IB - source <<< "$extra80"
python3 -IB - distribution <<< "$extra80"
cmp forks/fork_4/analysis/v80-build/out/fresh-stores-{source,distribution}.json
```

## State transitions

Capture the approved state at the purchase boundary. Copy the fields before each probe. The pressure variants add many constraints or row keys directly. This checks the basket predicate and its inputs. Live ingestion may discard keys. Exercise one to three owners and repeat every predicate call.

```bash
python3 -IB - <<'PRESSURE80'
from pathlib import Path
import copy,itertools,json,hashlib,sys,re
from unittest.mock import patch
root=Path('forks/fork_4')
dest=root/'analysis/v80-build/out'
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
for tag,name,pin in [('V','agent_v79.py','87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192'),('source','agent.py','2aff026ee8325c40fde0f75bac3cfde463b6011b4e58cd983ecfd386651e5787'),('distribution','dist/agent.py','2aff026ee8325c40fde0f75bac3cfde463b6011b4e58cd983ecfd386651e5787')]:
    raw=(root/name).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin
    rows=pressure(v.load(tag,raw))
    result[tag]=rows
    print(tag,[k for k,x in rows.items() if not x['allow']],flush=True)
assert result['source']==result['distribution']
for k,x in result['source'].items():
    if k!='1/grey':assert result['V'][k]==x
    else:assert result['V'][k]['allow'] and not x['allow']
    if k=='1/restore':assert not x['allow']and x['active']==['color: green']
    if k in ('1/release','1/other'):assert x['allow']
(dest/'state-transitions.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
PRESSURE80
```
