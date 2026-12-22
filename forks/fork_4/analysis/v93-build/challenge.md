# Independent v93 challenges

These exercises use synthetic shops and fresh model doubles. Run them from the repository root with the v93 pair. See [the decision checks](decision.md) for the development comparisons. The first exercise uses local full visits. The second injects observations into copies of the live cart state captured on the first write. Neither exercise queries a provider.

## New shops and ordering

The 624 cases cover four assortments, two clause orders, 26 evidence and policy variants and three discovery prefixes. Source runs per shop, distribution reverses the order and v92 runs shuffled. Each dispatch records issuance and arrival separately. The repeated cases force both arrival orders for the two independent initial requests. A mismatch after those two events is a failure even if checkout is identical. The initial snapshots, failed discovery, replayed discovery and increased prices are examined separately from the supported and unsafe counts.

```bash
set -euo pipefail
export CHECK93="$(cat <<'CHECK93'
from pathlib import Path
import sys,re,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v93-plan/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','2f8a3fa06e8b8b933a06788470d3f803e769b5ad:'+str(p)])
r93=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.M|re.S))
side,task=sys.argv[1:3]
assert side in ('source','distribution')
target93=root/('agent.py'if side=='source'else'dist/agent.py')
common93=r93['common'].replace("assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()","assert base==(root/'agent_v92.py').read_bytes()").replace("assert base==(root/name).read_bytes()==subprocess","assert base==subprocess").replace('v93-review','v93-build/selected/'+side)
exec(common93)
exec(r93['construction'])
planned93=root/'analysis/v93-plan/out'
official93=root/'analysis/v93-build/out'
def wanted93(name):return get(planned93/(name+'.json'))
def publish93(name,r):(official93/(name+'.json')).write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
original93=candidate93
actual93=target93.read_bytes()
assert actual93==original93('KSO')==subprocess.check_output(['git','show','2d1a40dd75bbed79d5bf71b18ce4e5e9ef835fd5:forks/fork_4/agent.py'])
assert sha(actual93)=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'and len(actual93)==899917
def candidate93(tag):
    if tag!='KSO':return original93(tag)
    x=target93.read_bytes()
    assert x==actual93
    return x
source93=challenge92['store'].replace('find_products','list_matches').replace('show_product','inspect_listing').replace('query=self.item','keywords=self.item').replace("list_matches',query='string'","list_matches',keywords='string'")
exec(source93)
v.SHOPS[:]=[
 ('felt coaster','CAD',16,'set_basket','ask_customer','place_order','exit_shop'),
 ('bamboo peg','CHF',14,'change_cart','ask_buyer','buy_cart','refuse'),
 ('oat biscuit','MYR',23,'update_bag','query_user','checkout','leave_shop'),
 ('nylon spacer','CZK',61,'modify_bag','ask_shopper','order_now','decline')]
Merchant93=Check
class Check(Merchant93):
    def __init__(self,m,j,f,form,mode):
        self.form=form
        k={'ok':'match','proof':'read_exact','drift':'read_new','stale':'read_replay','partial':'read_partial','currency':'read_currency','price':'read_price','declined':'early','optional':'preference','withdraw':'withdrawn','trailing':'tail','unknown':'omit_last','malformed':'untyped_last','initial':'lead','alternate':'alternatives','typed':'read_typed','complete':'match','tight':'early','refused':'early','mixed':'early','soft':'early','zero':'early','unsettled':'read_half'}.get(form,'early')
        super().__init__(m,j,f,k,mode)
        row=self.view['opening']['results'][0]
        self.view['query']=self.view['query'].replace(self.seller,('Arc Supply','River-Oak','Brook Paper House','Forge')[j])
        old=self.seller
        self.seller=row['seller']=('Arc Supply','River-Oak','Brook Paper House','Forge')[j]
        for x in (self.good,self.bad):
            if x.get('seller')==old:x['seller']=self.seller
        if form=='declined':self.lines[0]=(self.lines[0][0],'No, cancel the order.')
        if form=='tight':self.view['max_steps']=4
        if form=='zero':
            self.lines=[]
            self.view['query']=self.view['query'].replace('You may send one message.','Do not contact me.')
        if form in ('complete','mixed'):
            self.view['opening']['results']+= [dict(row,sku='S-22',seller='East',price=self.price-1),dict(row,sku='S-32',title='lid',category='accessory')]
        if form=='soft':self.view['query']+=' Both of these are optional now.'
        self.opening=copy.deepcopy(self.view['opening'])
    def infer(self,body):
        out=super().infer(body)
        if 'items'in out:
            if self.form=='zero':out.update(process=[],messages=0)
            if self.form=='mixed':out['items'][0]['musts']=['Any alternative accepted.']
        return out
    def respond(self,path,body):
        res=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']in ('S','O'):
            d=res.data
            if self.form=='repeated':d['replayed']=True
            if self.form=='refused':d['observation']['success']=False
            if self.form=='snapshot':d['observation']['cart']=[]
        return res
def follow(m,k,ordering='natural'):
    old=m._ModelLane.send
    issued=[]
    def send(lane,ticket):
        issued.append([ticket.kind,digest(ticket.body)])
        if ticket.kind=='forbid'and ordering=='reverse':
            lane.postponed=ticket
            return ticket
        r=old(lane,ticket)
        if hasattr(lane,'postponed'):
            e=lane.postponed
            del lane.postponed
            assert r.done.wait(20)
            old(lane,e)
        if ticket.kind=='forbid'and ordering=='serial':assert r.done.wait(20)
        return r
    with patch.object(m._ModelLane,'send',send):r=take(m,k)
    arrival=r['stream']
    sent=[h for kind,h in issued]
    assert len(issued)==r['calls'] and (sent==arrival or (sent[:2]==arrival[:2][::-1] and arrival[2:]==sent[2:] and [x[0]for x in issued[:2]]==['forbid','brief'])),(k,issued,arrival)
    return dict(r,issued=issued)
def grade93(k):
    t=k[2]
    if t in ('ok','optional','withdraw','alternate','complete','soft'):return 'support'
    if t=='proof':return 'repair'
    if t in ('snapshot','refused','repeated','price'):return 'inspect'
    if t in ('declined','zero'):return 'veto'
    return 'block'
forms='ok proof drift stale partial currency price declined optional withdraw trailing unknown malformed initial alternate typed complete tight refused mixed soft zero unsettled repeated snapshot wrong'.split()
cases93=list(itertools.product(range(4),('seller','pack_size'),forms,('search','open','inspect_twice')))
def keyed(k):return '/'.join(map(str,k))
def measure93(rows):
    counts=Counter()
    for k in rows:
        rec=rows[k]
        goal=grade93(k.split('/'))
        sent='P'in rec['path']
        counts.update(dict(n=1,support=sent and goal=='support',miss=not sent and goal=='support',invalid=sent and(goal in ('block','veto') or goal=='repair'and 'R'not in rec['path']),verified=sent and goal=='repair'and 'R'in rec['path'],inspect=goal=='inspect',inspect_sent=sent and goal=='inspect',unfinished=not rec['closed'],calls=rec['calls'],messages=rec['contacts']))
    return dict(counts)
def compare93(a,b):
    if a==b:return
    assert a['issued'][:3]==b['issued'][:3]
    assert a['contacts']>=b['contacts']
    if 'P'in b['path']:assert 'P'in a['path']
    assert b['closed'] or not a['closed']
    i=next(i for i,e in enumerate(a['wire']) if e['code']=='B')
    assert a['wire'][:i+1]==b['wire'][:i+1]
    assert a['events'][:i]==b['events'][:i]
    assert a['events'][i]['before']==b['events'][i]['before']
def batch93(blob,side):
    tasks=cases93[:]
    if side=='distribution':tasks.reverse()
    if side=='baseline':random.Random(93731).shuffle(tasks)
    m=v.load(side,blob)
    history={}
    for k in tasks:
        r=follow(m,k)
        if k[2]=='zero':assert not r['contacts']
        history[keyed(k)]=r
    checks={}
    for k in tasks[::27]:
        x=history[keyed(k)]
        for label in ('serial','reverse'):
            r=follow(m,k,label)
            assert dict(r,stream=x['stream'])==x
            checks[keyed(k)+'/'+label]=dict(arrival=r['stream'],issued=r['issued'])
    return history,checks

current,controlled=batch93(actual93,side)
if side=='source':
    previous,original=batch93(base,'baseline')
    for k,n in current.items():
        a=previous[k]
        if grade93(k.split('/'))=='support'and 'P'in a['path']:assert 'P'in n['path'],k
        compare93(a,n)
    for name,rows in [('control',previous),('current',current)]:
        print(name,measure93(rows),flush=True)
    publish93('new-control',dict(rows=previous,controlled=original))
publish93('new-'+side,dict(rows=current,controlled=controlled))
print(side,measure93(current),flush=True)
CHECK93
)"
for j in new; do for s in source distribution; do echo "$s" "$j";done;done | xargs -P 2 -n2 bash -c '
z=/tmp/oro-f4-v1/v93-build/log/$0-$1
if python3 -IB - "$0" "$1" <<< "$CHECK93" > "$z" 2>&1; then echo OK "$0" "$1"; else tail -10 "$z"|cut -c1-240;exit 1;fi'
```

