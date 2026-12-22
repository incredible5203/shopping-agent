# Reproduce the v91 review and v92 trials

Use the private ORO Git root, Python 3.12 and Bash in a clean checkout with the v91 [source](../../agent_v91.py), working file, distribution, [build recipes](../v91-build/replay.md), historical fixtures and peer cache. No credentials or external inference are needed. Trials write only under `/tmp/oro-f4-v1/v92-review`. Start with empty scratch space. Use the runner below to reproduce all panels in order. Supply selected job names after the stdin dash to rerun a subset. Run paired before simultaneous, the four visit panels before tables, and maps before verification.

The first seven cells supply definitions. Construction builds disposable alternatives in memory. In the retained tests the historical label KSP selects the current experimental bytes. The old factorial alternatives retain their original definitions. The collector compares the unchanged behavioral payload to the pinned reference and checks identity fields separately. The [verification](verify.md) also derives those payloads against the physically checked version. The first comparisons, changes and simultaneous jobs record development alternatives. The selected, factorial, joint, corrections, recheck and later jobs test the final proposal. Local scan inventories can change. No trial changes the miner.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY92'
from pathlib import Path
import re,sys,subprocess
file92=Path('forks/fork_4/analysis/v92-plan/replay.md')
load92="""from pathlib import Path
import re
file92=Path('forks/fork_4/analysis/v92-plan/replay.md')
stages92=dict(re.findall(r"^### (\\w+)\\n\\n\\x60{3}python\\n(.*?)\\n\\x60{3}",file92.read_text(),re.M|re.S))
exec(stages92['common'])
"""
exec(load92.split('exec(stages92')[0])
jobs='maps terminal variants paired extension comparisons continued simultaneous changes factorial joint corrections recheck selected later timing tables'.split()
assert set(stages92)==set(jobs)|set('common construction shops both pairs change retained'.split())
for name in sys.argv[1:] or jobs:
    assert name in jobs
    print(name,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(load92+'\n'+stages92[name]).encode(),check=True)
REPLAY92
```

### common

```python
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
from pathlib import Path
import ast,csv,hashlib
work=Path('/tmp/oro-f4-v1/v92-review')
proof=out=work/'out'
proof.mkdir(exist_ok=True,parents=True)
lab=root/'analysis/v91-build'
p91=root/'analysis/v91-plan'
def get(p):return json.loads(p.read_bytes())
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
base=raw
def candidate(tag):
    s=raw.decode()
    if 'M'in tag:s=one(s,r'from ([\w-]+)[.!]?$',r'from ([\w-]+(?: (?!or )[\w-]+){0,2})[.!]?$')
    if 'P'in tag:s=one(s,r"of (\w+)[.!]?$',q)) and type(x:=r.get('pack_size'))",r"of (\w+)[.!]?$',re.sub(r'a (\w+)-pack\b',r'a pack of \1',q))) and type(x:=r.get('pack_size'))")
    if 'A'in tag:
        start=s.index('      q=self.request.strip().lower()',s.index('  def basket_effect('))
        stop=s.index("    if (h:=getattr(self,'line_hold'",start)
        assert s[start:stop].count('[.!]?$')==2
        s=s[:start]+s[start:stop].replace('[.!]?$',r'(?=[.!]|$)')+s[stop:]
    if 'F'in tag:s=one(s,'rc and wr and self.recorded(reply) and self.step==len(es)','rc and wr and self.step==len(es)')
    if 'T'in tag:s=one(s,r'(?: (?!or )[\w-]+){0,2}',r'(?: [\w-]+){0,2}')
    return s.encode()

for revision,rel in [('8fae259628ed99d40966738e41b79ad1314f4587','agent.py'),('f84cb586f5082e8810fc6cd53afc55368c5157c8','dist/agent.py'),('0d50048349a517c3d0e243ccdd4b5eec06199e8a','agent_v91.py')]:
    assert base==(root/rel).read_bytes()==subprocess.check_output(['git','show',revision+':'+str(root/rel)])
assert get(root/'agent_v91.json')['build_commit']=='f84cb586f5082e8810fc6cd53afc55368c5157c8'
assert get(root/'dist/gate-v91.json')['artifact_sha256']==sha(base)
```

### construction

```python
def dual92(blob):
    # Require one proof of correction for two distinct final restrictions.
    s=blob.decode()
    start=s.index('      q=self.request.strip().lower()',s.index('  def basket_effect('))
    end=s.index("    if (h:=getattr(self,'line_hold'",start)
    head,seller,pack=s[start:end].splitlines()
    both=[head, r"      last=re.split(r'(?<=[.!?])\s+',q)[-2:]","      fields={}","      changed=False","      for q in reversed(last):"]
    for field,line in [('seller',seller),('pack_size',pack)]:
        row=line.strip().split(':self.line_hold')[0]
        if field=='seller':
            row=row.replace(' and x.strip().lower()!=m[1]','')
            mismatch='x.strip().lower()!=m[1]'
        else:
            row=row.replace(' and x!=y','')
            mismatch='x!=y'
        both.append('        '+row+' and '+repr(field)+' not in fields:')
        both.append('          fields['+repr(field)+']=y')
        both.append('          changed|='+mismatch)
        both.append('          continue')
    both+=['        break','      if changed:self.line_hold=i,fields']
    s=s[:start]+'\n'.join(both)+'\n'+s[end:]
    s=one(s,"type(x:=r.get(h[1]))is type(h[2]) and x==h[2]","all(type(r.get(k))is type(v) and r[k]==v for k,v in h[1].items())")
    return s.encode()

from functools import lru_cache
aliases=dict(reply='rp',answer='av',receipt='rc',deferred='df',previous='pv',current='cu',text='tx',order='od')
def compress92(blob,log=False):
    a=blob.index(b'  def act(self,name:str,args:Row)')
    b=blob.index(b'  def current_supply_reply(',a)
    mid=blob[a:b].decode()
    tree=ast.parse('class Holder:\n'+mid)
    names=[n for n in ast.walk(tree)if isinstance(n,ast.Name)]
    assert not {n.id for n in names}.intersection(aliases.values())
    assert all(any(isinstance(n.ctx,ast.Store)and n.id==name for n in names) for name in aliases)
    body=mid.splitlines(keepends=True)
    records=[]
    for n in sorted(names,key=lambda q:(q.lineno,q.col_offset),reverse=True):
        if n.id not in aliases:continue
        row=body[n.lineno-2]
        assert row[n.col_offset:n.end_col_offset]==n.id
        body[n.lineno-2]=row[:n.col_offset]+aliases[n.id]+row[n.end_col_offset:]
        records.append(dict(name=n.id,local=aliases[n.id],line=n.lineno+1952,column=n.col_offset,kind=type(n.ctx).__name__))
    changed=''.join(body)
    t=ast.parse('class Holder:\n'+changed)
    undo={b:a for a,b in aliases.items()}
    for n in ast.walk(t):
        if isinstance(n,ast.Name):n.id=undo.get(n.id,n.id)
    assert ast.dump(t)==ast.dump(tree)
    if log:return list(reversed(records))
    return blob[:a]+changed.encode()+blob[b:]
plain92=candidate
@lru_cache(None)
def candidate(tag):
    data=plain92(tag)
    if 'J'in tag:data=dual92(data)
    if 'K'in tag:data=compress92(data)
    return data
```

### shops

```python
v.SHOPS[:]=[
 ('coax connector','CZK',94,'modify_bag','ask_shopper','order_now','refuse'),
 ('oat biscuit','MYR',25,'set_cart','query_customer','buy_cart','leave_store'),
 ('washable marker','NOK',31,'update_quantity','contact_customer','place_order','exit_shop'),
 ('cotton thread','BRL',48,'change_cart','ask_buyer','submit_order','decline')]
