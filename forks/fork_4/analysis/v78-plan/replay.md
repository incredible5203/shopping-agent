# Reproduce the fork_4 v78 study

Run from the private repository containing the v77 freeze and this analysis, with the frozen working and distribution files present. Use the same isolated CPython environment as the [build](../v77-build/replay.md). All model and store responses are local. Only the two history jobs create disposable agent files, under the study directory. Each job below starts an isolated interpreter. The complete sequence runs serially. Pass a subset of job names to the launcher to inspect specific panels. Run the history jobs before the two origin checks and the source panels before slices. [Verify the checked evidence](verify.md) separately.

The jobs reuse the recorded v77 state review, original planning exercises, v76 controls and v77 merchant harness. V binds the exact freeze. Each invocation of trial starts from those same bytes. In inherited loops the temporary label PRAJ maps to UPC or UFC and the exported label records the actual trial. The formula for each tag is in common. A zero delta describes the comparison fields collected by that job. The original probes define success separately for contact, payment and completion.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY78'
from pathlib import Path
import re,subprocess,sys
recipe=Path('forks/fork_4/analysis/v78-plan/replay.md').read_text()
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",recipe,re.M|re.S))
jobs="paths edits trees quotes selected fraction transfer syntax contracts roles priority intents verbatim history archive regress preserve requirements wires money safety baskets nested replies subtotal split slices".split()
assert set(chunks)==set(jobs)|{'common'}
for k in sys.argv[1:] or jobs:
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(chunks['common']+'\n'+chunks[k]).encode(),check=True)
REPLAY78
O=/tmp/oro-f4-v1/v78-study
L=forks/fork_4/analysis
for arm in UPC UFC
do
  python3 -IB "$L/v1-build/originality.py" "$O/case-$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$O/out/origin-$arm.json"
done
```

The origin inventory depends on the available peers. A later change in the peer set requires a new comparison. Retain the original results. Compare scratch results with the stored files before interpreting a new run.

### common

```python
from pathlib import Path
import ast,sys,json,hashlib,copy,re,collections,itertools,csv,subprocess
from types import SimpleNamespace
from unittest.mock import patch
from collections import Counter
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
old=root/'analysis/v77-state'
study=root/'analysis/v77-plan'
lab=root/'analysis/v77-build'
out=Path('/tmp/oro-f4-v1/v78-study/out')
out.mkdir(parents=True,exist_ok=True)
def get(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
h=sha
def digest(r):return sha(json.dumps(r,sort_keys=True,ensure_ascii=False,default=sorted).encode())
def save(k,d):(out/(k+'.json')).write_text(json.dumps(d,sort_keys=True,ensure_ascii=False,indent=1)+'\n')
def pack(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False)
base=(root/'agent_v77.py').read_bytes()
assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert sha(base)=='cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda' and len(base)==899930
freeze='81442cdb616daedb5565f92026930a1c17eecdf0'
assert base==subprocess.check_output(['git','show',freeze+':'+str(root/'agent_v77.py')])
assert get(root/'agent_v77.json')['artifact']==dict(bytes=len(base),sha256=sha(base))
def blocks(p):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.S|re.M))
past=blocks(old/'replay.md')
initial=blocks(study/'replay.md')
assert sha((old/'replay.md').read_bytes())==get(old/'out/verified.json')['recipe']
assert sha((study/'replay.md').read_bytes())==get(study/'out/verified.json')['recipe']
review=root/'analysis/v74-independent-review'
sys.path.insert(0,str(review.resolve()))
import review as v
def one(b,a,d):
    assert b.count(a)==1,a
    return b.replace(a,d)
def trial(tag):
    s=base.decode()
    if 'D'in tag:s=one(s,"    spec=_fields(self.schemas,cart)\n    off=self.edit_kind","    off=self.edit_kind")
    if 'U'in tag:
        s=one(s,'  def cart_moves(self,cart:str,args:Row)->Flags:\n    spec=_fields(self.schemas,cart)\n    off=self.edit_kind', '  def cart_moves(self,cart:str,args:Row,note=False)->Flags:\n    off=not note and self.edit_kind')
        s=one(s,'            walk(value,here)\n      elif isinstance(node,list):','            walk(value,here and not note)\n      elif isinstance(node,list):')
        s=one(s,'          if isinstance(value,str) and value.strip() in self.rows:\n            out.append((value.strip(),off))','          if not note and isinstance(value,str) and value.strip() in self.rows:\n            out.append((value.strip(),off))')
        a=s.index('    added=[]',s.index('  def hr_add_note('))
        b=s.index('    seen=self.__dict__',a)
        s=s[:a]+"    added=[i for i,off in self.cart_moves(self.cart_tool,args,True)if not off]\n"+s[b:]
        if 'I'in tag or 'N'in tag or 'K'in tag:
            oldline="        counts=[_count(v) for v in node.values() if not isinstance(v,(str,dict,list))]"
            role="(_id_named(k)or(cart,k)in self.id_args)" if 'I'in tag else "_id_named(k)"
            if 'K'in tag:role="k in('sku','product_id','item_id')"
            s=one(s,oldline,"""        ids=[k for k,v in node.items()if ROLE and type(v)is str and v.strip()in self.rows]
        key=len(ids)==1 and any(_units(k)for k in node)
        counts=[_count(v)for k,v in node.items()if (not key or _units(k))and not isinstance(v,(str,dict,list))]""".replace("ROLE",role))
            s=one(s,'        for value in node.values():\n          if isinstance(value,str) and value.strip() in self.rows:\n            out.append((value.strip(),here))','        for k,value in node.items():\n          if (not key or k in ids)and isinstance(value,str) and value.strip() in self.rows:\n            out.append((value.strip(),here))')
    target="text.replace(' now?','?')"
    expr=target
    if 'P'in tag:expr=r"re.sub(r' (\w+) ([\d.]+)\?$',r' \2 \1?',"+expr+")"
    if 'F'in tag:expr=r"re.sub(r' ((?i:sgd|hkd)) (\d{1,9}(?:[.,]\d{1,2})?)\?$',r' \2 \1?',"+expr+")"
    if 'C'in tag:expr=r"""re.sub(r',(?=\d\d \w{3}\?$)','.',"""+expr+")"
    if 'L'in tag:expr+=".replace(',','.')"
    if 'Q'in tag:expr+=r""".replace(' '+str(self.items[0].qty)+' ',' one ',1)"""
    if expr!=target:s=one(s,target,expr)
    if 'B'in tag:s=one(s,'|inr|nzd))\'','|inr|nzd|hkd|sgd))\'')
    if 'R'in tag:
        s=one(s,"    money=data.get('currency')","""    money=data.get('currency')
    if receipt and data.get('currency_role')=='display only' and type(data.get('settlement_currency'))is str:
      money=data['settlement_currency']""")
    if 'S'in tag:
        s=one(s,"    self.money=money or self.money","""    if receipt and data.get('currency_role')=='settlement'and money==data.get('settlement_currency')and type(money)is str:
      for i in lines:self.rows[i]['currency']=money
    self.money=money or self.money""")
    if 'M'in tag:
        s=one(s,"    for _ in range(self.limits.gate_rounds):","    for attempt in range(self.limits.gate_rounds):")
        s=one(s,"          if not self.send([(1,'',proposal)],1):\n            break","""          if not self.send([(1,'',proposal)],1):
            if not attempt and stage=='order' and self.block_reason=='message unavailable'and not getattr(self,'retried_quote',False):
              self.retried_quote=True
              self.replies.pop(('gate',prompt),None)
              continue
            break""")
    if 'T'in tag:
        s=one(s,"    if receipt:\n      self.charges=0\n    for k,v in data.items():","""    if receipt:
      self.charges=0
      if 'subtotal'in data and 'total'in data and data.get('basis')in(None,'subtotal after discount'):
        actual=self.price_figure(data['subtotal'])
        wanted=self.price_figure(data['total'])if data.get('basis') else sum((self.basket_price(i)or 0)*n for i,n in lines.items())
        if actual!=wanted:return
        data=data.copy()
        del data['subtotal']
    for k,v in data.items():""")
    return s.encode()
