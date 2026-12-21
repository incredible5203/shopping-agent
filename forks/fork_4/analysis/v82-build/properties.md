# Product facts, approvals and state transitions

Start each [build replay](replay.md) in a clean checkout with new scratch space. Use the actual file separately for each path. The historical decision supplies all controls. The 20 suites cover 22 pinned results. For resampled CPU measurements check decisions, sample counts and time limits.

```bash
set -eo pipefail
prop=$(cat <<'PROP81'
from pathlib import Path
import sys,json,hashlib,subprocess,re
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v82-plan'
label,job=sys.argv[1:]
dest=root/'analysis/v82-build/out'
here=Path('/tmp/oro-f4-v1/v82-build/property')/label
path=root/('dist/agent.py' if label=='distribution' else 'agent.py')
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(x):
    raw=x.read_bytes()
    assert raw==subprocess.check_output(['git','show','e637cc0bcce8e5c32d5ad6f2d7a8f2d7061c61f9:'+str(x)])
    return raw
decision=json.loads(pinned(p/'out/verified.json'))
doc=pinned(p/'replay.md')
assert sha(doc)==decision['recipe']
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
env={}
scratch='v82-build/property/'+label+'/'+job
s=cells['common'].replace("assert base==(root/'agent.py').read_bytes()","assert len(base)==899976").replace("assert base==(root/'dist/agent.py').read_bytes()==subprocess","assert base==subprocess").replace('v82-study',scratch)
exec(s,env)
raw=path.read_bytes()
assert not path.is_symlink() and sha(raw)==decision['candidate']['sha'] and env['trial']('IKLY')==raw
gen=env['trial']
seen=[]
def actual(t):
    if t!='IKLY':return gen(t)
    b=path.read_bytes()
    assert b==raw
    seen.append(t)
    return b
env['trial']=actual
body=cells[job].replace('v82-study',scratch)
if job=='recheck':
    # Bootstrap the shared loader on v82. Keep the v81 control and the original dispatch grader.
    env['cells82']['conflicts']=env['cells82']['conflicts'].replace("raw=(lab/'replay.md')","raw=(root/'analysis/v82-build/replay.md')")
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
            assert r['delta']==median(r['ns']['IKLY'])-median(r['ns']['V'])<20000000
        (dest/('cpu-'+label+'.json')).write_bytes(f.read_bytes())
    else:assert prior==outcome,(label,job,n)
    checks[n]=sha(data)
assert len(checks)==(2 if job in ('grammar','recheck')else 1) and seen and path.read_bytes()==raw
(here/(job+'.ok')).write_text(json.dumps(checks))
print(job,len(checks),len(seen))
PROP81
)
property81(){
    local d=/tmp/oro-f4-v1/v82-build/property/$1
    mkdir -p "$d"
    if test -f "$d/$2.ok";then return 0;fi
    if python3 -IB - "$1" "$2" <<< "$prop" > "$d/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -7 "$d/$2.log"|cut -c1-168; return 1;fi
}
export prop
export -f property81
for job in grammar approval search binding speech stores holdout decision revision clock finance archive originators pronouns amounts notices permutations builders unseen recheck; do for label in source distribution;do echo "$label" "$job";done;done | xargs -P 3 -n2 bash -c 'property81 "$0" "$1"'
```


```bash
python3 -IB - <<'AGG81'
from pathlib import Path
import hashlib,json
root=Path('forks/fork_4')
p=root/'analysis/v82-plan/out'
z=root/'analysis/v82-build/out'
base=Path('/tmp/oro-f4-v1/v82-build/property')
def read(p):return json.loads(p.read_bytes())
def sha(data):return hashlib.sha256(data).hexdigest()
decision=read(p/'verified.json')
jobs='grammar approval search binding speech stores holdout decision revision clock finance archive originators pronouns amounts notices permutations builders unseen recheck'.split()
reports={}
for label,name in [('source','agent.py'),('distribution','dist/agent.py')]:
    record={}
    for k in jobs:
        checks=read(base/label/(k+'.ok'))
        assert len(checks)==(2 if k in ('grammar','recheck') else 1)
        for path,h in checks.items():
            assert h==sha((p/path).read_bytes())==decision['evidence'][path]
        record[k]=checks
    assert len({path for d in record.values()for path in d})==22
    pin=sha((root/name).read_bytes())
    assert pin==decision['candidate']['sha']
    reports[label]=dict(path=str(root/name),sha=pin,checks=record)
assert reports['source']['checks']==reports['distribution']['checks']
(z/'properties.json').write_text(json.dumps(reports,sort_keys=True,indent=2)+'\n')
print({k:sorted(r)for k,r in record.items()})
AGG81
```

## Independent merchants

Use four different stores in normal, mixed and three-step runs. Change the task order twice. Compare reported speech, an independent approval, withdrawal, conditional replies and multiple live fields.

```bash
set -euo pipefail
extra82=$(cat <<'FRESHSTORES82'
from pathlib import Path
from itertools import product
from collections import Counter
import json,sys,hashlib,copy,random
from unittest.mock import patch
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v82-build'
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
    src=root/({'V':'agent_v81.py','source':'agent.py','distribution':'dist/agent.py'}[tag])
    raw=src.read_bytes()
    assert sha(raw)==('ed0ae5cd4b38b5672b799a20dee890e306a7f28a4c02943823f194ad3d9a65ad' if tag=='V'else 'c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef')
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
cmp forks/fork_4/analysis/v82-build/out/fresh-stores-{source,distribution}.json
```

## State transitions

Capture the approved state at the purchase boundary. Copy the fields before each probe. The pressure variants add many constraints or row keys directly. This checks the basket predicate and its inputs. Live ingestion may discard keys. Exercise one to three owners and repeat every predicate call.

```bash
python3 -IB - <<'PRESSURE82'
from pathlib import Path
import copy,itertools,json,hashlib,sys,re
from unittest.mock import patch
root=Path('forks/fork_4')
dest=root/'analysis/v82-build/out'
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
for tag,name,pin in [('V','agent_v81.py','ed0ae5cd4b38b5672b799a20dee890e306a7f28a4c02943823f194ad3d9a65ad'),('source','agent.py','c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef'),('distribution','dist/agent.py','c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef')]:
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
assert result['V']==json.loads((root/'analysis/v81-build/out/state-transitions.json').read_bytes())['source']
(dest/'state-transitions.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
PRESSURE82
```

## Additional questions, amounts and receipts

Check the actual actions of both files under customer messages, punctuation changes and notification replies. Inspect the cart response and the initial stock. The store returns a synthetic acknowledgment for a purchase. It has no stock mutation feed.

```bash
python3 -IB - <<'ENDPOINTS82'
from pathlib import Path
import copy,itertools,json,hashlib,sys
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
dest=root/'analysis/v82-build/out'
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
for tag,name,pin in [('V','agent_v81.py','ed0ae5cd4b38b5672b799a20dee890e306a7f28a4c02943823f194ad3d9a65ad'),('source','agent.py','c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef'),('distribution','dist/agent.py','c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef')]:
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
```