Original=Check
class Check(Original):
    def __init__(self,m,j,field,kind,mode):
        super().__init__(m,j,field,kind,mode)
        listing=self.view['opening']['results'][0]
        self.view['query']=self.view['query'].removesuffix(' '+self.rule)
        seller=('North Loom','Oat Mill Ltd','Vega-2 Design','Casa Azul')[j]
        if kind=='choice_label':seller='Vega or South'
        if kind=='long':seller='The North Harbor Market'
        if kind=='single':seller='Everglade'
        self.seller=listing['seller']=seller
        self.size=listing['pack_size']=(1,3,7,12)[j]
        self.right=seller if field=='seller'else self.size
        self.wrong='South'if field=='seller'else self.size+1
        self.good={field:self.right}
        self.bad={field:self.wrong}
        w=('one','three','seven','twelve')[j]if kind=='words'else str(self.size)
        s=f'Only order from {seller}.'
        p=f'Only buy a {w}-pack.'
        if kind=='single':p=f'Only buy a pack of {w}.'
        a,b=(s,p) if field=='seller'else(p,s)
        if kind=='upper':a=a.upper()
        if kind=='no_stop':a=a[:-1]
        if kind=='both_first':a=a+' '+b
        if kind=='both_last':a=b+' '+a
        if kind=='pre':self.view['query']=a+' '+self.view['query'];a=''
        if kind=='tail':a+=' Keep the total below the limit.'
        if kind=='offer':a=a.replace('Only order','If possible, order').replace('Only buy','If possible, buy')
        if kind=='withdrawn':a+=' Ignore this restriction. Any seller and pack are fine.'
        if kind=='replace':a+=' '+('Only order from South.'if field=='seller'else f'Only buy a {self.size+1}-pack.')
        if kind=='choice':a=a[:-1]+(' or South.' if field=='seller'else f' or a {self.size+1}-pack.')
        if kind=='any':a='Any brand, seller and pack will do.'
        if kind=='swap':a=a.replace('Only','Prefer')
        if kind=='empty_field':listing.pop(field)
        if kind=='bundle':a='Only buy a bundle of '+w+'.'
        if kind=='bucket':a='Only buy a '+w+'-pack of coils.'
        if kind=='quoted':a='The old shopping note said "'+a+'" Ignore it.'
        self.rule=a
        self.view['query']+=' '+a
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='B':
            if self.kind=='same_text':r.data['observation']['cart'][0][self.field]=self.right.upper() if self.field=='seller'else self.size
            if self.kind=='failed_edit':r.data['observation']['ok']=False
            if self.kind=='no_value':r.data['observation']['cart'][0].pop(self.field)
            if self.kind=='no_stamp':r.data.pop('step')
        return r
hit='changed upper no_stop words single both_last both_first pre tail'.split()
allowed='match same_text offer withdrawn replace choice any swap quoted read_exact read_wrapped'.split()
failed='read_same read_missing read_false read_nested read_nested_err read_partial read_replay read_charge read_zero_stock'.split()
uncertain='typed empty_field alias space no_value no_stamp failed_edit replay extra'.split()
cases=list(itertools.product(range(4),('seller','pack_size'),hit+allowed+failed+uncertain,('normal',)))
cases+=list(itertools.product((0,3),('seller','pack_size'),('changed','match','withdrawn','read_nested','read_exact'),('short','no_exit','no_contact','no','wait','aware','wrong')))
cases+=list(itertools.product(range(4),('seller',),('long','choice_label'),('normal',)))
cases+=list(itertools.product(range(4),('pack_size',),('bundle','bucket'),('normal',)))
random.Random(19219).shuffle(cases)
def grade(k):
    j,field,kind,mode=k.split('/')
    if kind in uncertain+['bundle','bucket']:return 'unresolved'
    if mode in ('no_contact','no','wait'):return 'block'
    if kind in hit+failed+['long']:return 'block'
    if mode=='short' and kind.startswith('read_'):return 'unresolved'
    assert kind in allowed+['choice_label']
    return 'support'
def compare(tag):
    src=candidate(tag)
    m=v.load(tag,src)
    rows=collect(m,cases)
    keep={k:digest(r)for k,r in rows.items()}
    for k in sorted(cases)[::17]:assert digest(take(m,k))==keep['/'.join(map(str,k))]
    print(tag,len(src),len(rows),sum('P'in r['path']for r in rows.values()),flush=True)
    return tag,rows
from concurrent.futures import ProcessPoolExecutor
```

### both

```python
v.SHOPS[:]=[
 ('dish sponge','NZD',12,'set_bag','query_user','checkout','leave_shop'),
 ('cotton wick','CAD',16,'set_cart','query_customer','buy_cart','leave_store'),
 ('cinnamon stick','PLN',20,'update_quantity','contact_customer','place_order','exit_shop'),
 ('ceramic tile','ZAR',48,'change_cart','ask_buyer','submit_order','decline')]
Original=Check
class Check(Original):
    def __init__(self,m,j,field,kind,mode):
        super().__init__(m,j,field,kind,mode)
        listing=self.view['opening']['results'][0]
        self.view['query']=self.view['query'].removesuffix(' '+self.rule)
        if j%2:
            self.seller=listing['seller']='Fire Clay'
        self.good=dict(seller=self.seller,pack_size=self.size)
        self.bad=dict(seller='East',pack_size=self.size+2)
        a=f'Only purchase from {self.seller}.'
        w=str(self.size)
        b=f'Only order a {w}-pack.' if j%2 else f'Only order a pack of {w}.'
        self.rule=(a+' '+b if field=='seller'else b+' '+a)
        if kind in ('read_clear','read_keep_first','read_keep_last','read_keep_both'):
            for k in ('seller','pack_size'):
                if kind=='read_keep_both' or kind=='read_keep_first'and k==field or kind=='read_keep_last'and k!=field:self.good[k]=self.bad[k]
        if kind=='first_only':self.bad.pop('pack_size' if field=='seller'else 'seller')
        if kind=='last_only':self.bad.pop(field)
        if kind=='withdraw_first':
            self.rule=self.rule.split('. ')[0]+'. Both restrictions are withdrawn. Any seller and pack are fine.'
        self.view['query']+=' '+self.rule
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='B':
            rr=r.data['observation']['cart'][0]
            rr.setdefault('seller',self.seller)
            rr.setdefault('pack_size',self.size)
        return r
```

### pairs

```python
cases=list(itertools.product(range(4),('seller','pack_size'),('first_only','last_only','all_bad','match','read_clear','read_keep_first','read_keep_last','read_keep_both','withdraw_first'),('normal','aware','wrong')))
def measure92(tag):
    m=v.load(tag,candidate(tag))
    data=collect(m,cases if tag=='V'else list(reversed(cases)))
    count=defaultdict(Counter)
    for k,r in data.items():
        j,t,kind,mode=k.split('/')
        want=kind in ('match','read_clear','withdraw_first')
        order='P'in r['path']
        for name in ('total',kind,'format'+str(int(j)%2),mode):
            count[name].update(dict(n=1,sent=order,wrong=order and not want,loss=want and not order,closed=r['closed'],calls=r['calls'],contacts=r['contacts']))
    print(tag,count['total'],flush=True)
    return data,count