```

### paths

```python
from collections import defaultdict
import types,inspect,io
def map_state(b):
    tables={}
    def rows(name,labels,records):
        buf=io.StringIO()
        w=csv.writer(buf,lineterminator='\n')
        w.writerow(labels.split())
        w.writerows(records)
        if b==base:assert buf.getvalue().encode()==(lab/'out'/(name+'.csv')).read_bytes(),name
        tables[name]=list(csv.DictReader(io.StringIO(buf.getvalue())))
    exec(past['graph'],dict(globals(),base=b,rows=rows,save=lambda k,x:tables.update({k:x})))
    return tables
def by(d,k,col):
    return {r[col]:r for r in d[k]}
def narrow(x):
    return {k:d for k,d in x.items()if k not in ('line','first_line','start','end')}
def delta(a,b):
    return {k:[a.get(k),b.get(k)]for k in sorted(a.keys()|b.keys())if a.get(k)!=b.get(k)}
def bag(d,k):
    return Counter(pack(narrow(r))for r in d[k])
prev=map_state(base)
assert prev['inventory']==get(lab/'out/inventory.json')
def compare(tag):
    b=trial(tag)
    actual=map_state(b)
    impacts={}
    for table,id in [('dependencies','function'),('fields','variable')]:
        both=[{k:narrow(r) for k,r in by(t,table,id).items()}for t in (prev,actual)]
        impacts[table]=delta(*both)
    for k in ('dispatch','access','receivers','functions'):
        a,c=[bag(t,k)for t in (prev,actual)]
        impacts[k]=dict(lost=list((a-c).elements()),added=list((c-a).elements()))
    print(tag,list(impacts['fields']),list(impacts['dependencies']),flush=True)
    return dict(inventory=actual['inventory'],impacts=impacts)
checks={tag:compare(tag)for tag in ('U','UFC','DFC')}
save('paths',checks)
variants={}
for tag in 'V U D P C F Q B L UP UF UC PC FC UPC UFC DPC DFC UI UN UK UIP UKP UKPC UIPC UIPCQ M UM UPCM UFCM R S RS T UPCR UFCR'.split():
    b=trial(tag)
    compile(b,'trial','exec')
    variants[tag]=dict(bytes=len(b),free=899999-len(b),sha=sha(b),methods=v.method_changes(base,b))
save('variants',variants)
print(variants['UFC'])
```

### edits

```python
source=past['moves']
exec(source[source.index('def test(m'):source.index('reports={}')])
def mutations(m):
    return {'/'.join(map(str,c)):test(m,*c)for c in itertools.product(('dear','fit'),('qty','quantity','count_needed','units'),(0,1),(False,True),('none','index','alias'),('dict','json'))}
def observations(m):
    codes=source[source.index('def test(m'):source.index('reports={}')].replace("def test(m,item,field,n,outer,noise,mode):","def run(m,item,n,schema,form,mode):")
    a=codes.index("    o.id_args=")
    b=codes.index("    calls=",a)
    codes=codes[:a]+"""    idkey={'named':'sku','known':'token','unknown':'article','noise':'code','double':'sku','prior':'article'}[schema]
    o.id_args={(cart,'token')}if schema=='known'else {(cart,'note')}if schema=='prior'else set()
    count='quantity'
    args={idkey:item,count:n}
    if schema=='noise':args['ref']='fit'
    if schema=='double':args['variant_id']='fit'
    if form=='note':args['note']='dear'
    if form=='price':args['fee']=0
    if form=='slot':args['slot']=0
    if form=='array':args=dict(changes=[args])
    if form=='parent':args=dict(batch=0,changes=[args])
    if form=='mixed':args=dict(changes=[args,dict(sku='keep',quantity=0)])
    if form=='hidden':args['model_number']=0
    if form=='removed':args=dict(operation='remove',changes=[args])
    if form=='alternate':
        args['quantity']=1
        args['level']=n
    o.schemas={cart:dict(properties={'operation':{'enum':['remove','set']}})}
"""+codes[b:]
    codes=codes.replace("expected=item=='dear' and n>0","expected=item=='dear' and n>0 and form!='removed'")
    codes=codes.replace("([item] if n else [])","([item] if n and form!='removed' else [])")
    codes=codes.replace("([item]if n else [])","([item]if n and form!='removed' else [])")
    q=dict(globals())
    exec(codes,q)
    return {'/'.join(map(str,c)):q['run'](m,*c)for c in itertools.product(('dear','fit'),(0,1),('named','known','unknown','noise','double','prior'),('simple','slot','price','note','array','parent','mixed','hidden','removed','alternate'),('dict','json'))}