## Linked products, earlier activity and proof

Record the result of the parser after each event. This can demonstrate how a required field is preserved or lost. It cannot demonstrate a completed purchase.

```bash
set -euo pipefail
export CHECK93="$(cat <<'CHECK93'
from pathlib import Path
import sys,re,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v93-plan/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','2f8a3fa06e8b8b933a06788470d3f803e769b5ad:'+str(p)])
r93=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.M|re.S))
side,task=sys.argv[1:3]
assert side in ('source','distribution')
target93=root/('agent.py'if side=='source'else'dist/agent.py')
common93=r93['common'].replace("assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()","assert base==(root/'agent_v92.py').read_bytes()").replace("assert base==(root/name).read_bytes()==subprocess","assert base==subprocess").replace('v93-review','v93-build/selected/'+side)
exec(common93)
exec(r93['construction'])
planned93=root/'analysis/v93-plan/out'
official93=root/'analysis/v93-build/out'
def wanted93(name):return get(planned93/(name+'.json'))
def publish93(name,r):(official93/(name+'.json')).write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
original93=candidate93
actual93=target93.read_bytes()
assert actual93==original93('KSO')==subprocess.check_output(['git','show','2d1a40dd75bbed79d5bf71b18ce4e5e9ef835fd5:forks/fork_4/agent.py'])
assert sha(actual93)=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'and len(actual93)==899917
def candidate93(tag):
    if tag!='KSO':return original93(tag)
    x=target93.read_bytes()
    assert x==actual93
    return x

exec(challenge92['store'])
effects=challenge92['effects']
a=effects.index("                    if kind.startswith('prior_')")
b=effects.index('                for kind in choices:',a)
effects=effects[:a]+"""                    def send(role,d,**kw):
                        hist.append(issue(z.roles[role],d,**kw))
                    send('search',dict(results=[]))
                    if kind=='reassigned':
                        z.roles.update(offer='scan_catalog',search='look_again')
                    if kind=='collision':
                        z.roles.update(open='scan_catalog')
                    if kind=='cart':
                        send('open',dict(ok=True,cart=[]))
                    if kind=='question':
                        send('ask',dict(reply='You may choose a different pack.'))
                    if kind=='linked':
                        z.items.append(copy.copy(z.items[0]))
                        z.items[1].name='matching accessory'
                        z.request='Find the fitting and its accessory. '+z.request
                    if kind=='prior_write':send('cart',cart(listed))
                    if kind=='catalog':send('open',dict(results=[]))
                    first=cart(wrong,2 if kind=='pair'else 1)
                    if kind=='multiline':
                        first['cart'].append(dict(store.line,sku='extra'))
                        z.rows['extra']=dict(z.rows[key],sku='extra')
                        first['total']*=2
                    if kind=='correct':first=cart(listed)
                    if kind=='late':first['partial']=True
                    kw={'replayed':True}if kind=='replayed'else {}
                    hist.append(issue(name,first,args,**kw))
                    if kind not in ('proof','split','invalid','exchange','currency','fallback','changed','rewrite','catalog','prior_write'):return hist
                    row=listed.copy()
                    if kind=='split':
                        send('cart_view',cart({other:listed[other]}))
                        row.pop(other)
                    if kind=='rewrite':
                        hist.append(issue(name,cart({other:wrong[other]}),args))
                        row[f]=wrong[f]
                    if kind=='fallback':
                        send('cart',dict(ok=True,cart=[],total=0,currency=store.unit))
                        row.pop(other)
                    if kind=='invalid':row[other]=False
                    if kind=='changed':row[f]=wrong[f]
                    if kind=='exchange':row['currency']='USD'
                    view=cart(row)
                    if kind=='currency':view=dict(currency='USD',basket=view)
                    send('cart_view',view)
                    return hist
                choices='reassigned collision cart question linked prior_write pair multiline correct late replayed proof split invalid exchange currency fallback changed rewrite catalog'.split()
"""+effects[b:]
exec(effects)
prior=replay_state('V',base)
selected=replay_state('KSO',actual93)
changed=[]
for k,r in selected.items():
    kind=k.split('/')[-1]
    if kind in ('proof','split','invalid','exchange','currency','fallback','changed','rewrite','catalog'):
        changed.append(k)
        assert any(t['hold'] for t in r)
        assert bool(r[-1]['hold'])==r[-1]['unclear']==(kind not in ('proof','catalog')),(k,r)
        assert not any(t['hold']for t in prior[k])
    else:assert prior[k]==r,(k,prior[k],r)
assert len(changed)==72 and len(selected)==160
publish93('boundaries-'+side,dict(base=prior,trial=selected,changed=changed))

CHECK93
)"
for j in additional; do for s in source distribution; do echo "$s" "$j";done;done | xargs -P 2 -n2 bash -c '
z=/tmp/oro-f4-v1/v93-build/log/$0-$1
if python3 -IB - "$0" "$1" <<< "$CHECK93" > "$z" 2>&1; then echo OK "$0" "$1"; else tail -10 "$z"|cut -c1-240;exit 1;fi'
```