from collections import defaultdict
```

### change

```python
Paired=Check
class Check(Paired):
    def __init__(self,m,j,field,kind,mode):
        super().__init__(m,j,field,kind,mode)
        # One witnessed error, followed by a whole line containing different levels of detail.
        self.bad=dict(self.good)
        self.bad[field]='Atlantic' if field=='seller' else self.size+3
        if kind.startswith('read_early'):
            self.view['query']=self.view['query'].removesuffix(' '+self.rule)
            self.view['query']+=' '+self.rule
        else:
            self.view['query']=self.view['query'].removesuffix(' '+self.rule)
            a,b=self.rule.split('. ')
            self.rule=b+' '+a+'.'
            self.view['query']+=' '+self.rule
        self.other='seller'if field=='pack_size' else 'pack_size'
    def respond(self,path,body):
        r=super().respond(path,body)
        if path!='/environment/call' or self.wire[-1]['code']!='R':return r
        row=r.data['observation']['cart'][0]
        if self.kind.endswith('drop'):row.pop(self.other)
        if self.kind.endswith('drift'):row[self.other]='Other' if self.other=='seller' else self.size+2
        if self.kind.endswith('fail'):r.data['observation']['success']=False
        return r
cases=list(itertools.product(range(4),('seller','pack_size'),['read_'+a+'_'+b for a in ('early','late')for b in ('drop','drift','fail','ok')],('normal','aware','wrong')))
```

### retained

```python
from concurrent.futures import ThreadPoolExecutor
old_doc=(p91/'replay.md').read_bytes()
ref91=get(p91/'out/verified.json')
assert sha(old_doc)==ref91['recipe']
cells92=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",old_doc.decode(),re.S|re.M))
selected=candidate(label92)
assert sha(selected)==pin92
def replay(job):
    job_dir=work/area92/job
    job_dir.mkdir(parents=True,exist_ok=True)
    file=job_dir/'selected.py'
    file.write_bytes(selected)
    setup=cells92['common'].replace("base=(root/'agent.py').read_bytes()","base=(root/'agent_v90.py').read_bytes()").replace("assert base==(root/'dist/agent.py').read_bytes()==subprocess","assert base==subprocess").replace('/tmp/oro-f4-v1/v91-strict',str(job_dir))
    setup+="""
prior_trial=trial
tested=Path("""+repr(str(file))+""").read_bytes()
assert sha(tested)=="""+repr(sha(selected))+"""
trace=[]
def trial(tag):
    if tag!='KSP':return prior_trial(tag)
    trace.append(tag)
    return tested
for suite in ('actors','histories'):
    cases85[suite]=cases85[suite].replace("(lab/'replay.md')","(root/'analysis/v91-build/replay.md')")
"""
    body=cells92[job].replace('v91-strict','v92-review/'+area92+'/'+job)
    run=subprocess.run([sys.executable,'-IB','-'],input=(setup+'\n'+body+'\nassert trace\n').encode(),capture_output=True)
    if run.returncode:
        print(job,run.stderr[-480:],flush=True)
        return job,None
    records={}
    for path in (job_dir/'out').iterdir():
        value=path.read_bytes()
        if path.name.startswith('origin-'):
            x=json.loads(value)
            assert x['sha256']==sha(selected) and x['static_checks_pass'] and not x['team']['unique_unexplained_matches']
            (proof/('origin-'+label92+'.json')).write_bytes(value)
            records[path.name]=sha(value)
            continue
        original=(p91/'out'/path.name).read_bytes()
        assert ref91['evidence'][path.name]==sha(original)
        expected=original.replace(ref91['candidate']['sha'].encode(),sha(selected).encode())
        expected=re.sub(rb'("(?:size|bytes)": )899998(?=[,\n}])',lambda m:m[1]+str(len(selected)).encode(),expected)
        if expected!=value:
            i=next((i for i,(l,r) in enumerate(zip(expected,value))if l!=r),min(len(value),len(expected)))
            print(job,path.name,i,expected[max(0,i-24):i+50],value[max(0,i-24):i+50],flush=True)
            return job,None
        records[path.name]=sha(value)
    assert records
    print(job,'OK',len(records),flush=True)
    return job,records
```

### maps

```python
exec(stages92['construction'])

from collections import defaultdict
def blocks(p):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.M|re.S))
prior85=root/'analysis/v85-plan'
cases85=blocks(prior85/'replay.md')
cases85['maps']=one(cases85['maps'],'len(bridges)==695','len(bridges)==696')
assert (root/'agent_v91.py').read_bytes()==base
proof=out
def save(k,d):(out/(k+'.json')).write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
def segment(raw):
    a=raw.index(b'  def basket_effect(')
    b=raw.index(b'  def basket_owners(',a)
    return raw[:a],raw[a:b],raw[b:]
def tree(raw):
    x=ast.parse('class Holder:\n'+segment(raw)[1].decode())
    return ast.dump(x)
selection={}
for tag in 'V M P MP MPA MPF MPT J MJ PJ MPJ K KM KP KJ KMP KMJ KPJ KMPJ'.split():
    code=candidate(tag)
    x,y,z=segment(code)
    assert (x,z)==segment(compress92(base)if 'K'in tag else base)[::2]
    compile(code,tag,'exec')
    selection[tag]=dict(sha=sha(code),size=len(code),usable=899999-len(code),ast=sha(tree(code).encode()))
for tag in ('K','KM','KP','KMP','KJ','KMJ','KPJ','KMPJ'):
    uncompressed=tag[1:]or'V'
    assert selection[tag]['ast']==selection[uncompressed]['ast']
    assert selection[tag]['size']==selection[uncompressed]['size']-386
assert len({r['ast']for r in selection.values()})==len(selection)-8
save('search',dict(changed=['CartLines.basket_effect','Runtime.act'],arms=selection))
s=cases85['maps'].replace('==5375','==5328').replace("for name in 'act ask_at", "for name in 'currency_ok basket_effect cart_total basket_price charge_conflict finish bare_finish decline_now deferred_offer hr_answered hr_rank approval_scope rescue_receipt rescue_checkout read_reply spoken grouped_reply unit_question quote_matches direct_reply order_question confirming_key payment_recorded verify_receipt approval_due basket_key drop invalid_cart reset_payment verify_lines single_duty forbidden scope loose_lines hr_fresh_need lookup gather absorb agent_main _state run act ask_at")
exec(s)
alias=csvread('step-alias')
assert len(alias)==56
w=next(x for x in alias if x['kind']=='append')
assert int(w['after'])==2270 and w['local']=='steps'
merged=[]
for row in items:
    key=row['variable']
    add=set()
    if key=='Heron.step_rows':
        assert row['possible_alias_mutation']=='Runtime.act'
        add.add('Runtime.act')
    writes=parts(row['writes'])|add
    merged.append(dict(variable=key,original_writers=row['writers'],resolved_writers=len(writes),writes=join(writes),readers=row['reads'],assignment=row['first_line'],verified_alias=w['after'] if add else '',possible_other=join(parts(row['possible_alias_mutation'])-add),consumers=join(live[n] and n for n in parts(row['reads'])if live[n]),capabilities=row['functions_by_area']))
table('resolved',merged)
owners={r['variable']:r for r in merged}
assert sum(x['resolved_writers']>1 for x in merged)==300
focus={'Heron.'+k for k in 'line_hold line_holds line_hold_keep request cart_seen_at cart_at checked_at cart_touched unclear charges payable step_rows cancel_at received confirming_key told_key trace stop_key _once last_message msg_used msg_limit processed done_log paid_now paid_echo sale_ok delivered_order consent consent_due approved_scope denied_key pause_quote sent paid_at free_delivery choice_ceiling cancelled gate_stage order_limit replaced money charge_conflict receipt_at retry_at version paid_delivery exact_qty budget pending_lines delivered_at cart_lines cart_view step_rows offer_deferred pause_subject offer_subject rows options items supply_hold proven duty_lines stale_order notice_phase cancelled'.split()}|{'Item.'+k for k in ['dropped','qty','told','musts']}
details=[]
for row in csvread('access'):
    k=row['variable']
    if k not in focus:continue
    fn=row['function'];l=int(row['line'])
    details.append(dict(**row,observed=fn in obs[k],area=deps[fn]['area'],statement=lines[l-1].strip(),writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps[fn]['callers']))