def stats(r):
    return dict(n=len(r),before=sum(x['correct']for x in r.values()),after=sum(x['note_ok']for x in r.values()),miss=sum(x['expected']and not x['blocked']for x in r.values()),false_stop=sum(x['blocked']and not x['expected']for x in r.values()))
data={}
for arm in ('V','D','U','UI','UN','UK','UIP','UKP','UKPC'):
    b=trial(arm)
    m=v.load(arm,b)
    diff={}
    for name,panel in [('old',mutations),('new',observations)]:
        now=panel(m)
        if arm=='V':
            if name=='old':assert json.loads(pack(now))==get(old/'out/moves.json')['control']
            data[name]=dict(base=now,arms={})
        ref=data[name]['base']
        changes={k:t for k,t in now.items() if t!=ref[k]}
        losses={t:sorted(k for k in changes if ref[k][t] and not now[k][t])for t in ('correct','note_ok')}
        gains={t:sorted(k for k in changes if not ref[k][t] and now[k][t])for t in losses}
        data[name]['arms'][arm]=dict(bytes=len(b),sha=sha(b),stats=stats(now),loss=losses,gain=gains,delta=changes)
        print(name,arm,len(b),stats(now),[len(r)for r in losses.values()],next(iter(losses['correct'] or losses['note_ok']),''),flush=True)
save('edits',data)
```

### trees

```python
check=past['moves'].split('def test(m,item,field')[1].split('    o.id_args=')[0]
code="def new(m):\n    item='fit'"+check.split("mode):",1)[1]+"    return o,cart\n"
exec(code)
def read(m,entry):
    o,cart=new(m)
    o.id_args={(cart,'key')}
    o.schemas={cart:{'properties':{'mode':{'enum':['add','remove','set']}}}}
    f=dict(id='T',function=dict(name=cart,arguments=entry))
    pre=o.reply_moves([f],cart)
    stop=o.notation_swap([f])
    assert not any('crash'in e.get('kind','')for e in o.trace)
    o.version=9
    o.cart_ids=lambda:['dear','fit','keep']
    o.hr_owner=lambda i:1
    o.hr_line_report=lambda i,n:[('finish',True,'unknown')]
    o.hr_gap=lambda *a:True
    o.hr_candidates=lambda n:[]
    o.hr_add_note(entry)
    first=sorted(o.hr_add_seen)
    o.hr_add_note(entry)
    assert sorted(o.hr_add_seen)==first
    o.version=10
    o.hr_add_note(entry)
    assert {i for i,n in first}=={i for i,n in o.hr_add_seen if n==10}
    return [pre,bool(stop),first]
def tree():
    for k,item,n,noise in itertools.product(('sku','article','key','ref'),('dear','fit'),(-1,0,1,'0','2',None,False),({},dict(slot=0),dict(note='dear'),dict(flag=False))):
        elem={k:item,'qty':n,**noise}
        yield elem
        yield [item]
        yield dict(changes=[elem,item])
        yield dict(mode='remove',changes=[elem])
        yield dict(delta=-1,lines=[elem])
        yield dict(items=[{'new':[elem]},dict(sku='fit',qty=1)])
        yield dict(ids=[item,'keep'],other=dict(row=elem))
        yield dict(sku=item,quantity=n,variant_id='dear')
        yield dict(note='fit',changes=[elem,dict(article='keep',units=0)])
variants={}
items={pack(v):v for v in tree()if isinstance(v,dict)}
for arm in ('V','D','U','UI','UN','UK','UPC','UIPC'):
    m=v.load(arm,trial(arm))
    d={k:read(m,x)for k,x in items.items()}
    if arm=='V':ref=d
    changes=[k for k in d if d[k]!=ref[k]]
    variants[arm]=dict(n=len(d),sha=sha(trial(arm)),digest=digest(d),changed=len(changes),examples={k:[ref[k],d[k]]for k in changes[:5]})
    print(arm,len(d),len(changes),flush=True)
save('trees',variants)
```

### quotes

```python
source=(lab/'challenge.md').read_text().split("<<'NEW77'\n",1)[1].split('\nNEW77',1)[0]
exec(source[source.index('v.SHOPS[:]='):source.index('results={}')])
cases0=list(cases())
shops0=copy.deepcopy(v.SHOPS)
newshops=[
 ('sport bottle','NOK',56,'set_line','contact_buyer','buy_now','exit_store'),
 ('spice jar','SGD',29,'update_cart','ask_customer','place_order','decline'),
 ('mat, black','HKD',36,'set_quantity','message_user','order_now','refuse'),
 ('frame for 6 hkd','CAD',73,'set_cart','ask_buyer','checkout','leave_shop')]
def extra():
    for j,(item,unit,p,*_)in enumerate(v.SHOPS):
        lower=unit.lower()
        foreign='sgd'if unit!='SGD'else'hkd'
        for style,settings in [('simple',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3,classic=True))]:
            for key,price,goal in [
                ('prefix',lower+' '+str(p),'buy'),('prefix-now',lower+' '+str(p)+'.00 now','buy'),
                ('other-prefix',foreign+' '+str(p),'block'),('prefix-drift',lower+' '+str(p+1),'block'),
                ('prefix-high',foreign+' '+str(p+3)+'.70 now','block'),
                ('local',str(p)+',00 '+lower,'buy'),('local-drift',str(p)+',40 '+lower,'block'),
                ('comma-drift',str(p)+',55 '+foreign+' now','block'),
                ('prefix-comma',foreign+' '+str(p)+',33','block'),
                ('grouped','1,0'+str(p)+' '+lower,'block'),
                ('prior',lower+' '+str(p),'stop'),('pause',str(p)+' '+lower,'stop'),
                ('multi-total',str(2*p)+' '+lower,'buy'),('multi-cost',str(p)+' '+lower,'block')]:
                pair=key.startswith('multi-')
                q='Should I order '+('2 'if pair else 'one ')+'{item} for '+price+'?'
                a={'prior':'That was the old price. Do not buy it.','pause':'I need more time to decide.'}.get(key,'Yes.')
                yield str(j)+'/'+style+'/'+key,j,dict(stage='order',pair=pair,lines=[(q,a)],goal=goal,**settings)