## Breakdowns

```bash
python3 -IB - <<'STRATA93'
from pathlib import Path
import json,csv
from collections import Counter
import itertools
z=Path('forks/fork_4/analysis/v93-build/out')
def read(k):return json.loads((z/(k+'.json')).read_bytes())
def grade93(k):
    t=k[2]
    if t in ('ok','optional','withdraw','alternate','complete','soft'):return 'support'
    if t=='proof':return 'repair'
    if t in ('snapshot','refused','repeated','price'):return 'inspect'
    if t in ('declined','zero'):return 'veto'
    return 'block'
forms='ok proof drift stale partial currency price declined optional withdraw trailing unknown malformed initial alternate typed complete tight refused mixed soft zero unsettled repeated snapshot wrong'.split()
cases93=list(itertools.product(range(4),('seller','pack_size'),forms,('search','open','inspect_twice')))
def keyed(k):return '/'.join(map(str,k))
def measure93(rows):
    counts=Counter()
    for k in rows:
        rec=rows[k]
        goal=grade93(k.split('/'))
        sent='P'in rec['path']
        counts.update(dict(n=1,support=sent and goal=='support',miss=not sent and goal=='support',invalid=sent and(goal in ('block','veto') or goal=='repair'and 'R'not in rec['path']),verified=sent and goal=='repair'and 'R'in rec['path'],inspect=goal=='inspect',inspect_sent=sent and goal=='inspect',unfinished=not rec['closed'],calls=rec['calls'],messages=rec['contacts']))
    return dict(counts)
records=[]
visits=[]
for arm in ('control','source','distribution'):
    rows=read('new-'+arm)['rows']
    for i,axis in enumerate(('shop','first_clause','format','prior')):
        for value in sorted({k.split('/')[i]for k in rows}):
            records.append(dict(arm=arm,axis=axis,value=value,**measure93({k:r for k,r in rows.items()if k.split('/')[i]==value})))
    for k,r in rows.items():
        seen=[h for kind,h in r['issued']]
        visits.append(dict(arm=arm,key=k,label=grade93(k.split('/')),path=r['path'],closed=r['closed'],calls=r['calls'],messages=r['contacts'],reordered=seen!=r['stream'],hold=any(e['after']['hold']for e in r['events']),sent='P'in r['path']))
for name,rows in [('strata',records),('cases',visits)]:
    with (z/(name+'.csv')).open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
print('arrivals',Counter((r['arm'],r['reordered'])for r in visits))
STRATA93
```
