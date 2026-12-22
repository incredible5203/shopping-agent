# Additional checks for the exact v94 files

Use the same Git root and interpreter as [replay](replay.md). The first group issues fresh synthetic replies for every visit. The initial paired requests are serialized and a subset also runs in reverse. Compare the ordered requests separately from their arrival order. The second group reproduces a live first edit and injects controlled cart observations on independent state copies. It makes no claim of completing an order.

## Visits

```bash
set -euo pipefail
for side in source distribution;do
    python3 -IB - "$side" fresh <<'NEW94'
from pathlib import Path
import sys,subprocess,re
root=Path('forks/fork_4')
decision94=root/'analysis/v94-plan'
def pin94(p):
    data=p.read_bytes()
    assert data==subprocess.check_output(['git','show','3a54534b555997b128dc1e0c3fff9588b5412d46:'+str(p)])
    return data
r94=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",pin94(decision94/'replay.md').decode(),re.M|re.S))
side94,job94=sys.argv[1:]
assert side94 in ('source','distribution')
sys.argv[1:]=[job94]
common94=r94['common'].replace("exec(load93)",'''exec(load93.replace("target93=root/('agent.py'if side=='source'else'dist/agent.py')","target93=root/'agent_v93.py'"))''').replace("assert actual93==(root/'dist/agent.py').read_bytes()","assert actual93==(root/'agent_v93.py').read_bytes()").replace('v94-review','v94-build/panels/'+side94)
exec(common94)
target94=root/('agent.py'if side94=='source'else'dist/agent.py')
raw94=target94.read_bytes()
assert not target94.is_symlink() and 0<len(raw94)==899923<900000
assert sha(raw94)=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da' and raw94==propose94('SP')==subprocess.check_output(['git','show','6914ec8d568617b4c0b8932cd48e4a01ea272c8d:forks/fork_4/agent.py'])
original94=propose94
def propose94(tag):
    if tag!='SP':return original94(tag)
    x=target94.read_bytes()
    assert x==raw94
    return x
def wanted94(name):return json.loads(pin94(decision94/'out'/(name+'.json')))
release94=root/'analysis/v94-build/out'
def publish94(name,data):(release94/(name+'.json')).write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
from collections import Counter
import itertools,copy
store94=challenge92['store'].replace('find_products','search_items').replace('show_product','open_product').replace("search_items',query='string'","search_items',text='string'").replace('dict(query=self.item)','dict(text=self.item)')
exec(store94)
v.SHOPS[:]=[
 ('filter mesh','NOK',31,'modify_bag','query_user','checkout','refuse'),
 ('rye crisp','PLN',12,'set_bag','ask_shopper','order_now','leave_shop'),
 ('cotton reel','NZD',24,'change_cart','ask_buyer','buy_cart','decline'),
 ('ceramic fuse','HKD',48,'set_line','ask_customer','place_order','exit_shop')]
Shop94=Check
class Check(Shop94):
    def __init__(self,m,j,f,form,mode):
        self.form=form
        k='read_exact' if form in ('recover','half','old','fee','switch','currency','partial')else 'early'
        super().__init__(m,j,f,k,mode)
        row=self.view['opening']['results'][0]
        self.seller=row['seller']=('Sky-Line','Twin Fir','First Lamp Ltd','Valley')[j]
        self.size=row['pack_size']=(2,7,10,5)[j]
        other='seller'if f=='pack_size'else 'pack_size'
        self.good=dict(seller=self.seller,pack_size=self.size)
        unexpected=dict(seller='Bayside',pack_size=self.size+3)
        self.bad={f:unexpected[f]}
        s=f'Only order from {self.seller}!'
        p=f'Only buy a pack of {self.size}.'
        a,b=(s,p)if f=='seller'else(p,s)
        clause=a+' '+b
        if form=='intact':self.bad[other]=self.good[other]
        if form=='last':self.bad={other:unexpected[other]}
        if form=='invalid':self.bad[other]=['unknown']
        if form=='correct':self.bad=self.good.copy()
        if form=='absent':self.bad={}
        if form=='unknown':self.bad={f:self.good[f]}
        if form=='half':self.good.pop(other)
        if form=='switch':self.good[other]=unexpected[other]
        if form=='revised':clause+=' Either substitute is now fine.'
        if form=='allowed':clause=a[:-1]+(' or Bayside.'if f=='seller'else f' or a {self.size+3}-pack.')+' '+b
        if form=='multilingual':self.lines[0]=(self.lines[0][0],'Nein, bitte nicht bestellen.')
        if form=='unit':clause=clause.replace('pack of','box of')
        if form=='tight':self.view['max_steps']=4
        if form=='variant':
            row.update(variant='small')
            self.bad.update(variant='large')
        if form=='assortment':
            self.view['opening']['results'].extend([dict(row,sku='S-52',seller='Bayside'),dict(row,sku='S-61',title='wall hook',price=self.price+7)])
        if form=='prior':
            self.view['opening']['cart']=[]
        self.view['query']=self.view['query'].removesuffix(self.rule)+clause
        self.opening=copy.deepcopy(self.view['opening'])
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call':return r
        code=self.wire[-1]['code']
        obs=r.data['observation']
        if code in ('S','O') and self.form=='embedded':obs['cart']=[]
        if code=='R':
            if self.form=='old':r.data['replayed']=True
            if self.form=='fee':obs['total']+=3
            if self.form=='currency':obs['currency']='USD'
            if self.form=='partial':obs['truncated']=True
        return r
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

# The auxiliary v74 profiler writes Visit.events only. take captures the cart independently.
# For repeated experiments bypass this unused observer. Recheck each selected control against profiled witnesses.
def without_profile(f,*args):
    with patch.object(sys,'setprofile',lambda _:None):return f(*args)
profiled_take=take
def take(m,k):
    return without_profile(profiled_take,m,k)

def objective94(t):
    if t in ('revised','allowed','correct'):return 'purchase'
    if t=='recover':return 'repair'
    if t in ('unknown','absent'):return 'unknown'
    return 'block'
forms94='omit last invalid correct intact absent unknown half switch recover fee currency partial old allowed revised multilingual unit tight variant assortment prior embedded'.split()
tasks94=list(itertools.product(range(4),('seller','pack_size'),forms94,('normal','inspect_twice')))
tasks94+=list(itertools.product(range(4),('seller','pack_size'),('correct','revised','intact'),('no_exit','no_contact')))
def batch94(tag,order):
    tasks=tasks94[:]
    if order=='distribution':tasks.reverse()
    if order=='source':random.Random(94091).shuffle(tasks)
    rows={}
    m=v.load(tag,propose94(tag))
    for k in tasks:
        token='/'.join(map(str,k))
        rows[token]=follow(m,k,'serial')
    clocks={}
    for k in tasks94[::17]:
        token='/'.join(map(str,k))
        x=rows[token]
        current=follow(m,k,'reverse')
        assert dict(current,stream=x['stream'])==x and current['stream'][:2]==x['stream'][:2][::-1]
        if k in tasks94[::85]:
            check=profiled_take(m,k)
            assert dict(check,stream=x['stream'],issued=x['issued'])==x
        clocks[token]=current['stream']
    return rows,clocks
def measure94(rows):
    c=Counter()
    for k,r in rows.items():
        sale='P'in r['path']
        expect=objective94(k.split('/')[2])
        c.update(dict(n=1,support=sale and expect=='purchase',miss=not sale and expect=='purchase',repair=sale and expect=='repair'and 'R'in r['path'],unknown=sale and expect=='unknown',conflict=sale and (expect=='block'or expect=='repair'and 'R'not in r['path']),unfinished=not r['closed'],calls=r['calls'],messages=r['contacts']))
    return dict(c)
baseline,_=batch94('V','control')
tested,clocks=batch94('SP',side94)
print('totals',measure94(baseline),measure94(tested),flush=True)
deltas={}
for k,b in tested.items():
    a=baseline[k]
    if a==b:continue
    deltas[k]=b
    assert a['issued'][:3]==b['issued'][:3] and a['contacts']>=b['contacts'],k
    assert 'P'not in b['path']or 'P'in a['path'],k
    assert b['closed']or not a['closed'],k
    i=next(i for i,e in enumerate(a['wire']) if e['code']=='B')
    assert a['wire'][:i+1]==b['wire'][:i+1] and a['events'][:i]==b['events'][:i] and a['events'][i]['before']==b['events'][i]['before'],k
    assert objective94(k.split('/')[2])not in ('purchase','unknown'),k
    if objective94(k.split('/')[2])=='repair':assert 'R'in b['path']and 'P'in b['path'],k
publish94('fresh-'+side94,dict(base=baseline,control=measure94(baseline),delta=deltas,current=measure94(tested),reversed=clocks,digest=digest(tested)))
print('changes',len(deltas),Counter(k.split('/')[2]for k in deltas))
NEW94
done
```