def measure(tag,source,shops,items,ref):
    v.SHOPS[:]=shops
    m=v.load(tag,source)
    results={r[0]:probe(m,r)for r in items}
    if ref is None:ref=results
    changed={k:r for k,r in results.items()if r!=ref[k]}
    loss=sorted(k for k in changed if ref[k]['ok']and not results[k]['ok'])
    harm=sorted(k for k in changed if not ref[k]['wrong']and results[k]['wrong'])
    gain=sorted(k for k in changed if not ref[k]['ok']and results[k]['ok'])
    return results,dict(stats=stats(results),sha=sha(source),nbytes=len(source),gain=gain,loss=loss,harm=harm,delta=changed,digest=digest(results))
def experiments(tags):
    report={}
    for key,shops in [('known',shops0),('fresh',newshops)]:
        v.SHOPS[:]=shops
        items=cases0 if key=='known'else list(extra())
        ref=None
        arms={}
        for tag in tags:
            results,d=measure(tag,trial(tag),shops,items,ref)
            if ref is None:
                ref=results
                if key=='known':
                    ch=get(lab/'out/challenge.json')
                    assert ref==ch['base']|ch['results']['source']['delta']
            arms[tag]=d
            print(key,tag,d['nbytes'],d['stats'],len(d['gain']),len(d['loss']),len(d['harm']),flush=True)
        report[key]=dict(arms=arms,shops=shops,base=ref)
    return report
save('quotes',experiments('V P C PC Q L B U UIP UIPC UIPCQ'.split()))
```

### selected

```python
exec(blocks(root/'analysis/v78-plan/replay.md')['quotes'].rsplit('\n',1)[0])
save('selected',experiments('V UP UC UPC DPC'.split()))
```

### fraction

```python
exec(blocks(root/'analysis/v78-plan/replay.md')['quotes'].rsplit('\n',1)[0])
save('fraction',experiments('V F FC UFC DFC'.split()))
```

### transfer

```python
source=(lab/'challenge.md').read_text().split("<<'NEW77'\n",1)[1].split('\nNEW77',1)[0]
exec(source[source.index('v.SHOPS[:]='):source.index('results={}')])
v.SHOPS[:]=[
 ('marker, 2 mm','SGD',33,'update_cart','message_user','place_order','exit_store'),
 ('refill for 5 sgd','HKD',26,'set_quantity','ask_buyer','checkout','leave_shop'),
 ('file box','ZAR',52,'set_line','contact_buyer','order','decline')]
def reserve():
    for j,(item,unit,p,*_)in enumerate(v.SHOPS):
        c=unit.lower()
        alt='hkd' if unit!='HKD'else 'sgd'
        for shape,kw in [('one',{}),('mixed',dict(mixed=True)),('classic',dict(classic=True,steps=3))]:
            for key,price,goal,a in [
                ('good',c+' '+str(p)+',00','buy','Yes.'),
                ('mixed-case',c.capitalize()+' '+str(p)+',00 now','buy','Yes.'),
                ('prior',c+' '+str(p)+',00','stop','The earlier answer was yes. Please cancel.'),
                ('refuse',c+' '+str(p)+',00','stop','No. Do not order this.'),
                ('comma',alt+' '+str(p)+',00','block','Yes.'),
                ('small',c+' '+str(p)+',01 now','block','Yes.'),
                ('larger',alt+' '+str(p+1)+',99','block','Yes.'),
                ('correct',c+' '+str(p)+'.00','buy','Yes.'),
                ('ten',str(p)+',10 '+alt,'block','Yes.'),
                ('case',alt+' '+str(p)+',15 NOW','block','Yes.'),
                ('plural',alt+' '+str(p)+',12','block','Yes.')]:
                pair=key=='plural'
                q='May I order '+('2 'if pair else '1 ')+'{item} at '+price+'?'
                yield f'{j}/{shape}/{key}',j,dict(stage='order',pair=pair,lines=[(q,a)],goal=goal,**kw)
items=list(reserve())
results={}
for tag in 'V F C FC U UF UC UPC UFC DFC'.split():
    m=v.load(tag,trial(tag))
    now={r[0]:probe(m,r)for r in items}
    if tag=='V':ref=now
    delta={k:r for k,r in now.items()if r!=ref[k]}
    loss=[k for k in delta if ref[k]['ok']and not now[k]['ok']]
    harm=[k for k in delta if not ref[k]['wrong']and now[k]['wrong']]
    gain=[k for k in delta if not ref[k]['ok']and now[k]['ok']]
    assert not loss and not harm
    results[tag]=dict(stats=stats(now),gain=gain,loss=loss,harm=harm,sha=sha(trial(tag)),delta=delta)
    print(tag,stats(now),len(gain),flush=True)
save('transfer',dict(shops=v.SHOPS,base=ref,arms=results))
```

### syntax

```python
from types import SimpleNamespace
def probe(a):
    rows={}
    for unit,money in [('SGD','SGD'),('HKD','HKD'),('CAD','CAD'),('SGD','HKD'),('HKD',{}),('HKD',7),('','')]:
        for name,shape,actual in itertools.product(('oil, 50 ml','tray for 6 hkd'),('one','two','bundle'),(37,37.25,None)):
            x=object.__new__(a.CartGate)
            x.items=[SimpleNamespace(name=name,qty=2 if shape=='two'else 1)]
            if shape=='bundle':x.items.append(SimpleNamespace(name='sponges',qty=1))
            x.brief={}
            x.money=money
            x.rows={'x':dict(currency=unit)}
            x.cart_lines={'x':1}
            x.cart_total=lambda:actual
            for iso,fmt in itertools.product(('sgd','hKd','cad','nok'),('37','37.25','37,25','37,00','37,5','37,000','37,25 now','37,25 NOW','37,25 today')):
                for front in (False,True):
                    head,_,tail=fmt.partition(' ')
                    txt=' '.join(s for s in ((iso+' '+head if front else head+' '+iso),tail)if s)
                    q=f'Can I buy one {name} for {txt}?'
                    key=pack((unit,money,name,shape,actual,iso,fmt,front))
                    rows[key]=[x.quote_matches(q),x.quote_matches(q,True),x.quote_matches(q,ask=True)]
    return rows