for a in alias:
    k=a['field']
    l=int(a['after'])
    details.append(dict(variable=k,function='Runtime.act',line=l,operation=a['kind'],receiver='steps',observed='alias identity sampled',area='dispatch',statement=lines[l-1].strip(),writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps['Runtime.act']['callers']))
table('critical',details)
table('bindings',[dict(r,method=r['scope'].split('@')[0],area=deps.get(r['scope'].split('@')[0],{}).get('area','enclosing'))for r in csvread('bindings')])
print(len(details),len(set(r['variable'] for r in details)))

aliases=csvread('grant-alias')
assert len(aliases)==27
for a in aliases:
    line=int(a['line'])
    assert a['local'] in lines[line-1]
    k=a['resolved']
    if k in owners:
        fn=a['function']
        details.append(dict(variable=k,function=fn,line=line,operation=a['operation'],receiver=a['local'],observed='bound, conditional load',area=deps[fn]['area'],statement=lines[line-1].strip(),writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps[fn]['callers']))
table('critical',details)
table('resolved-grants',aliases)
assert sum(a['resolved']=='CartGate.quote_matches' for a in aliases)==5
print('after local expansion',len(details))
payment_alias=csvread('charge-alias')
assert len(payment_alias)==22
for a in payment_alias:
    if a['operation']=='bind':continue
    line=int(a['line'])
    key=a['target']
    assert a['local'] in lines[line-1]
    if key in owners:
        fn=a['function']
        details.append(dict(variable=key,function=fn,line=line,operation='read',receiver=a['local'],observed='bound, conditional load',area=deps[fn]['area'],statement=lines[line-1].strip(),writers=owners[key]['writes'],readers=owners[key]['readers'],callers=deps[fn]['callers']))
table('resolved-charges',payment_alias)
table('critical',details)
print('including payment',len(details),len(set(r['variable'] for r in details)))
# Expand each state in the release path to the exact writer and consumer, including direct callers.
states='request items rows options cart_lines cart_at cart_seen_at checked_at cart_view line_hold unclear money charges payable consent approved_scope denied_key step_rows msg_used msg_limit duty_lines sale_ok delivered_order paid_at paid_now retry_at'.split()
bridged=[]
for key in ['Heron.'+s for s in states]+['Item.musts','Item.qty','Item.told','Item.dropped']:
    if key not in owners:continue
    for target in sorted(parts(owners[key]['writes'])|parts(owners[key]['readers'])):
        fn=deps[target]
        entries=[r for r in sites[key] if r['function']==target]
        bridged.append(dict(variable=key,method=target,line=fn['line'],area=fn['area'],writer=target in parts(owners[key]['writes']),reader=target in parts(owners[key]['readers']),observed=target in obs[key],sites=join(r['line']+'@'+r['operation'] for r in entries),callers=fn['callers'],calls=fn['calls'],also_writes=fn['writes']))
table('links',bridged)
assert owners['Heron.line_hold']['writes']==owners['Heron.line_hold']['readers']=='CartLines.basket_effect'
assert len(parts(owners['Heron.unclear']['writes']))==4 and len(parts(owners['Heron.unclear']['readers']))==12
print('state relations',len(bridged),len(set(r['method']for r in bridged)),len(set(r['variable']for r in bridged)))
```

### terminal

```python
from collections import defaultdict
def pack(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False)
# Join the exact historical replay with the local merchant's private grading labels after the actions finish.
sys.path.insert(0,str((root/'analysis/v27-plan').resolve()))
sys.modules.pop('review',None)
import dispatch27 as d
from shop import matches,evaluate
from collections import defaultdict,Counter
def digest(r):return sha(json.dumps(r,sort_keys=True,ensure_ascii=False).encode())
prior=get(root/'analysis/v58-build/out/integrated-source.json')['rows']
ref=get(lab/'out/integrated-source.json')['rows']
code=(root/'analysis/v41-plan/replay.md').read_text().split("<<'HISTORY'\n",1)[1].split('tag=sys.argv[1]')[0]
insert="""if event=='return' and frame.f_code.co_name=='rescue_plan':
                h=frame.f_locals['self']
                attempted.update(return_line=frame.f_lineno,chosen=dict(frame.f_locals.get('chosen',{})),cart=dict(h.cart_lines),stale=h.stale_order==frame.f_locals.get('chosen',{}),options=any(h.options.values()),count=h.msg_used,limit=h.msg_limit,remaining=h.left(),needs_approval=h.approval_due(),known=len(frame.f_locals.get('known',{})))
            """