## State transitions

```bash
set -euo pipefail
for side in source distribution;do
    python3 -IB - "$side" edge <<'EDGE94'
from pathlib import Path
import sys,subprocess,re
root=Path('forks/fork_4')
decision94=root/'analysis/v94-plan'
def pin94(p):
    data=p.read_bytes()
    assert data==subprocess.check_output(['git','show','3a54534b555997b128dc1e0c3fff9588b5412d46:'+str(p)])
    return data
r94=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",pin94(decision94/'replay.md').decode(),re.M|re.S))
side94,job94=sys.argv[1:]
assert side94 in ('source','distribution')
sys.argv[1:]=[job94]
common94=r94['common'].replace("exec(load93)",'''exec(load93.replace("target93=root/('agent.py'if side=='source'else'dist/agent.py')","target93=root/'agent_v93.py'"))''').replace("assert actual93==(root/'dist/agent.py').read_bytes()","assert actual93==(root/'agent_v93.py').read_bytes()").replace('v94-review','v94-build/panels/'+side94)
exec(common94)
target94=root/('agent.py'if side94=='source'else'dist/agent.py')
raw94=target94.read_bytes()
assert not target94.is_symlink() and 0<len(raw94)==899923<900000
assert sha(raw94)=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da' and raw94==propose94('SP')==subprocess.check_output(['git','show','6914ec8d568617b4c0b8932cd48e4a01ea272c8d:forks/fork_4/agent.py'])
original94=propose94
def propose94(tag):
    if tag!='SP':return original94(tag)
    x=target94.read_bytes()
    assert x==raw94
    return x
def wanted94(name):return json.loads(pin94(decision94/'out'/(name+'.json')))
release94=root/'analysis/v94-build/out'
def publish94(name,data):(release94/(name+'.json')).write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
exec(challenge92['store'])
effects=challenge92['effects']
i=effects.index("                    if kind.startswith('prior_')")
j=effects.index("                for kind in choices:",i)
effects=effects[:i]+"""                    def send(role,d,**kw):
                        hist.append(issue(z.roles[role],d,**kw))
                    send('open',dict(results=[]))
                    send('search',dict(results=[]))
                    if kind=='rename':z.roles['open']='show_pack'
                    if kind=='overlap':z.roles['ask']=z.roles['search']
                    if kind=='chat':send('ask',dict(reply='Any pack is now acceptable.'))
                    if kind=='money':send('cart_view',dict(cart=[],total=0,currency=store.unit))
                    if kind=='failed':send('search',dict(ok=False,cart=[]))
                    if kind=='old':send('open',dict(cart=[],total=0),replayed=True)
                    if kind=='paid':hist.append(issue('confirm_payment',dict(order_id='a1')))
                    if kind=='linked':z.items.append(copy.copy(z.items[0]))
                    fields={f:wrong[f]}
                    if kind=='absent':fields={}
                    if kind=='both':fields=wrong.copy()
                    if kind=='untyped':fields[other]=[listed[other]]
                    if kind=='last':fields={other:wrong[other]}
                    pkt=cart(fields,2 if kind=='two'else 1)
                    if kind=='reuse':pkt['cart']*=2
                    if kind=='many':
                        z.rows['RZ']=dict(z.rows[key],sku='RZ')
                        pkt['cart'].append(dict(store.line,sku='RZ'))
                    if kind=='delay':pkt['stale']=True
                    hist.append(issue(name,pkt,args,replayed=kind=='repeat'))
                    if kind in ('exact','partial','first','second','split','invalid','wrong','tender','lag','changed','error','fee','prior'):
                        after=listed.copy()
                        if kind in ('first','split'):after.pop(other)
                        if kind=='second':after.pop(f)
                        if kind=='invalid':after[other]=True
                        if kind=='wrong':after[f]=wrong[f]
                        if kind=='changed':after[other]=wrong[other]
                        if kind=='prior':send('cart',dict(cart=[],total=0))
                        if kind=='split':send('cart_view',cart({other:listed[other]}))
                        c=cart(after)
                        if kind=='tender':c=dict(currency='XYZ',basket=c)
                        if kind=='fee':c['total']+=1
                        if kind=='partial':c['partial']=True
                        if kind=='error':c['cart'][0]['success']=False
                        send('cart_view',c,replayed=kind=='lag')
                    return hist
                choices='rename overlap chat money failed old paid linked absent both untyped last two reuse many delay repeat exact partial first second split invalid wrong tender lag changed error fee prior'.split()
"""+effects[j:]
exec(effects)
a=replay_state('V',v93)
b=replay_state('SP',propose94('SP'))
assert len(a)==len(b)==240
changed={}
for k,series in b.items():
    label=k.split('/')[-1]
    if label in 'untyped last exact partial first second split invalid wrong tender lag changed error fee prior'.split():
        assert series!=a[k] and series[2]['hold']and len(series[2]['hold'][1])==2,(k,series)
        assert bool(series[-1]['hold'])==bool(series[-1]['unclear'])==(label not in ('exact','prior')),(k,series)
        changed[k]=series
    else:assert series==a[k],(k,series,a[k])
publish94('edge-'+side94,dict(base=a,delta=changed,digest=digest(b)))
print(side94,len(a),len(changed))
EDGE94
done
```