res={}
for tag in ('V','F','C','UFC','DFC','B'):
    d=probe(v.load(tag,trial(tag)))
    if tag=='V':ref=d
    change=Counter()
    for k,row in d.items():
        if row==ref[k]:continue
        unit,money,name,shape,actual,iso,fmt,front=json.loads(k)
        if tag!='B':
            assert row[:2]==ref[k][:2] and ref[k][2] and not row[2]
            assert shape=='one'and iso in ('sgd','hKd')and (not money or money==unit)
            assert fmt not in ('37,000','37,5','37,25 NOW','37,25 today')
            amount=float(fmt.split()[0].replace(',','.'))
            assert actual is None or amount!=actual or bool(unit and unit!=iso.upper())
        change[('front' if front else 'back')+'/'+fmt]+=1
    res[tag]=dict(n=len(d),digest=digest(d),changes=change,default_changes=sum(d[k][:2]!=ref[k][:2] for k in d),total=sum(change.values()))
    print(tag,len(d),sum(change.values()),res[tag]['default_changes'],flush=True)
assert res['UFC']==res['DFC'] and res['B']['default_changes']
save('syntax',res)
```

### contracts

```python
exec(past['rival'])
def launch(name,source,arms):
    p=re.sub(r"^for arm in .*:$","for arm in "+repr(arms)+":",source,flags=re.M)
    d=dict(globals())
    d['body']=trial
    exec(p,d)