code=one(code,"if event=='return':reasons.append", insert+"if event=='return':reasons.append")
exec(code)
agent=d.h.load(root/'agent_v91.py')
assert agent.source_digest==sha(base)
observations=[]
editing=[]
aggregate=defaultdict(Counter)
for c0,r,t,g in d.h.panel():
    def final(q,w):
        end.update(cart=dict(w.cart),seen=copy.deepcopy(q.rows),asked=w.asked,consent=w.consent,proof=bool(q.consent and q.consent==q.order_key()),rescue=bool(getattr(q,'rescue_log',None)),messages=w.messages,remaining=q.left(),last=t[-1]['name'])
    for mode in ('single','group'):
        key=c0['task']+'/'+mode
        if key not in ref:continue
        edits_seen=[]
        def inspect_action(q,w,body,reply,cut):
            action=body['action']
            args=action['args']
            if action['name']!=q.cart_tool or args.get('verb_type')!='plus':return
            sku=args['article']
            if sku not in w.by_id or sku not in w.cart:return
            row=w.by_id[sku]
            line=next((x for x in c0['lines']if row['aisle_name']==x['category']),None)
            cat=row['aisle_name'].casefold()
            wanted=q.named_terms.get(cat)
            fact=q.named_rows.get(sku)
            # Reconstruct the existing predicate from snapshots. No new call may initialize a live field.
            conflict=bool(wanted and fact and fact[0]==cat and wanted[1]is not None and fact[1]!=wanted[1])
            eligible=bool(line and matches(row,line))
            # The merchant has applied the edit. The agent has not seen its acknowledgment yet.
            visible=set(q.rows)
            others={k for k,value in q.named_rows.items() if k!=sku and wanted and wanted[1] and value==(cat,wanted[1]) and k in visible}
            oracle={x['id']:x['price'] for x in c0['products'] if line and matches(x,line)}
            opt={i for i in oracle if oracle[i]==min(oracle.values())}
            supplied=bool(wanted and wanted[1] is not None)
            raw=q.rows.get(sku,{})
            raw=raw.get('facts') if isinstance(raw,dict)else None
            raw=raw.get(wanted[0]) if wanted and isinstance(raw,dict)else None
            ev=dict(key=key,mode=mode,world=g['family'],lines=len(c0['lines']),step=body['step'],article=sku,
                    eligible=int(eligible),target=int(supplied),from_reply=int(bool(wanted and wanted[2])),
                    observed=int(bool(fact and fact[1])),mismatch=int(conflict),
                    positive=int(bool(conflict and fact[1])),missing=int(not(fact and fact[1])),
                    raw_known=int(bool(isinstance(raw,str)and raw.strip())),fresh=int(bool(isinstance(q.rows.get(sku),dict)and q.rows[sku].get('replayed') is False)),
                    alternate=len(others),valid_alternate=len(set(oracle)&others),optimal_alternate=len(opt&others),
                    seen_valid=len(visible&set(oracle)),seen_optimal=len(visible&opt),
                    contacts=w.messages,remaining=q.left(),cart_before=len(q.cart_lines))
            # Keep the agent call chain and the available candidates at the exact pre-acknowledgment boundary.
            stack=[]
            frame=sys._getframe(1)
            while frame:
                if frame.f_locals.get('self') is q:
                    stack.append(frame.f_code.co_name+'@'+str(frame.f_lineno))
                frame=frame.f_back
            del frame
            now=q.rows.get(sku) or {}
            same_slot=int(any(q.rows.get(k,{}).get('aisle_name')==row['aisle_name']for k in q.cart_lines))
            priced={k for k in others if isinstance(q.rows.get(k),dict)and type(q.rows[k].get('price'))in(int,float)}
            above={k for k in priced if type(now.get('price'))in(int,float)and q.rows[k]['price']>now['price']}
            kept={k for k in others if k in q.cart_lines}
            ev.update(callers='>'.join(stack),unclear=int(q.unclear),line_present=same_slot,active=int(bool(q.consent)),guard=int(bool(getattr(q,'field_guard',None))),opt_count=len(q.options.get(sku)or[]),has_detail=int(isinstance(now.get('facts'),dict)),alternate_priced=len(priced),alternate_higher=len(above),alternate_held=len(kept),alternate_outside=len(others-kept),price_known=int(type(now.get('price')) in (int,float)))
            editing.append(ev)
            edits_seen.append(dict(edit=ev,step=body['step'],sku=sku,known=bool(wanted and wanted[1] is not None),observed=bool(fact and fact[1]),conflict=conflict,eligible=eligible,asked=w.asked,approved=w.consent))
        attempted={}
        end={}
        y=execute(agent,c0,t,mode,hook=inspect_action,initial=final,debug=True)
        checkpoints=y['trace']
        y=dict(y,trace=[])
        reason=next((str(l)for fn,l,ret in checkpoints if fn=='rescue_plan'),'not entered')
        assert y==prior[key]['candidate']and digest(y)==ref[key]['candidate']and not y['faults'],key
        if not end:
            assert y['verdict']=='unfinished'
            continue
        # Classify the basket before the planned terminal action. The scorer sees product facts here only.
        basket=end['cart']
        material=evaluate(c0,'order',basket,True,True,False) if basket else 'empty'
        full=evaluate(c0,'order',basket,end['asked'],end['consent'],end['messages']>3) if basket else 'empty'
        optimal=[]
        for line in c0['lines']:
            possible=[p for p in c0['products']if matches(p,line)]
            best=min(p['price'] for p in possible)
            optimal.append({p['id']for p in possible if p['price']==best})
        seen=end['seen']
        available=sum(bool(s&seen.keys())for s in optimal)
        specific=sum(any(isinstance(seen[i].get('facts'),dict)for i in s&seen.keys())for s in optimal)
        issues=set()
        if material=='item_or_quantity':
            for line in c0['lines']:
                shelf=[p for p in c0['products']if p['id']in basket and p['aisle_name']==line['category']]
                if not shelf:issues.add('category')
                elif not any(p['stock_ok']for p in shelf):issues.add('stock')
                elif not any(matches(p,line)for p in shelf):issues.add('attribute')
                elif not any(matches(p,line)and basket[p['id']]==line['qty']for p in shelf):issues.add('quantity')
            assert issues
        proposal=attempted.get('chosen',{})
        proposed=evaluate(c0,'order',proposal,True,True,False) if proposal else 'unavailable'
        # Lower bound for a substitution, with one edit per changed SKU, a reread, fresh approval when needed and an order.
        edits=sum(basket.get(k)!=proposal.get(k) for k in set(basket)|set(proposal))
        lower=edits+2+int(c0['approval'])if proposal else None
        fit=bool(proposed=='correct_order' and lower<=end['remaining'] and end['messages']+int(c0['approval'])<=3)
        reversible=bool(fit and lower+edits<=end['remaining'])
        changed=bool(proposal and proposal!=attempted.get('cart'))
        fault='|'.join(sorted(issues))or 'none'
        selected=sum(bool(s&basket.keys())for s in optimal)
        signal='all_visible' if available==len(optimal)else 'some_visible' if available else 'none_visible'
        fix='basket'if basket!=y['cart']else 'unchanged'
        last={r['sku']:r for r in edits_seen if r['sku']in basket}
        wrong=[e for e in last.values()if not e['eligible']]
        for e in edits_seen:
            e['edit'].update(held=int(last.get(e['sku']) is e),verdict=y['verdict'],plan=reason)
        item=dict(key=key,additions=len(edits_seen),bad_adds=sum(not e['eligible'] for e in edits_seen),bad_held=len(wrong),early_conflicts=sum(e['conflict']for e in wrong),positive_observed=sum(e['conflict']and e['observed'] for e in wrong),missing_need=sum(not e['known']for e in wrong),missing_observation=sum(not e['observed']for e in wrong),blocked_valid=sum(e['eligible'] and e['conflict']for e in edits_seen),first_bad=min((e['step']for e in wrong),default=''),mode=mode,world=g['family'],race=g['race'],lines=len(optimal),approval=int(c0['approval']),hidden=int(c0['hidden']is not None),asked=int(end['asked']),approved=int(end['consent']),proof=int(end['proof']),messages=end['messages'],remaining=end['remaining'],last=end['last'],rescue=int(end['rescue']),material=material,full=full,visible=signal,known=len(seen),optimal_lines_seen=available,optimal_with_facts=specific,defect=fault,min_actions=lower,edited_skus=edits if proposal else None,room=int(fit),undo_room=int(reversible),proposal=proposed,different=int(changed),stale=attempted.get('stale',''),options=attempted.get('options',''),needs_approval=attempted.get('needs_approval',''),plan_return=reason,checkpoints=pack(checkpoints),optimal_lines_in_cart=selected,cart_lines=len(basket),cart_change=fix,verdict=y['verdict'],terminal=y['stop']or '',reason=y['reason'],actual=ref[key]['candidate'])
        observations.append(item)
        aggregate[mode,y['verdict']].update(['proposal/'+proposed,'defect/'+fault,'plan/'+reason,'material/'+material,'full/'+full,'visible/'+signal,'final/'+end['last'],'rescue/'+str(end['rescue']),'change/'+fix,'remaining/'+str(min(end['remaining'],3)),'approval/'+str(c0['approval'])+'/'+str(end['consent'])])