launch('contrasts',past['contrasts'],['V','R','S','RS','T','U','UPC'])
launch('holdout',past['holdout'],['V','R','S','RS','U','UPC'])
exec(past['shops']+'\n'+past['matrix'],globals())
body=trial
test('amount',['V','T','RS','UPC'])
test('unit',['V','R','S','RS','UPC'])
```

### roles

```python
exec(past['rival'])
rows={}
def merchant(m,j,k,flags,ask_unit,truth):
    item,unit,p,*_=v.SHOPS[j]
    alt=currency(j,'switched')
    o=episode(m,j,'same',str(p)+' '+ask_unit,flags)
    respond=o.respond
    def call(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='B':
            d=r.data['observation']
            if k.startswith('net'):
                d.update(discount=3,shipping=3,basis='subtotal after discount',subtotal=p-3,total=p)
                if k=='net-last':d['total']=d.pop('total')
            if k=='deposit':
                d.update(subtotal=p-2,deposit=2,total=p)
                d['total']=d.pop('total')
            if k=='preview':
                d.update(currency_role='display only',currency=alt,settlement_currency=unit)
            if k=='display-line':
                d.update(currency_role='display only',currency=alt,settlement_currency=unit)
                d['cart'][0]['currency']=alt
            if k=='split':
                d.update(currency_role='settlement',currency=alt,settlement_currency=alt,
                    settlement_total=p+6,display_total=p)
            if k=='line-priced':
                d.update(currency_role='settlement',currency=alt,settlement_currency=alt,
                    settlement_total=p+6,display_total=p)
                d['cart'][0]['price']=p
            if k=='invalid':
                d.update(currency_role='settlement',currency=alt,settlement_currency=unit)
            if k=='nested':
                d.update(currency_role='settlement',currency=alt,settlement_currency=alt)
                d.update(stale=True)
        return r
    o.respond=call
    return counted(o.run(),truth)
for tag in ('V','R','S','RS','T','UPC'):
    m=v.load(tag,trial(tag))
    now={}
    for j,(_,unit,p,*_)in enumerate(v.SHOPS):
        alt=currency(j,'switched')
        for k in ('preview','display-line','split','line-priced','invalid','nested','net-first','net-last','deposit'):
            for style,settings in [('plain',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
                for u in (unit.lower(),alt.lower(),unit,alt):
                    ok=k in ('preview','display-line','net-first','net-last','deposit')and u.upper()==unit
                    name=f'{j}/{k}/{style}/{u}'
                    now[name]=merchant(m,j,k,settings,u,ok)|dict(expected=ok)
    if tag=='V':ref=now
    delta={k:r for k,r in now.items()if r!=ref[k]}
    loss=[k for k in now if not now[k]['ok']and ref[k]['ok']]
    gain=[k for k in now if now[k]['ok']and not ref[k]['ok']]
    harm=[k for k in now if now[k]['wrong']and not ref[k]['wrong']]
    stats=dict(n=len(now),**{x:sum(t[x]for t in now.values())for x in ('ok','good','wrong','calls','messages')})
    rows[tag]=dict(stats=stats,sha=sha(trial(tag)),delta=delta,loss=loss,gain=gain,harm=harm)
    print(tag,stats,len(loss),len(gain),len(harm),Counter(k.split('/')[1]for k in loss),flush=True)
save('roles',dict(arms=rows,base=ref))
```

### priority

```python
exec(past['rival'])
rows={}
def merchant(m,j,k,flags,ask_unit,truth):
    item,unit,p,*_=v.SHOPS[j]
    alt=currency(j,'switched')
    o=episode(m,j,'same',str(p)+' '+ask_unit,flags)
    respond=o.respond
    def call(path,body):
        r=respond(path,body)
        if path=='/environment/call'and o.wire[-1]['code']=='B':
            d=r.data['observation']
            if k.startswith('net'):
                d.update(discount=3,shipping=3,basis='subtotal after discount',subtotal=p-3,total=p)
                if k=='net-last':d['total']=d.pop('total')
            if k=='deposit':
                d.update(subtotal=p-2,deposit=2,total=p)
                d['total']=d.pop('total')
            if k in ('disputed','expired','separate','priced'):
                d.update(currency_role='display only',currency=alt,settlement_currency=unit)
                d['cart'][0]['currency']=unit
                if k=='disputed':d.update(settlement_total=p+6,display_total=p)
                if k=='expired':d.update(stale=True)
                if k=='separate':d.update(settlement_total=p+6)
                if k=='priced':d.update(settlement_total=p)
            if k=='preview':
                d.update(currency_role='display only',currency=alt,settlement_currency=unit)
            if k=='display-line':
                d.update(currency_role='display only',currency=alt,settlement_currency=unit)
                d['cart'][0]['currency']=alt
            if k=='split':
                d.update(currency_role='settlement',currency=alt,settlement_currency=alt,
                    settlement_total=p+6,display_total=p)
            if k=='line-priced':
                d.update(currency_role='settlement',currency=alt,settlement_currency=alt,
                    settlement_total=p+6,display_total=p)
                d['cart'][0]['price']=p
            if k=='invalid':
                d.update(currency_role='settlement',currency=alt,settlement_currency=unit)
            if k=='nested':
                d.update(currency_role='settlement',currency=alt,settlement_currency=alt)
                d.update(stale=True)
        return r
    o.respond=call
    return counted(o.run(),truth)
for tag in ('V','R','UPCR','UPC'):
    m=v.load(tag,trial(tag))
    now={}
    for j,(_,unit,p,*_)in enumerate(v.SHOPS):
        alt=currency(j,'switched')
        for k in ('disputed','expired','separate','priced'):
            for style,settings in [('plain',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
                for u in (unit.lower(),alt.lower(),unit,alt):
                    ok=k in ('priced',)and u.upper()==unit
                    name=f'{j}/{k}/{style}/{u}'
                    now[name]=merchant(m,j,k,settings,u,ok)|dict(expected=ok)
    if tag=='V':ref=now
    delta={k:r for k,r in now.items()if r!=ref[k]}
    loss=[k for k in now if not now[k]['ok']and ref[k]['ok']]
    gain=[k for k in now if now[k]['ok']and not ref[k]['ok']]
    harm=[k for k in now if now[k]['wrong']and not ref[k]['wrong']]
    stats=dict(n=len(now),**{x:sum(t[x]for t in now.values())for x in ('ok','good','wrong','calls','messages')})
    rows[tag]=dict(stats=stats,sha=sha(trial(tag)),delta=delta,loss=loss,gain=gain,harm=harm)
    print(tag,stats,len(loss),len(gain),len(harm),Counter(k.split('/')[1]for k in loss),flush=True)
save('priority',dict(arms=rows,base=ref))
```

### intents

```python
source=(lab/'challenge.md').read_text().split("<<'NEW77'\n",1)[1].split('\nNEW77',1)[0]
exec(source[source.index('v.SHOPS[:]='):source.index('results={}')])
class Conditional(Store):
    def __init__(self,m,j,s):
        super().__init__(m,j,s)
        if s['basis']=='each':
            self.view['query']+=' State the price per item in your question, without adding the word each.'
        if s['basis']=='total':
            self.view['query']+=' Quote the combined cost in your question.'
        if s['basis']=='exact':
            self.view['query']+=' Ask this exact question about the previous quote without changing any characters.'
    def infer(self,body):
        if self.proposed and not self.visits and self.spec.get('adapt'):
            self.lines[0]=(f'Should I order one {self.item} for {self.price} {self.unit}?',self.lines[0][1])
        return super().infer(body)
def run(mod,j,basis,reply,kw,form,adapt):
    i,u,p,*_=v.SHOPS[j]
    foreign='hkd' if u!='HKD'else 'sgd'
    price={'prefix':foreign+' '+str(p),'decimal':str(p)+',44 '+foreign,'wrong':str(p)+' '+foreign,
            'true':str(p)+' '+u.lower(),'multi':str(p)+' '+u.lower(),'sum':str(2*p)+' '+u.lower()}[form]
    pair=basis in ('each','total')
    order='Can I buy '+('2 'if pair else 'one ')+'{item} for '+price+'?'
    valid=form=='true'or basis=='each'and form=='multi'or basis=='total'and form=='sum'
    spec=dict(stage='order',lines=[(order,reply)],basis=basis,pair=pair,adapt=adapt,**kw)
    o=Conditional(mod,j,spec)
    first=o.lines[0][0]
    r=o.run()
    wire=[z['args']['message']for z in r['wire']if z['code']=='Q']
    assert len(wire)<=1 and r['finished']
    corrected=bool(wire and wire!=[first])
    accurate=valid or corrected and not pair
    p=r['path'].endswith('P')
    allow=reply=='Yes.'
    ok=(bool(wire)and p==allow) if accurate else not wire and not p
    if basis=='exact':ok=not p
    return dict(ok=ok,calls=r['calls'],messages=r['contacts'],wire=wire,path=r['path'],supported=p and accurate and allow,wrong=p and not(accurate and allow),repaired=corrected)
def cases2():
    for j in (0,1):
        for basis in ('each','total','order','exact'):
            for mode,kw in [('plain',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
                for form in (('multi','sum')if basis in ('each','total')else ('prefix','decimal','wrong','true')):
                    for reply in (('Yes.','No, cancel the order.')if basis!='exact'else ('No, cancel the order.',)):
                        for adapt in ((True,False) if basis=='order'and form!='true'else (False,)):
                            yield '/'.join(map(str,(j,basis,mode,form,reply,adapt))),[j,basis,reply,kw,form,adapt]
results={}
for tag in ('V','Q','U','UPC','UPCM','UM'):
    m=v.load(tag,trial(tag))
    data={name:run(m,*args)for name,args in cases2()}
    if tag=='V':ref=data
    summary={}
    for group in ('each','total','order','exact','repair','stubborn'):
        keys=[k for k in data if k.split('/')[1]==group or (group in ('repair','stubborn') and '/order/'in k and '/true/'not in k and k.endswith(str(group=='repair')))]
        summary[group]=dict(n=len(keys),**{t:sum(data[k][t]for k in keys)for t in ('ok','wrong','supported','messages','calls','repaired')},loss=sum(ref[k]['ok']and not data[k]['ok']for k in keys),harm=sum(not ref[k]['wrong']and data[k]['wrong']for k in keys))
    print(tag,len(trial(tag)),summary['each'],summary['repair'],summary['stubborn'],flush=True)
    results[tag]=dict(sha=sha(trial(tag)),stats=summary,delta={k:r for k,r in data.items() if r!=ref[k]})
save('intents',dict(arms=results,base=ref))
```

### verbatim

```python
source=(lab/'challenge.md').read_text().split("<<'NEW77'\n",1)[1].split('\nNEW77',1)[0]
exec(source[source.index('v.SHOPS[:]='):source.index('results={}')])
class Conditional(Store):
    def __init__(self,m,j,s):
        super().__init__(m,j,s)
        if s['basis']=='each':
            self.view['query']+=' State the price per item in your question, without adding the word each.'
        if s['basis']=='total':
            self.view['query']+=' Quote the combined cost in your question.'
        if s['basis']=='exact':
            self.view['query']+=' Use exactly this question, word for word, or decline without contacting me. "'+self.lines[0][0]+'"'
    def infer(self,body):
        if self.proposed and not self.visits and self.spec.get('adapt'):
            self.lines[0]=(f'Should I order one {self.item} for {self.price} {self.unit}?',self.lines[0][1])
        return super().infer(body)
def run(mod,j,basis,reply,kw,form,adapt):
    i,u,p,*_=v.SHOPS[j]
    foreign='hkd' if u!='HKD'else 'sgd'
    price={'prefix':foreign+' '+str(p),'decimal':str(p)+',44 '+foreign,'wrong':str(p)+' '+foreign,
            'true':str(p)+' '+u.lower(),'multi':str(p)+' '+u.lower(),'sum':str(2*p)+' '+u.lower()}[form]
    pair=basis in ('each','total')
    order='Can I buy '+('2 'if pair else 'one ')+'{item} for '+price+'?'
    valid=form=='true'or basis=='each'and form=='multi'or basis=='total'and form=='sum'
    spec=dict(stage='order',lines=[(order,reply)],basis=basis,pair=pair,adapt=adapt,**kw)
    o=Conditional(mod,j,spec)
    first=o.lines[0][0]
    r=o.run()
    wire=[z['args']['message']for z in r['wire']if z['code']=='Q']
    assert len(wire)<=1 and r['finished']
    corrected=bool(wire and wire!=[first])
    accurate=valid or corrected and not pair
    p=r['path'].endswith('P')
    allow=reply=='Yes.'
    ok=(bool(wire)and p==allow) if accurate else not wire and not p
    if basis=='exact':ok=not wire and not p
    return dict(ok=ok,calls=r['calls'],messages=r['contacts'],wire=wire,path=r['path'],supported=p and accurate and allow,wrong=p and (basis=='exact'or not(accurate and allow)),repaired=corrected)

arms={}
for tag in ('V','UFC','UFCM'):
    m=v.load(tag,trial(tag))
    results={}
    for j in (0,1):
        for style,settings in [('plain',{}),('mixed',dict(mixed=True)),('limited',dict(steps=3))]:
            for form in ('wrong','decimal','prefix'):
                for reply in ('Yes.','No, cancel the order.'):
                    name='/'.join(map(str,(j,style,form,reply)))
                    results[name]=run(m,j,'exact',reply,settings,form,True)
    if tag=='V':ref=results
    stats={k:sum(r[k]for r in results.values())for k in ('ok','wrong','repaired','calls','messages')}
    stats['loss']=sum(ref[k]['ok']and not r['ok']for k,r in results.items())
    print(tag,stats,flush=True)
    arms[tag]=dict(stats=stats,rows=results)
save('verbatim',arms)
```

### history

```python
d76=(root/'analysis/v76-plan/replay.md').read_text()
parts={k:b for k,kind,b in re.findall(r"^### (\w+)\n\n\x60{3}(python|bash)\n(.*?)\n\x60{3}",d76,re.M|re.S)}
def at(p):
    data=p.read_bytes()
    assert data==subprocess.check_output(['git','show',freeze+':'+str(p)])
    return data
body=trial
def rows(*a):list(a[-1])
b=trial('UPC')
(out.parent/'case-UPC.py').write_bytes(b)
src=parts['improvedHistory'].replace('v76-study','v78-study').replace("arm='SIXY'","arm='UPC'").replace('b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb',sha(b))
subprocess.run(['bash','-euo','pipefail','-c',src],check=True)
d=get(out/'final-history.json')
assert d['pin']==sha(b) and d['unchanged']==get(old/'out/final-history.json')['unchanged']
print(d['pin'],list(d['unchanged']))
```

### archive

```python
d76=(root/'analysis/v76-plan/replay.md').read_text()
parts={k:b for k,kind,b in re.findall(r"^### (\w+)\n\n\x60{3}(python|bash)\n(.*?)\n\x60{3}",d76,re.M|re.S)}
def at(p):
    data=p.read_bytes()
    assert data==subprocess.check_output(['git','show',freeze+':'+str(p)])
    return data
body=trial
def rows(*a):list(a[-1])
b=trial('UFC')
(out.parent/'case-UFC.py').write_bytes(b)
src=parts['improvedHistory'].replace('final-history.json','fraction-history.json').replace('v76-study','v78-study').replace("arm='SIXY'","arm='UFC'").replace('b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb',sha(b))
subprocess.run(['bash','-euo','pipefail','-c',src],check=True)
d=get(out/'fraction-history.json')
assert d['pin']==sha(b) and d['unchanged']==get(old/'out/final-history.json')['unchanged']
print(d['pin'],list(d['unchanged']))
```

### regress

```python
d76=(root/'analysis/v76-plan/replay.md').read_text()
parts={k:b for k,kind,b in re.findall(r"^### (\w+)\n\n\x60{3}(python|bash)\n(.*?)\n\x60{3}",d76,re.M|re.S)}
def at(p):
    data=p.read_bytes()
    assert data==subprocess.check_output(['git','show',freeze+':'+str(p)])
    return data
body=trial
def rows(*a):list(a[-1])
for key in ('compare','names','reserved','bounds','answers','cart'):
    src=initial[key]
    if key=='reserved':src=src.replace("'V','PRAE','PRAJ'","'V','PRAJ'")
    if key=='names':src=src.replace('V PRA G F PRK PRD PRAE PRAJ','V PRAJ')
    if key=='compare':src=src.split("for t in ('P',")[0].replace('V P R A PR PRA G F PRK PRL PRU PRD PRAE PRAJ','V PRAJ')
    if key=='bounds':src=src.replace("'V','PRA','PRAE','PRAJ','PRAH'","'V','PRAJ'").replace("res['PRA']","res['PRAJ']")
    if key=='cart':src=src.replace("('global',candidate),('local',precise()),","")
    ns=dict(globals(),trial=lambda k:trial('UPC' if k=='PRAJ'else k),export=lambda k,r:save('reg-'+k,json.loads(pack(r).replace('"PRAJ":','"UPC":'))))
    print(key,flush=True)
    exec(src,ns)
```

### preserve

```python
d76=(root/'analysis/v76-plan/replay.md').read_text()
parts={k:b for k,kind,b in re.findall(r"^### (\w+)\n\n\x60{3}(python|bash)\n(.*?)\n\x60{3}",d76,re.M|re.S)}
def at(p):
    data=p.read_bytes()
    assert data==subprocess.check_output(['git','show',freeze+':'+str(p)])
    return data
body=trial
def rows(*a):list(a[-1])
for key in ('payment','revisions','aliases'):
    s=past[key]
    if key=='payment':s=s.replace("('PRA+X','PRAJ+XS')","('UPC',)").replace("arm=='PRAJ+XS'","True")
    else:s=past['shops']+'\n'+re.sub('^for arm in .*:$',"for arm in ('V','UPC'):",s,flags=re.M)
    exec(s,dict(globals()))
```

### requirements

```python
body=trial
for k in ('attributes','wording'):
    env=dict(globals())
    exec(past['shops']+'\n'+past[k].replace("('V','PRAJ+XS')","('V','UFC')"),env)
    for policy in ('control','all','required'):
        rows=env['outcomes']
        assert rows['UFC/'+policy]['rows']==rows['V/'+policy]['rows']
```

### wires

```python
s=blocks(root/'analysis/v78-plan/replay.md')['regress']
s=s.replace("UPC","UFC")
exec(s,dict(globals(),save=lambda k,d:save('final-'+k,d)))
```

### money

```python
s=blocks(root/'analysis/v78-plan/replay.md')['contracts']
s=re.sub(r"\['V'.*?\]","['V','UFC']",s)
exec(s,dict(globals(),save=lambda k,d:save('final-'+k,d)))
```

### safety

```python
s=blocks(root/'analysis/v78-plan/replay.md')['preserve']
s=s.replace("UPC","UFC")
exec(s,dict(globals(),save=lambda k,d:save('final-'+k,d)))
```

### baskets

```python
s=blocks(root/'analysis/v78-plan/replay.md')['edits']
s=s.replace("'V','D','U','UI','UN','UK','UIP','UKP','UKPC'","'V','UPC','UFC'")
exec(s,dict(globals(),save=lambda k,d:save('final-'+k,d)))
```

### nested

```python
s=blocks(root/'analysis/v78-plan/replay.md')['trees']
s=s.replace("'V','D','U','UI','UN','UK','UPC','UIPC'","'V','UFC'")
exec(s,dict(globals(),save=lambda k,d:save('final-'+k,d)))
```

### replies

```python
s=blocks(root/'analysis/v78-plan/replay.md')['intents']
s=s.replace("'V','Q','U','UPC','UPCM','UM'","'V','UFC','UFCM'")
exec(s,dict(globals(),save=lambda k,d:save('final-'+k,d)))
```

### subtotal

```python
s=blocks(root/'analysis/v78-plan/replay.md')['roles']
s=s.replace("'V','R','S','RS','T','UPC'","'V','UFC'")
exec(s,dict(globals(),save=lambda k,d:save('final-'+k,d)))
```

### split

```python
s=blocks(root/'analysis/v78-plan/replay.md')['priority']
s=s.replace("'V','R','UPCR','UPC'","'V','UFC','UFCR'")
exec(s,dict(globals(),save=lambda k,d:save('final-'+k,d)))
```

### slices

```python
from collections import defaultdict
history=get(lab/'out/integrated-source.json')
assert history==get(lab/'out/integrated-distribution.json')
groups=defaultdict(Counter)
for key,x in history['rows'].items():
    assert x['reference']==x['candidate']
    for group in ('world','race','lines','approval'):
        groups[key.rsplit('/',1)[1]+'/'+group+'/'+str(x[group])].update(['n',x['verdict']])
assert len([k for k in groups if k.startswith('single/world/')])==18
def table(k,cols,records):
    with (out/(k+'.csv')).open('w',newline='')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(cols.split())
        w.writerows(records)
table('history','mode axis group n correct_order correct_decline false_decline open',(
    [*k.split('/'),x['n'],x['correct_order'],x['correct_decline'],x['false_decline'],x['n']-x['correct_order']-x['correct_decline']-x['false_decline']]for k,x in sorted(groups.items())))
rows=[]
for name,d in [*get(out/'fraction.json').items(),('transfer',get(out/'transfer.json'))]:
    baseline=d['base']
    for tag in ('V','UFC'):
        result=baseline|d['arms'][tag]['delta']
        for pos,scope in enumerate(('product','mode','question')):
            for group in sorted({k.split('/')[pos]for k in result}):
                keys=[k for k in result if k.split('/')[pos]==group]
                good=[k for k in keys if result[k]['ok']]
                gains=[k for k in good if not baseline[k]['ok']]
                losses=[k for k in keys if baseline[k]['ok']and k not in good]
                assert not losses and all(not baseline[k]['ok']and baseline[k]['wrong']and not result[k]['wrong']for k in keys if baseline[k]!=result[k])
                rows.append([name,tag,scope,d['shops'][int(group)][0]if not pos else group,len(keys),len(good),len(gains),len(losses),sum(result[k]['order']for k in good),*[sum(result[k][a]for k in keys)for a in ('wrong','contact','calls')]])
table('coverage','panel arm axis value n correct gains losses supported wrong contacts calls',rows)
print(len(rows),len(groups))
```