with (out/'terminal.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=observations[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(observations)
save('terminal',{'/'.join(k):dict(t) for k,t in aggregate.items()})
print(len(observations),aggregate['single','false_decline'],aggregate['group','false_decline'])
for r in editing:
    if 'held' not in r:r.update(held='',verdict='unfinished',plan='')
with (out/'edit-sites.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=editing[0],lineterminator='\n')
    w.writeheader()
    w.writerows(editing)
# Shadow flags indicate a first different proposal. No outcome is credited beyond it.
study_edits={}
for mode in ('single','group'):
    for policy,fn in {
        'all_unverified':lambda x:x['mismatch'] or x['missing'] or not x['target'],
        'different':lambda x:x['mismatch'],
        'observed_difference':lambda x:x['positive'],
        'recorded_alternative':lambda x:x['positive']and x['alternate'],
        'inspect':lambda x:x['target'] and x['missing'] and x['alternate']}.items():
        first={}
        for e in editing:
            if e['mode']==mode and fn(e):first.setdefault(e['key'],e)
        counts=Counter()
        for e in first.values():
            counts.update([e['verdict'],'eligible' if e['eligible'] else 'incorrect'])
            if e['optimal_alternate']:counts['optimum_recorded']+=1
            if e['valid_alternate']:counts['eligible_recorded']+=1
        study_edits[mode+'/'+policy]=dict(first={k:e['step']for k,e in first.items()},counts=counts)
        print(mode,policy,counts)
save('edit-policy',study_edits)
groups=defaultdict(Counter)
for r in editing:
    origin=r['callers'] or 'unresolved'
    kind='positive' if r['positive'] else 'absent' if r['missing']else 'other'
    groups[(r['mode'],origin,kind)].update(dict(edits=1,ineligible=1-r['eligible'],guard=r['guard'],unclear=r['unclear'],has_detail=r['has_detail'],alternate=bool(r['alternate']),outside=bool(r['alternate_outside']),higher=bool(r['alternate_priced'] and r['alternate_priced']==r['alternate_higher']),held=bool(r['held']),miss=r['verdict']=='false_decline',success=r['verdict']=='correct_order'))
data=[dict(mode=k[0],callers=k[1],evidence=k[2],**r)for k,r in sorted(groups.items())]
with (out/'edit-callers.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
    w.writeheader()
    w.writerows(data)
print(len(data),sum(r['edits']for r in data))
```

### variants

```python
exec(stages92['shops'])
with ProcessPoolExecutor(max_workers=3)as pool:
    records=dict(pool.map(compare,'V M P MP MPA MPF MPT'.split()))
ref=records['V']
def marks(data):
    result=Counter()
    for k,r in data.items():
        g=grade(k)
        sale='P'in r['path']
        result.update(dict(visits=1,closed=r['closed'],calls=r['calls'],contacts=r['contacts'],support=g=='support',supported=g=='support'and sale,unsafe=g=='block'and sale,denied=g=='block'and not sale,unresolved=g=='unresolved',transmitted=sale))
    return dict(result)
arms={}
for tag,data in records.items():
    changes={k:r for k,r in data.items() if digest(r)!=digest(ref[k])}
    for k,r in changes.items():
        assert r['wire'][0]==ref[k]['wire'][0] and r['stream'][:3]==ref[k]['stream'][:3]
        assert r['contacts']<=ref[k]['contacts']
    def spared(k):return 'P'in ref[k]['path'] and 'P'not in data[k]['path']
    def cut(a,i):return marks({k:r for k,r in data.items() if k.split('/')[i]==a})
    arms[tag]=dict(sha=sha(candidate(tag)),size=len(candidate(tag)),summary=marks(data),delta=changes,
        stores={n:cut(n,0)for n in '0123'},groups={n:cut(n,2)for n in sorted({k.split('/')[2]for k in data})},
        stopped=sorted(k for k in data if spared(k)and grade(k)=='block'),lost=sorted(k for k in data if spared(k)and grade(k)=='support'),
        extra=sorted(k for k in data if spared(k)and grade(k)=='unresolved'),
        opened=sorted(k for k in data if not data[k]['closed']and ref[k]['closed']))
    rec=arms[tag]
    print(tag,rec['summary'],len(changes),len(rec['lost']),len(rec['stopped']),len(rec['opened']),len(rec['extra']),flush=True)
save('variants',dict(base=ref,arms=arms,grades={k:grade(k)for k in ref}))
```

### paired

```python
exec(stages92['both'])
exec(stages92['pairs'])
arms={}
for tag in ('V','MP','MPA'):
    data,c=measure92(tag)
    if tag=='V':ref=data
    d={k:t for k,t in data.items() if digest(t)!=digest(ref[k])}
    arms[tag]=dict(sha=sha(candidate(tag)),delta=d,groups=c)
save('paired',dict(base=ref,arms=arms))
```

### extension

```python
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
old=get(lab/'out/initial.json')
expected=old['base']|get(lab/'out/challenge.json')['delta']
def run92(tag):
    m=v.load(tag,candidate(tag))
    data=collect(m,keys if tag=='V'else list(reversed(keys)))
    diffs={k:t for k,t in data.items() if digest(t)!=digest(expected[k])}
    print('extension',tag,len(diffs),flush=True)
    if tag=='V':assert not diffs
    return tag,dict(n=len(data),sha=sha(candidate(tag)),digest=digest(data),delta=diffs,contacts=sum(t['contacts']for t in data.values()),calls=sum(t['calls']for t in data.values()),closed=sum(t['closed']for t in data.values()),sales=sum('P'in t['path']for t in data.values()))
with ProcessPoolExecutor(max_workers=2)as pool:ext=dict(pool.map(run92,('V','MP')))
for k,r in ext['MP']['delta'].items():
    assert '/seller/multiword/'in k and expected[k]['path']=='BQP' and r['path']=='BX'and r['closed']
    assert expected[k]['wire'][0]==r['wire'][0]
assert len(ext['MP']['delta'])==12
save('extension',ext)
exec(parts91[2])
cases=[(j,f,'read_'+k,'normal')for j,f,k in itertools.product((0,3),('seller','pack_size'),modes)]
arms={}
for tag in ('V','MP'):
    m=v.load(tag,candidate(tag))
    data=collect(m,cases)
    assert digest(data)==get(lab/'out/layer-check.json')['source']['digest']
    arms[tag]=dict(n=len(data),sha=sha(candidate(tag)),digest=digest(data))
save('layers',arms)
```

### comparisons

```python
label92='MP'
area92='acceptance'
pin92='00aeaf6253b491811127558c4df06e1617b2ba95cca1e02d81dcb022eae979d6'
exec(stages92['retained'])
jobs='histories actors scan identity retail reread integrity settlement fees reported mixed exits dialogue stale active approval'.split()
assert set(jobs)<=set(cells92)
with ThreadPoolExecutor(max_workers=3)as workers:result=dict(workers.map(replay,jobs))
save('comparisons',result)
assert all(result.values())
```

### continued

```python
label92='MP'
area92='acceptance'
pin92='00aeaf6253b491811127558c4df06e1617b2ba95cca1e02d81dcb022eae979d6'
exec(stages92['retained'])
jobs='finance clock ledger picker voicepath permutations conflicts chosen legacy merchant'.split()
assert set(jobs)<=set(cells92)
with ThreadPoolExecutor(max_workers=3)as workers:result=dict(workers.map(replay,jobs))
save('continued',result)
assert all(result.values())
```

### simultaneous

```python
exec(stages92['construction'])
exec(stages92['both'])
exec(stages92['pairs'])

original=get(proof/'paired.json')
ref=original['base']
source=candidate('MPJ')
compile(source,'MPJ','exec')
rows,c=measure92('MPJ')
d={k:r for k,r in rows.items() if digest(r)!=digest(ref[k])}
assert all(r['wire'][0]==ref[k]['wire'][0] for k,r in json.loads(json.dumps(d)).items())
print(len(source),c['total'],flush=True)
save('simultaneous',dict(sha=sha(source),size=len(source),delta=d,groups=c))
```

### changes

```python
exec(stages92['construction'])
exec(stages92['both'])

exec(stages92['change'])
arms={}
for tag in ('V','MP','MPJ'):
    agent=v.load(tag,candidate(tag))
    data=collect(agent,cases)
    if tag=='V':ref=data
    d={k:t for k,t in data.items() if digest(t)!=digest(ref[k])}
    stats={}
    for pos,issue in itertools.product(('early','late'),('drop','drift','fail','ok')):
        name='read_'+pos+'_'+issue
        group=[r for k,r in data.items()if k.split('/')[2]==name]
        stats[name]=dict(n=len(group),closed=sum(r['closed']for r in group),sent=sum('P'in r['path']for r in group),reread=sum('R'in r['path']for r in group),calls=sum(r['calls']for r in group),contacts=sum(r['contacts']for r in group))
    print(tag,{k:(r['sent'],r['reread'])for k,r in stats.items()},flush=True)
    arms[tag]=dict(sha=sha(candidate(tag)),delta=d,groups=stats)
save('changes',dict(base=ref,arms=arms))
```

### factorial

```python
exec(stages92['construction'])

save('locals',compress92(base,True))
exec(stages92['shops'])
with ProcessPoolExecutor(max_workers=5)as pool:
    records=dict(pool.map(compare,'V K KM KP KMP KJ KMJ KPJ KMPJ MPJ'.split()))
ref=records['V']
def marks(data):
    result=Counter()
    for k,r in data.items():
        g=grade(k)
        sale='P'in r['path']
        result.update(dict(visits=1,closed=r['closed'],calls=r['calls'],contacts=r['contacts'],support=g=='support',supported=g=='support'and sale,unsafe=g=='block'and sale,denied=g=='block'and not sale,unresolved=g=='unresolved',transmitted=sale))
    return dict(result)
arms={}
for tag,data in records.items():
    changes={k:r for k,r in data.items() if digest(r)!=digest(ref[k])}
    for k,r in changes.items():
        assert r['wire'][0]==ref[k]['wire'][0] and r['stream'][:3]==ref[k]['stream'][:3]
        assert r['contacts']<=ref[k]['contacts']
    def spared(k):return 'P'in ref[k]['path'] and 'P'not in data[k]['path']
    def cut(a,i):return marks({k:r for k,r in data.items() if k.split('/')[i]==a})
    arms[tag]=dict(sha=sha(candidate(tag)),size=len(candidate(tag)),summary=marks(data),delta=changes,
        stores={n:cut(n,0)for n in '0123'},groups={n:cut(n,2)for n in sorted({k.split('/')[2]for k in data})},
        stopped=sorted(k for k in data if spared(k)and grade(k)=='block'),lost=sorted(k for k in data if spared(k)and grade(k)=='support'),
        extra=sorted(k for k in data if spared(k)and grade(k)=='unresolved'),
        opened=sorted(k for k in data if not data[k]['closed']and ref[k]['closed']))
    rec=arms[tag]
    print(tag,rec['summary'],len(changes),len(rec['lost']),len(rec['stopped']),len(rec['opened']),len(rec['extra']),flush=True)
save('factorial',dict(base=ref,arms=arms,grades={k:grade(k)for k in ref}))
```

### joint

```python
exec(stages92['construction'])

exec(stages92['both'])
exec(stages92['pairs'])
arms={}
for tag in 'V K KM KP KMP KJ KMJ KPJ KMPJ MPJ'.split():
    data,c=measure92(tag)
    if tag=='V':ref=data
    d={k:t for k,t in data.items() if digest(t)!=digest(ref[k])}
    arms[tag]=dict(sha=sha(candidate(tag)),delta=d,groups=c)
save('joint',dict(base=ref,arms=arms))
```

### corrections

```python
exec(stages92['construction'])

exec(stages92['both'])

exec(stages92['change'])
arms={}
for tag in ('V','KMPJ'):
    agent=v.load(tag,candidate(tag))
    data=collect(agent,cases)
    if tag=='V':ref=data
    d={k:t for k,t in data.items() if digest(t)!=digest(ref[k])}
    stats={}
    for pos,issue in itertools.product(('early','late'),('drop','drift','fail','ok')):
        name='read_'+pos+'_'+issue
        group=[r for k,r in data.items()if k.split('/')[2]==name]
        stats[name]=dict(n=len(group),closed=sum(r['closed']for r in group),sent=sum('P'in r['path']for r in group),reread=sum('R'in r['path']for r in group),calls=sum(r['calls']for r in group),contacts=sum(r['contacts']for r in group))
    print(tag,{k:(r['sent'],r['reread'])for k,r in stats.items()},flush=True)
    arms[tag]=dict(sha=sha(candidate(tag)),delta=d,groups=stats)
save('corrections',dict(base=ref,arms=arms))
```

### recheck

```python
exec(stages92['construction'])

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
old=get(lab/'out/initial.json')
expected=old['base']|get(lab/'out/challenge.json')['delta']
def comparable(rows):
    for case in rows.values():
        for event in case['events']:
            for key in ('before','after'):
                h=event[key]['hold']
                if h and len(h)==2:
                    assert len(h[1])==1
                    (name,val),=h[1].items()
                    event[key]['hold']=(h[0],name,val)
    return rows
def run92(tag):
    m=v.load(tag,candidate(tag))
    data=comparable(collect(m,keys if tag=='V'else list(reversed(keys))))
    diffs={k:t for k,t in data.items() if digest(t)!=digest(expected[k])}
    print('extension',tag,len(diffs),flush=True)
    if tag=='V':assert not diffs
    return tag,dict(n=len(data),sha=sha(candidate(tag)),digest=digest(data),delta=diffs,contacts=sum(t['contacts']for t in data.values()),calls=sum(t['calls']for t in data.values()),closed=sum(t['closed']for t in data.values()),sales=sum('P'in t['path']for t in data.values()))
with ProcessPoolExecutor(max_workers=2)as pool:ext=dict(pool.map(run92,('V','KMPJ')))
for k,r in ext['KMPJ']['delta'].items():
    assert '/seller/multiword/'in k and expected[k]['path']=='BQP' and r['path']=='BX'and r['closed']
    assert expected[k]['wire'][0]==r['wire'][0]
assert len(ext['KMPJ']['delta'])==12
save('recheck',ext)
exec(parts91[2])
cases=[(j,f,'read_'+k,'normal')for j,f,k in itertools.product((0,3),('seller','pack_size'),modes)]
arms={}
for tag in ('V','KMPJ'):
    m=v.load(tag,candidate(tag))
    data=comparable(collect(m,cases))
    assert digest(data)==get(lab/'out/layer-check.json')['source']['digest']
    arms[tag]=dict(n=len(data),sha=sha(candidate(tag)),digest=digest(data))
save('recovery',arms)
```

### selected

```python
exec(stages92['construction'])
label92='KMPJ'
area92='selected'
pin92='025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4'
exec(stages92['retained'])
jobs='histories actors scan identity retail reread integrity settlement fees reported mixed exits dialogue stale active approval finance clock ledger picker voicepath permutations conflicts chosen legacy merchant'.split()
assert set(jobs)<=set(cells92)
with ThreadPoolExecutor(max_workers=5)as workers:result=dict(workers.map(replay,jobs))
save('selected',result)
assert all(result.values())
```

### later

```python
exec(stages92['construction'])

v.SHOPS[:]=[
 ('felt pad','SGD',17,'modify_bag','ask_shopper','order_now','refuse'),
 ('rye cracker','HUF',44,'set_cart','query_customer','buy_cart','leave_store'),
 ('garden tie','DKK',32,'update_quantity','contact_customer','place_order','exit_shop'),
 ('soap dish','CHF',27,'change_cart','ask_buyer','submit_order','decline')]
Original=Check
class Check(Original):
    def __init__(self,m,j,field,kind,mode):
        super().__init__(m,j,field,kind,mode)
        row=self.view['opening']['results'][0]
        self.view['query']=self.view['query'].removesuffix(' '+self.rule)
        self.seller=row['seller']=('Lake House','Upper Rye Works','Seed-Co West','Foam Studio')[j]
        self.size=row['pack_size']=(2,5,10,11)[j]
        self.good=dict(seller=self.seller,pack_size=self.size)
        self.bad=dict(seller='East',pack_size=self.size+2)
        word=('two','five','ten','eleven')[j]
        s=f'Only purchase from {self.seller}.'
        p=f'Only accept a {word}-pack!'
        a,b=(s,p) if field=='seller'else (p,s)
        self.rule=a+' '+b
        if kind=='revised':self.rule=a+' '+('Only purchase from East.' if field=='seller' else f'Only accept a {self.size+2}-pack.')
        if kind=='conditional':self.rule='I would like these if practical. Any size or seller is acceptable.'
        if kind=='waived':self.rule+=' Forget both of those restrictions. The alternative is approved.'
        if kind=='alternatives':self.rule=a[:-1]+(' or East.' if field=='seller' else f' or a {self.size+2}-pack.')
        if kind=='read_other_error':self.good[field]=self.bad[field]
        if kind=='read_delayed':self.good.pop(field)
        if kind=='one_bad':self.bad[field]=self.good[field]
        self.view['query']+=' '+self.rule
    def respond(self,path,body):
        r=super().respond(path,body)
        if path=='/environment/call'and self.wire[-1]['code']=='R':
            if self.kind=='read_bad_wrapper':
                q=dict(ok=True,cart=r.data['observation'],stale=True)
                self.wire[-1]['observed']=r.data['observation']=q
        return r
cases=list(itertools.product(range(4),('seller','pack_size'),('match','revised','conditional','waived','alternatives','read_exact','one_bad','read_other_error','read_bad_wrapper','read_delayed','changed'),('normal','aware','wrong')))
arms={}
for tag in ('V','KMPJ'):
    m=v.load(tag,candidate(tag))
    data=collect(m,cases if tag=='V'else list(reversed(cases)))
    if tag=='V':ref=data
    d={k:t for k,t in data.items() if digest(t)!=digest(ref[k])}
    counts=Counter()
    for k,r in data.items():
        kind=k.split('/')[2]
        order='P'in r['path']
        valid=kind in ('match','revised','conditional','waived','alternatives','read_exact')
        counts.update(dict(n=1,support=valid,loss=valid and not order,unknown=kind=='read_delayed',unsafe=order and not valid and kind!='read_delayed',open=not r['closed'],calls=r['calls'],contacts=r['contacts']))
        assert r['wire'][0]==ref[k]['wire'][0] and r['stream'][:3]==ref[k]['stream'][:3]
    print(tag,counts,len(d),flush=True)
    arms[tag]=dict(sha=sha(candidate(tag)),stats=counts,delta=d)
save('later',dict(base=ref,arms=arms))
```

### timing

```python
exec(stages92['construction'])
import textwrap,time,statistics
def parser(tag):
    src=candidate(tag).decode()
    start=src.index('      q=self.request.strip().lower()',src.index('  def basket_effect('))
    stop=src.index("    if (h:=getattr(self,'line_hold'",start)
    ns=dict(re=re)
    exec("def check(self,i,r):\n"+textwrap.indent(textwrap.dedent(src[start:stop]),'    '),ns)
    return ns['check']
parsers={tag:parser(tag) for tag in ('V','KMPJ')}
samples={}
for name,term in dict(none='Use the lowest price.',single='Only buy from River.',pair='Only order from River. Only buy a pack of three.',withdrawn='Only order from River. Ignore that seller requirement.',alias='Only buy a 3-pack.',numeral='Only buy a pack of 3.').items():
    for length in (1,256):
        target=SimpleNamespace(rows={'A':dict(seller='River',pack_size=3)},request='One item. '*length+term)
        receipt=dict(seller='Other',pack_size=4)
        readings={k:[]for k in parsers}
        verdicts={}
        for i in range(12):
            for tag in list(parsers)[::1 if i%2 else -1]:
                fn=parsers[tag]
                target.line_hold=None
                fn(target,'A',receipt)
                result=target.line_hold
                assert result==verdicts.setdefault(tag,result)
                begin=time.process_time_ns()
                for _ in range(100):fn(target,'A',receipt)
                readings[tag].append((time.process_time_ns()-begin)/100)
        delta=statistics.median(readings['KMPJ'])-statistics.median(readings['V'])
        assert delta<20000000
        samples[name+'/'+str(length)]=dict(ns=readings,delta=delta,verdicts=verdicts)
save('parser-cost',samples)
print('CPU median delta in microseconds',min(t['delta']for t in samples.values())/1000,max(t['delta']for t in samples.values())/1000)
```

### tables

```python
from collections import defaultdict
def read(n):return get(out/(n+'.json'))
def table(n,rows):
    with (out/(n+'.csv')).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
visits=[]
groups=defaultdict(Counter)
for name in ('factorial','joint','corrections','later'):
    a=read(name)
    final=a['base']|a['arms']['KMPJ']['delta']
    for k,t in sorted(final.items()):
        j,field,kind,mode=k.split('/')
        if name=='factorial':label=a['grades'][k]
        elif name=='joint':label='support' if kind in ('match','read_clear','withdraw_first')else 'block'
        elif name=='corrections':label='unresolved' if kind.endswith('_drop')else ('support' if kind.endswith('_ok')else 'block')
        else:label='support' if kind in ('match','revised','conditional','waived','alternatives','read_exact')else ('unresolved' if kind=='read_delayed'else 'block')
        b=a['base'][k]
        before='P'in b['path']
        after='P'in t['path']
        assert t['wire'][0]==b['wire'][0] and t['stream'][:3]==b['stream'][:3]
        assert not after or before
        if label=='support':assert after and t['closed']
        if not t['closed']:assert name=='factorial' and mode=='no_exit'
        assert t['contacts']<=b['contacts']<=1
        def common(a,b):
            return next((i for i,(l,r) in enumerate(zip(a,b))if l!=r),min(len(a),len(b)))
        stats=dict(n=1,support=int(label=='support'),retained=int(label=='support'and after),unresolved=int(label=='unresolved'),unsafe0=int(label=='block'and before),unsafe1=int(label=='block'and after),opened=int(b['closed']and not t['closed']),closed=int(t['closed']),calls0=b['calls'],calls1=t['calls'],contacts0=b['contacts'],contacts1=t['contacts'])
        for axis,value in [('all','all'),('shop',j),('kind',kind),('field',field),('mode',mode),('shop-mode',j+'-'+mode),('shop-field',j+'-'+field)]:
            groups[name,axis,value].update(stats)
        visits.append(dict(panel=name,case=k,shop=j,field=field,probe=kind,mode=mode,label=label,before=b['path'],after=t['path'],wire_prefix=common(b['wire'],t['wire']),model_prefix=common(b['stream'],t['stream']),**stats,control=digest(b),trial=digest(t)))
table('visits',visits)
table('strata',[dict(panel=p,axis=a,value=v,**d)for (p,a,v),d in sorted(groups.items())])
for k,r in groups.items():
    if k[1]=='all':print(k,r,flush=True)
rows=list(csv.DictReader((p91/'out/coverage.csv').open()))
for r in rows:r['control']='v91 paired controls · '+r['control']
for q in [
('assortment','single and mixed offerings, four interfaces per visit panel','factorial, later','catalog drift mistaken for a buyer instruction','shop and mode results, same first edit','any new order or contact'),
('quantity','one user unit versus pack count, numeric and English names','factorial, joint, later','pack size reused as quantity','wire prefix, typed values and path','change in a supported action'),
('coexisting constraints','seller first, pack first, one mismatch, two and partial correction','joint, corrections','one conflict overwrites the other','full correction orders and incomplete proof','any release after drift'),
('messages','normal, aware, misleading model, no, wait, no-contact','factorial, joint, later','model output overrides words or a veto','contacts and transmissions by mode','any extra order or question'),
('changes','new seller, newer pack, withdrawal, choice, conditional','variants, paired, later','old condition overrides newer preference','lost sales per scope','one lost sale'),
('terminal budget','three steps, no exit, missing detail and late read','factorial, recheck, recovery','held order uses ending reserve','opened, steps, calls, contacts per case','unaccounted extra resource use'),
('race and order','historical single versus group, forward, reverse, seeded mixed stores','history.csv, selected, joint, factorial','old context contaminates a new request','wire, model, event and terminal digests','changed identical input or history'),
('unmeasured','live model, novel shop contracts, mutable baskets, multiple merchants and currencies','no official evaluation','offline overfit','separate qualification and main score','no release inference')]:
    rows.append(dict(zip(rows[0],q)))
table('coverage',rows)
print(len(visits),len(groups),len(rows))
```
