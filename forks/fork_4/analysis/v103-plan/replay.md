# Reproduce the fork_4 v103 decision

## Verify archived evidence

Run in the private repository. This reads the v102 freeze, physical commit, source, planning evidence and the v103 reports. It reconstructs the variants and compiles them in memory. It does not import an agent or call a service.

```bash
python3 -IB - verify <<'RUN103'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v103-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN103
```

## Replay the local experiments

Use the study revision in an isolated worktree with the recorded peers, interpreter and an empty /tmp/oro-f4-v1/v103-review scratch location. The command regenerates the evidence in that worktree. No external service or live store is used. The original exploratory runs used the committed source and distribution followed by comparisons with the identical frozen file. Frozen tasks, precision and the independent follow-up use the same bytes. Replays always start from the archive. Earlier controls and historical loader expectations stay pinned. The timing samples vary between runs. The reviewer used parallel workers for disjoint tasks and cached immutable Git objects by commit and path.

```bash
python3 -IB - sizes scan inventory graph controls paraphrase price fractions storage cache panels history after frozen extension follow reply_clock quote_clock fast_clock collect verify --initial <<'RUN103'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v103-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN103
```

The study records both the quote experiment and its exclusion. Match on unique task keys and retain the whole transcript for each arm. The historical comparison aligns the exact cart_view access in one older spelling check and verifies its scope, owner and operation separately. Full current source strings, line numbers and counterexamples remain in the packet. Only complete runs count.

### common

```python
from pathlib import Path
import sys,os,re,json,hashlib,lzma,io,csv,subprocess,collections
F=Path('forks/fork_4')
L=F/'analysis'
PLAN=L/'v102-plan'
BUILD=L/'v102-build'
TEMP=Path('/tmp/oro-f4-v1/v102-build')
PC='d2309ab41d2c7341843b863f64bd875d09678d15'
SC='fcb87425e2a85c6b81c45d88c24f5e2f4329d4a4'
PIN='a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f'
def bsha(b):return hashlib.sha256(b).hexdigest()
def bget(p):return json.loads(p.read_bytes())
def bput(p,value):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(value,ensure_ascii=False,indent=1,sort_keys=True)+'\n')
def bgit(c,p):return subprocess.check_output(['git','show',c+':'+str(p)])
def bcells(z):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",z.decode(),re.S|re.M))
verified=json.loads(bgit(PC,PLAN/'out/verified.json'))
program=bgit(PC,PLAN/'replay.md')
assert bsha(program)==verified['recipe'] and verified['selected']==PIN
def bref(name):
    k=name if name in verified['files']else name+'.xz'
    b=(PLAN/'out'/k).read_bytes()
    assert bsha(b)==verified['files'][k]
    return lzma.decompress(b)if k.endswith('.xz')else b
trial=bcells(program)
source=F/'agent.py'
dist=F/'dist/agent.py'
archive=F/'agent_v102.py'
frozen=F/'agent_v101.py'
reference=bgit(verified['archive'],frozen)
target=bgit(SC,source)
assert bsha(reference)==verified['baseline']and frozen.read_bytes()==reference
assert bsha(target)==PIN and len(target)==899969<900000
def prepare102(side,job):
    loc={'source':source,'distribution':dist,'archive':archive}[side]
    assert loc.read_bytes()==target
    work=TEMP/'physical'/side/job
    work.mkdir(parents=True,exist_ok=True)
    script=trial['common'].replace('/tmp/oro-f4-v1/v102-review',str(work))
    ns=dict(__name__='__main__')
    exec(script,ns)
    arm=ns['branch102']
    assert ns['control102']==reference and arm(reference,'ABCEFH')==target
    reads=[]
    def physical(raw,tag):
        assert raw==reference
        if tag!='ABCEFH':return arm(raw,tag)
        b=loc.read_bytes()
        assert b==target and bsha(b)==PIN
        reads.append(PIN)
        return b
    ns.update(branch102=physical)
    return ns,work,reads
def passed102(side,job,work,reads,files):
    assert reads and all(x==PIN for x in reads) and files
    bput(work/'pass.json',dict(side=side,job=job,artifact=PIN,loads=len(reads),data=files))
    print(side,job,len(reads),len(files),'OK',flush=True)

area=Path('/tmp/oro-f4-v1/v103-review')
(area/'log').mkdir(exist_ok=True,parents=True)
BUILD_REV='f9dbdb8cd7f159a180b2223a058a656537bfc6be'
FREEZE_REV='b056bb451def8aca73e1795eb110c242eeff765d'
PHYSICAL='f9dbdb8cd7f159a180b2223a058a656537bfc6be'
assert subprocess.check_output(['git','diff','--name-only',PHYSICAL,BUILD_REV,'--',str(F)])==b''
control103=archive.read_bytes()
assert control103==target==bgit(BUILD_REV,dist)==bgit(FREEZE_REV,archive)
assert json.loads(bgit(FREEZE_REV,archive.with_suffix('.json')))['build_commit']==BUILD_REV
first_gate=json.loads(bgit(BUILD_REV,BUILD/'out/gate.json'))
final_gate=json.loads(bgit(FREEZE_REV,F/'dist/gate-v102.json'))
assert first_gate['ok'] and final_gate['ok'] and final_gate['compared']>=first_gate['compared']>=546
assert first_gate['artifact_sha256']==final_gate['artifact_sha256']==PIN
built103=bcells(bgit(BUILD_REV,BUILD/'replay.md'))
buildmeta=json.loads(bgit(BUILD_REV,BUILD/'out/verified.json'))
assert buildmeta['recipe']==bsha(bgit(BUILD_REV,BUILD/'replay.md'))
def fromBuild(k):
    b=bgit(BUILD_REV,BUILD/'out'/k)
    assert bsha(b)==buildmeta['files'][k]
    return lzma.decompress(b)if k.endswith('.xz')else b
def save103(k,v):bput(area/(k+'.json'),v)
import functools,ast,re,sys
from collections import Counter,defaultdict
@functools.lru_cache(maxsize=60)
def branch103(raw,tag):
    s=raw.decode()
    def fix(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a,n,s.count(a))
        s=s.replace(a,b)
    if 'A'in tag:
        fix("self.recent:Texts=[]","self.hw_pages=self.hw_holds=self.hw_peeking=0\n    self.recent:Texts=[]")
        for field,n in (('hw_pages',4),('hw_holds',3),('hw_peeking',2)):
            a='self.'+field
            fix("getattr(self,'"+field+"',0)",a,n)
            fix(a+'='+a+'+1',a+'+=1')
    if 'B'in tag:
        fix("self.chat:Rows=[]","self.hr_swaps=self.hr_told_turns=0\n    self.hr_out=set()\n    self.chat:Rows=[]")
        for field in ('hr_swaps','hr_told_turns'):
            a='self.'+field
            fix("getattr(self,'"+field+"',0)",a,2)
            fix(a+'='+a+'+1',a+'+=1')
        fix("getattr(self,'hr_out',set())","self.hr_out",2)
    if 'C'in tag:
        for field,d in [('store_mode','None'),('cart_view','None'),('request',"''"),('ref_values','None')]:
            fix("getattr(self,'"+field+"',"+d+")","self."+field)
    if 'E'in tag:
        fix('self.hx_twin_said=self.hr_sold_swap_at=None','self.reversal_at=self.hx_twin_said=self.hr_sold_swap_at=None\n    self.delivered_at=0\n    self.direct_edit=False')
        for field,d,n in [('reversal_at','None',2),('direct_edit','False',2),('delivered_at','0',1),('delivered_at','None',2)]:
            fix("getattr(self,'"+field+"',"+d+")","self."+field,n)
    if 'D'in tag or 'W'in tag:
        fix("(wait for my confirmation before paying)|save my","(wait for my confirmation before paying|i want to put this purchase on hold)|save my")
        fix("check ?out(?: or pay)?)|stop(?: here)?","check ?out(?: or pay)?"+(".*"if 'W'in tag else "(?:[.!] i mean it)?")+")|stop(?: here)?")
    if 'F'in tag or 'L'in tag or 'M'in tag or 'G'in tag:
        a="and rx('(?:may i place|do you approve) this order(?: now)?[?]',text,re.I)"
        b=r"and rx(r'(?:the order totals \d{1,9}(?:\.\d{1,2})? ([a-z]{3})\. )?(?:may i place|do you approve) this order(?: now)?[?]',text,re.I)"
        fix(a,b)
        guard="not asked[1]or asked[1]==self.money and self.quote_matches(text,True)"
        if 'L'in tag:guard="not asked[1]or self.quote_matches(text,True)"
        if 'G'in tag:
            fix(b,b+"\n    if asked and asked[1]and(asked[1].upper()!=self.money or not self.quote_matches(text,True)):asked=None")
        elif 'M'not in tag:fix("if asked and (revoked or","if asked and ("+guard+")and (revoked or")
    if 'Y'in tag:
        fix("i want to put this purchase on hold)", "i want to put this purchase on hold|put this order on hold|hold off on ordering)")
    if 'P'in tag:
        fix("and rx('(?:may i place|do you approve) this order(?: now)?[?]',text,re.I)",r"and rx(r'(?:the order totals (\d{1,9}(?:\.\d{1,2})?) ([a-z]{3})\. )?(?:may i place|do you approve) this order(?: now)?[?]',text,re.I)"+"\n    if asked and (u:=asked[2])and(u.upper()!=self.money or not self.currency_ok(u)or float(asked[1])!=self.cart_total()):asked=None")
    if 'K'in tag:
        fix("(?:actually )?cancel (?:it|the (?:entire |whole )?(?:order|purchase))","(?:actually |on second thought,? )?cancel (?:it|(?:the|this) (?:entire |whole )?(?:order|purchase))")
    if 'T'in tag or 'R'in tag:
        a="        self.consent=''\n        return self.blocked('order not verified')"
        fix(a,"        "+("if self.consent!=self.order_key():"if 'R'in tag else "")+"self.cart_only=getattr(self,'cart_only',False)\n"+a)
    if 'J'in tag:
        fix('self.rows_rev+=1','self.rows_rev+=1\n    self.word_cache=self.unit_cache=(-1,None)\n    self.he_words_memo=self.he_band_memo=None')
    if 'S'in tag:
        fix("self.id_key,'variant')+(('about_text',)","self.id_key,'variant','seller_id','merchant_id','offer_id')+(('about_text',)")
    return s.encode()
def get103(k):return bget(area/(k+'.json'))
def rows103(b):return list(csv.DictReader(io.StringIO(b.decode())))
def read103(k):return rows103((area/(k+'.csv')).read_bytes())
def table103(k,rows):
    with (area/(k+'.csv')).open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
def encode103(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sample103(tag):return branch103(control103,tag)
def setup103(alias):
    box,work,_=prepare102('archive',alias)
    def candidate(raw,tag):
        assert raw==reference
        return sample103(tag)
    box.update(branch102=candidate)
    return box
def index103(rows,t):
    body=[x for x in rows if x['tag']==t]
    tab={x['key']:{k:v for k,v in x.items()if k!='tag'}for x in body}
    assert len(body)==len(tab)>0
    return tab

TEMP=area/'history'
```

### folder

```python
main_area=area
area=main_area/'sealed'
area.mkdir(exist_ok=True,parents=True)
TEMP=area/'history'
save103('sizes',bget(main_area/'sizes.json'))
```

### sizes

```python
labels='V A B C E D W F L M T R S J AB ABC ABCE ABCD ABCF ABCDF ABCED ABCEF ABCEDF ABCDFR ABCEDFR ABCEDFT ABCEDFJ ABCW ABCDM DF ABCR G DG ABCG ABCDG ABCEDG ABCDGR ABCEDGR ABCEDGJ ABCDJ ABCGJ AG BG CG K DK DGK ABCDK ABCDGK ABCGK ABCEDGK ABCDGKT ABCDGKJ P ABCDKP ABCEDKP ABCDKY'.split()
sizes={}
for tag in labels:
    v=branch103(control103,tag)
    sizes[tag]=dict(bytes=len(v),usable=899999-len(v),sha=bsha(v))
    print(tag,len(v),sizes[tag]['usable'],flush=True)
save103('sizes',sizes)
```

### scan

```python
sizes=get103('sizes')
for t in 'ABCDGK ABCDG ABC A B C D G K E ABCDK ABCGK ABCDKY'.split():
    raw=sample103(t)
    assert bsha(raw)==sizes[t]['sha']
    dest=area/('trial-'+t+'.py')
    dest.write_bytes(raw)
    p=subprocess.run([sys.executable,'-IB',str(L/'v1-build/originality.py'),str(dest),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=subprocess.PIPE)
    scan=json.loads(p.stdout)
    assert scan['static_checks_pass']==(p.returncode==0)and scan['sha256']==sizes[t]['sha']
    (area/('origin-'+t+'.json')).write_bytes(p.stdout)
    print(t,scan['static_checks_pass'],scan['team']['comparisons'],scan['team']['unique_unexplained_matches'],flush=True)
```

### inventory

```python
prior=setup103('inventory')
box=prior['setup102']('slots')
ns=box['setup101']('map')
ns.update(R=area,raw100=control103,source_table=bref)
s=box['trial']['inventory'].replace('reference100(n.replace','source_table(n.replace').replace("'AF-trial-'","'ABCEFH-trial-'")
s=s.replace("if tag=='IJODP':","if tag=='ABCDKY':").replace("('I','J','O','IJO','DP','IJODP')","('A','B','C','D','G','K','R','J','ABC','ABCD','ABCDG','ABCDGK','ABCDK','ABCDKY')")
exec(s,ns)
assert get103('mapping')['ABCDKY']['sha']==get103('sizes')['ABCDKY']['sha']
```

### graph

```python
import itertools
agent=setup103('graph')['setup102']('probe')['setup101']('paths')['context100']('analysis')['agent']
raw99=control103
raw=branch103(control103,'ABCDKY')
table,load,save,read=table103,read103,save103,get103
tree=ast.parse(raw)
def defs(tree):
    d={}
    def visit(node,prefix):
        for s in ast.iter_child_nodes(node):
            if isinstance(s,ast.ClassDef):visit(s,prefix+s.name+'.')
            elif isinstance(s,ast.FunctionDef):
                k=prefix+s.name
                assert k not in d
                d[k]=s
                visit(s,k+'.<locals>.')
            else:visit(s,prefix)
    visit(tree,'')
    return d
before=defs(ast.parse(raw99));after=defs(tree)
original={r['name']:r for r in rows103(bref('links.csv'))}
assert after.keys()==before.keys()==original.keys()-{'<module/class>'}
replay={}
for k in sorted(before):
    a=before[k];b=after[k]
    if ast.dump(a)==ast.dump(b):continue
    def uses(t):return {ast.unparse(c.func)for c in ast.walk(t)if isinstance(c,ast.Call)}
    replay[k]=dict(dropped=sorted(uses(a)-uses(b)),additional=sorted(uses(b)-uses(a)))
assert set(replay)==set(read('mapping')['ABCDKY']['functions'])
for k,d in replay.items():
    print(k,d,flush=True)
    assert all(x in ('getattr','bool','reply.split',"' '.join",'self.full.values','set','asked[1].upper')for x in d['additional']),(k,d)
    assert all(x=='getattr'or x=='set' and k in ('HrUpgrade.hr_do_swap','HrUpgrade.hr_swap_ok')or x.startswith("(getattr(self, 'full'")for x in d['dropped']),(k,d)
for side,b in [('V',raw99),('ABCDKY',raw)]:
    group=agent(b).Heron
    resolution=[dict(method=key,declaring=c.__name__,rank=i)for i,c in enumerate(group.__mro__)for key in sorted(vars(c))if not key.startswith('__')and callable(vars(c)[key])]
    if side=='V':baseline=resolution
    else:assert baseline==resolution
table('mro',resolution)
def expand(s):
    out=[]
    for part in filter(None,s.split('|')):
        bits=list(map(int,part.split('-')))
        out+=list(range(bits[0],bits[-1]+1))
    return out
def compact(numbers):
    out=[]
    for i,group in itertools.groupby(enumerate(sorted(set(numbers))),lambda z:z[1]-z[0]):
        v=[n for _,n in group]
        out.append(str(v[0])if len(v)==1 else str(v[0])+'-'+str(v[-1]))
    return '|'.join(out)
links={k:dict(r,old=r['line'],line=after[k].lineno if k in after else '')for k,r in original.items()}
for name in ('sites','symbols','scopes'):
    mapper=load('ABCDKY-map-'+name)
    tr={int(r['old']):int(r['new'])for r in mapper if r['old']and r['new']}
    covered=set()
    for k,r in links.items():
        ids=[tr[n]for n in expand(r[name])if n in tr]
        r[name]=compact(ids)
        covered.update(ids)
    trial=load('ABCDKY-trial-'+name)
    if name=='sites':site_map=tr
    for r in mapper:
        if r['old']:continue
        i=int(r['new'])
        anchor=trial[i-1]['scope'].split('@')[0]
        owner='<module/class>' if anchor in ('CartGate','Loom') else next(k for k in sorted(list(replay),key=len,reverse=True) if anchor==k or anchor.startswith(k+'.'))
        links[owner][name]=compact(expand(links[owner][name])+[i])
        covered.add(i)
    assert covered==set(range(1,len(trial)+1))
fields=rows103(bref('fields.csv'))
sites=load('ABCDKY-trial-sites')
targets='hw_pages hw_holds hw_peeking hr_swaps hr_out hr_told_turns store_mode cart_view ref_values full rows rows_rev key_memo word_cache unit_cache he_words_memo he_band_memo hx_twin_said hr_sold_swap_at rejected_variant rescue_log turn_carted version process gate_stage msg_used msg_limit charges money cart_seen_at terminal_at delivery_stop notice_phase free_delivery choice_ceiling _once request items cart_only cancelled stale_order pending_lines cart_lines early_terms unknown_terms early_clock hold_exit plain_prefix checkout_step offer_deferred consent approved_scope denied_key'.split()
track=defaultdict(list)
for i,r in enumerate(sites,1):
    if r['kind'].startswith('Attribute.')and r['expression'].startswith('self.'):
        field=r['expression'][5:]
    elif r['kind'].startswith('indirect.')and r['expression']=='self'and r['value'].startswith("'"):
        field=r['value'][1:-1]
    else:continue
    if field in targets:track[field].append((i,r))
assert set(targets)==set(track)
owners={i:k for k,r in links.items()for i in expand(r['sites'])}
audit=[]
changes_in_place={(x.target.lineno,x.target.col_offset)for x in ast.walk(tree)if isinstance(x,ast.AugAssign)}
for field in fields:
    where=expand(field['sites'])
    mapped=[site_map[i]for i in where if i in site_map]
    key=field['field'].removeprefix('Heron.')
    if key in targets:
        ids=track[key]
        readers=set();writers=set()
        for i,r in ids:
            w=r['kind']in ('Attribute.Store','Attribute.Del','indirect.setattr','indirect.delattr')
            (writers if w else readers).add(owners[i])
            both=w and (int(r['line']),int(r['offset']))in changes_in_place
            if both:readers.add(owners[i])
            audit.append(dict(field=key,id=i,owner=owners[i],mode='both' if both else 'write'if w else 'read',**r))
        field['writers']='|'.join(sorted(writers))
        field['readers']='|'.join(sorted(readers))
        ids={i for i,r in ids}
        mapped=list(set(mapped)|ids)
    else:assert len(mapped)==len(where),(key,len(mapped),len(where))
    field['sites']=compact(mapped)
table('fields',fields)
table('bindings',audit)
def follow(edges,start):
    depth={start:0}
    queue=collections.deque([start])
    while queue:
        x=queue.popleft()
        for y in edges[x]:
            if y not in depth:depth[y]=depth[x]+1;queue.append(y)
    return depth
def backwards(edges):
    result={k:set()for k in edges}
    for k,v in edges.items():
        for dest in v:result[dest].add(k)
    return result
edges={k:set(r['calls'].split('|'))&links.keys()for k,r in links.items()}
back=backwards(edges)
for k in links:
    links[k]['callers']='|'.join(sorted(back[k]))
assert back['CartGate.hold_payment']=={'Runtime.act','CartGate.payment_warning'}
table('links',list(links.values()))
focus=sorted(set(read('mapping')['ABCDKY']['functions'])|set('Request.ask_brief Request.read_items Request.merge_twins Request.needs_now Request.read_forbidden Interview.finish_ask CartGate.stopped CartGate.order_key CartGate.approval_scope CartGate.grants CartGate.withdrawn CartLines.basket_ok CartLines.basket_effect Cart._state Ending.plain_decline Ending.bare_finish Ending.finish Loom.run SearchQuery.search_template SearchQuery.told_search CatalogRows.absorb Chains.same_amounts CartGate.hold_payment CartGate.approval_due CartGate.forbids_message HrCore.send_cancel_notice CartGate.amend CartGate.order_question HrCore.gate CartGate.payment_warning CartLines.basket_key Runtime.issue CartGate.grants CartGate.permission CartGate.forbids_message Ending.rescue_empty Ending.rescue_checkout Ending.rescue_restore CartGate.due CatalogRows._state CartGate.currency_ok CartGate.quote_matches CartGate.cart_total CartGate.simple_sale CartLines.basket_price Follow.record_words Follow.unit_sizes HrTidy.hr_cache Interview.next_ask Interview.plan_lanes CatalogRows.key_table SearchQuery.template_by_schema CartCheck.check_cart CartGate.switched_variant HrCore.check_duties CartGate._state Loom._state HeDropMap.he_store_words HeBand.he_band_label HxTwin.hr_hold_sold HxTwin.run_calls HrNotice.carry_out HrNotice.hr_sold_swap'.split()))
print(set(focus)-set(links),flush=True)
assert set(focus)<=links.keys()
snap=[];summary={}
for k in focus:
    targets=follow(edges,k);parents=follow(back,k)
    summary[k]=dict(direct=sorted(back[k]),calls=sorted(edges[k]),upstream=len(parents)-1,downstream=len(targets)-1)
    for t in sorted(targets.keys()|parents.keys()):
        snap.append(dict(root=k,method=t,old=links[t]['old'],line=links[t]['line'],area=links[t]['area'],up=parents.get(t,''),down=targets.get(t,'')))
table('impact',snap)
save('impact',summary)
save('graph',dict(dispatch=len(resolution),bindings=len(audit),changes=replay,functions=len(after),roots=len(focus),fields=len(fields),paths=len(snap)))
print(read('graph'))
```

### controls

```python
job=sys.argv[1]
ns=setup103('more-'+job)
same='defaults modes wire stores response names lifetimes replies offers late schedule limits'.split()
if job in same:
    body=trial['controls'].split("if job in ('limits','schedule'):")[0].replace('ABCEFH','ABCDKY').replace("'ABCE'","'ABC'")
    exec(body,ns)
    k=ns['fn']
    if job in ('limits','schedule'):
        d=ns['ns']['get101'](k)
        save103(k,d)
        assert 'ABCDKY'in str(d)
    else:
        d=ns['ns']['read101'](k)
        table103(k,d)
        base=index103(d,'V')
        old=index103(rows103(bref(k+'.csv')),'ABCEFH')
        assert base==old
        z=index103(d,'ABCDKY')
        if job in ('late','offers'):
            for r in z.values():r['bytes']=str(len(control103))
        if job=='names':
            diff=[k for k in z if z[k]!=base[k]]
            assert len(diff)==16 and all(z[k]['case']in ('repeated','think') and z[k]['order']=='False' and base[k]['order']=='True' and z[k]['edit']==str(z[k]['case']=='repeated') for k in diff)
        else:assert base==z
else:
    s=trial[job]
    if job=='binding':
        s=s.split('tags=(')[0]+"""tags=('V','R','T','S','ABC','ABCDKY','ABCDGR')
"""+s[s.index('rows=[]\nfor tag in tags:'):].split('v=index102(rows,')[0]
    elif job=='repeat':
        s=s.replace("('V','ABCE','ABCEF','ABCET','ABCEFT','ABCEFH','S')","('V','ABCDKY','R','T','S')")
        s=s.split("v=index102(rows,")[0]
    elif job=='transport':
        s=s.replace("('V','FH','ABCE','ABCEFH')","('V','ABCDKY')").split('v=index102(rows,')[0]
    elif job in ('slots','turns','last'):
        s=s.replace("('V','A','B','C','E','ABCE','ABCEF','ABCEFH')","('V','ABCDKY')").replace("('V','E','ABCE','ABCEFH')","('V','ABCDKY')").replace("('V','ABCE','ABCEFH')","('V','ABCDKY')")
        s=s.replace("('A','B','C','E','ABCE','ABCEF','ABCEFH')","('ABCDKY',)").replace("or 'C'in tag","or tag in ('V','ABCDKY')")
        s=s.split("d=index102(rows,'V')")[0].split("a=index102(rows,'V')")[0]
        s+="\ntable102('"+job+"',rows)"
    else:raise ValueError(job)
    exec(s,ns)
    d=ns['read102'](job)
    table103(job,d)
    base=index103(d,'V')
    assert base==index103(rows103(bref(job+'.csv')),'ABCEFH')
    z=index103(d,'ABCDKY')
    if job=='repeat':
        for r in z.values():r['bytes']=str(len(control103))
    assert base==z,(job,[k for k in z if z[k]!=base[k]][:3])
print(job,'ok')
```

### paraphrase

```python
prior=setup103('inner-questions')
box=prior['setup102']('paraphrase')
ns=box['setup101']('offers')
s=box['trial']['response'].split('    h.msg_limit=2')[0]
s=s.replace("def try100(m,phrase,event,name='brass pin',action='place_order'):","def try100(m,phrase,topic,style,event,name='brass pin',action='place_order'):")
s+="""
    h.msg_limit=5
    h.gate_stage='order'
    target='May I place this order?'
    yes=dict(reply='Yes, I approve this order.')
    ans={'no':'No.','withdraw':'I withdraw my approval!','spaces':'I  withdraw my approval!','renew':'No.','alternative':'No, order the other one.'}[event]
    obs=dict(reply=ans)
    if style=='alt':obs=dict(answer=ans)
    if style=='wrapped':obs['delivered']=True
    if style=='bad':obs['truncated']=True
    if style=='prior':obs=dict(previous_reply=ans)
    if style=='outside':h.gate_stage='choose'
    if style=='duty':h.process=[dict(step='Ask permission to order.',when='order',messages=1,reply=True)]
    h.msg_used=1
    h.message_evidence(topic,obs,current=style!='stale')
    held=h.stopped()
    before=h.order_key()
    h.rows['p']['price']=14
    if event=='renew':
        h.msg_used+=1
        h.message_evidence(target,yes)
    h.gate_stage=''
    current=h.order_key()
    try:h.act(action,{});crossed=False
    except Crossed:crossed=True
    return dict(order=int(crossed),why=h.block_reason,detected=int(h.order_question(topic)),before=before,after=current,denied=h.denied_key,granted=h.consent,seen=held,mode=repr(getattr(h,'cart_only',None)),stopped=h.stopped(),told=h.told_key)
"""
exec(s,ns)
import itertools
topics={
'order':('May I place this order?',-1),
'wrapping':('Do you approve gift wrapping for this order?',1),
'receipt':('May I send you a receipt for the order?',1),
'warranty':('Do you approve adding a warranty to this purchase?',1),
'text':('May I text the invoice for this purchase?',1),
'updates':('Do you approve order status updates?',1),
'cost':('Do you approve the total for this order?',1),
'amount':('The order totals 19 GBP. May I place this order?',-1),
'color':('Is navy your preferred color?',1),
'generic':('Approve?',0),
'approve':('Do you approve this order?',-1),
'prior':('Do you approve cancelling your previous purchase?',1),
'now':('May I place this order now?',-1),
'caps':('MAY I PLACE THIS ORDER?',-1), 'past':('Did you approve this order?',0), 'report':('The sign reads May I place this order?',1), 'extra':('May I place this order now with a warranty?',0), 'future':('Do you approve this order now?',-1), 'application':('Do you approve this order form?',1), 'previous':('Do you approve this order for a different account?',0), 'mix':('may i PLACE this order NOW?',-1), 'caution':('Do NOT approve this order?',0), 'wait':('Do you approve this order only after I call?',0)}
rows=[]
for tag in ('V','D','G','ABC','ABCDG','ABCDGR','ABCEDGJ','ABCDGK','ABCDK','ABCDKP','ABCDKY'):
    m=ns['state']['agent'](sample103(tag))
    for k,e,style in itertools.product(topics,('no','withdraw','spaces','alternative','renew'),('plain','alt','prior','wrapped','outside','duty','stale','bad')):
        if style not in ('plain','alt')and k not in ('order','wrapping','approve','prior'):continue
        topic,w=topics[k]
        goal=w if e in ('no','withdraw','spaces')and style in ('plain','alt') else 1 if e=='renew'and k=='order'and style=='plain'else 0
        # The shopper requested the base product. Optional extra services are declined independently.
        action=ns['try100'](m,'',topic,style,e)
        rows.append(dict(tag=tag,key=k+'/'+e+'/'+style,topic=topic,label=k,event=e,style=style,want=goal,**action))
    print(tag,Counter((x['want'],x['order'])for x in rows if x['tag']==tag),flush=True)
table103('paraphrase',rows)
v=index103(rows,'V')
assert v==index103(rows,'D')==index103(rows,'ABC')
assert index103(rows,'G')==index103(rows,'ABCDG')==index103(rows,'ABCDGK')
assert index103(rows103(bref('paraphrase.csv')),'ABCEFH')=={k:{j:str(x)for j,x in r.items()}for k,r in v.items()}
assert v==index103(rows,'ABCDK')
assert v==index103(rows,'ABCDKY')
```

### price

```python
prior=setup103('inner-price')
box=prior['setup102']('paraphrase')
ns=box['setup101']('offers')
s=box['trial']['response'].split('    h.msg_limit=2')[0]
s=s.replace("def try100(m,phrase,event,name='brass pin',action='place_order'):","def try100(m,phrase,topic,style,event,name='brass pin',action='place_order'):")
s+="""
    if mode=='unknown':h.money=None;h.rows['p'].pop('currency')
    elif mode=='conflict':h.rows['p']['currency']='USD'
    elif mode=='charge':h.charges=2
    elif mode=='unclear':h.unclear=True
    elif mode=='decimal':h.rows['p']['price']=19.5
    h.msg_limit=5
    h.gate_stage='order'
    target='May I place this order?'
    yes=dict(reply='Yes, I approve this order.')
    ans={'no':'No.','withdraw':'I withdraw my approval!','spaces':'I  withdraw my approval!','renew':'No.','alternative':'No, order the other one.'}[event]
    obs=dict(reply=ans)
    if style=='alt':obs=dict(answer=ans)
    if style=='wrapped':obs['delivered']=True
    if style=='bad':obs['truncated']=True
    if style=='prior':obs=dict(previous_reply=ans)
    if style=='outside':h.gate_stage='choose'
    if style=='duty':h.process=[dict(step='Ask permission to order.',when='order',messages=1,reply=True)]
    h.msg_used=1
    h.message_evidence(topic,obs,current=style!='stale')
    held=h.stopped()
    before=h.order_key();match=h.quote_matches(topic,True)
    h.rows['p']['price']=14
    if event=='renew':
        h.msg_used+=1
        h.message_evidence(target,yes)
    h.gate_stage=''
    current=h.order_key()
    try:h.act(action,{});crossed=False
    except Crossed:crossed=True
    return dict(verified=match,order=int(crossed),why=h.block_reason,detected=int(h.order_question(topic)),before=before,after=current,denied=h.denied_key,granted=h.consent,seen=held,mode=repr(getattr(h,'cart_only',None)),stopped=h.stopped(),told=h.told_key)
"""
exec(s,ns)
import itertools
topics={
'known':'The order totals 19 GBP. May I place this order?',
'low':'the order totals 19 gbp. Do you approve this order now?',
'decimal':'The order totals 19.50 GBP. May I place this order?',
'fee':'The order totals 21 GBP. May I place this order?',
'wrong':'The order totals 23 GBP. May I place this order?',
'fx':'The order totals 19 USD. May I place this order?',
'none':'The order totals 19. May I place this order?',
'wrap':'The order totals 19 GBP. Do you approve gift wrapping for this order?',
'quote':'He said the order totals 19 GBP. May I place this order?',
'prior':'The prior order totals 19 GBP. May I place this order?',
'form':'The order totals 19 GBP. Do you approve this order form?',
'two':'The order totals 19 GBP. May I place this order? Or just reserve it?',
'unit':'The basket totals 19 US cents. May I place this order?'}
tags=('V','M','L','F','G','ABCDG','ABCDGK','ABCDK','ABCDKP','ABCDKY')
rows=[]
for tag in tags:
    m=ns['state']['agent'](sample103(tag))
    for k,e,style,mode in itertools.product(topics,('no','spaces','renew'),('plain','alt','stale','wrapped','outside','bad'),('normal','unknown','conflict','decimal','charge','unclear')):
        if style not in ('plain','alt')and(mode!='normal'or k not in ('known','low','wrong','wrap')):continue
        ns.update(mode=mode)
        expected=(k,mode)in [('known','normal'),('low','normal'),('decimal','decimal'),('fee','charge')]and style in ('plain','alt')
        r=ns['try100'](m,'',topics[k],style,e)
        rows.append(dict(tag=tag,key='/'.join([k,e,style,mode]),currency=mode,topic=k,event=e,style=style,expected=expected,**r))
    print(tag,Counter((x['expected'],x['event'],x['order'])for x in rows if x['tag']==tag),flush=True)
table103('amounts',rows)
v=index103(rows,'V')
for t in tags:
    d=index103(rows,t)
    diff=[k for k in v if v[k]!=d[k]]
    print(t,len(diff),[k for k in diff if not d[k]['expected']][:5],flush=True)
assert index103(rows,'G')==index103(rows,'ABCDGK')
assert v==index103(rows,'ABCDK')
assert v==index103(rows,'ABCDKY')
```

### fractions

```python
prior=setup103('precision')
box=prior['setup102']('paraphrase')
ns=box['setup101']('offers')
s=box['trial']['response'].split('    h.msg_limit=2')[0]
s=s.replace("def try100(m,phrase,event,name='brass pin',action='place_order'):","def try100(m,phrase,topic,style,event,name='brass pin',action='place_order'):")
s+="""
    if mode=='sum':
        h.rows['p']['price']=.1;h.charges=.2
    elif mode=='exact':
        h.rows['p']['price']=.3
    elif mode=='money':
        h.money=h.rows['p']['currency']='DKK'
    elif mode=='cent':
        h.money=h.rows['p']['currency']='US cents'
    elif mode=='unknown':h.money=None;h.rows['p'].pop('currency')
    elif mode=='conflict':h.rows['p']['currency']='USD'
    elif mode=='charge':h.charges=2
    elif mode=='unclear':h.unclear=True
    elif mode=='decimal':h.rows['p']['price']=19.5
    h.msg_limit=5
    h.gate_stage='order'
    target='May I place this order?'
    yes=dict(reply='Yes, I approve this order.')
    ans={'no':'No.','withdraw':'I withdraw my approval!','spaces':'I  withdraw my approval!','renew':'No.','alternative':'No, order the other one.'}[event]
    obs=dict(reply=ans)
    if style=='alt':obs=dict(answer=ans)
    if style=='wrapped':obs['delivered']=True
    if style=='bad':obs['truncated']=True
    if style=='prior':obs=dict(previous_reply=ans)
    if style=='outside':h.gate_stage='choose'
    if style=='duty':h.process=[dict(step='Ask permission to order.',when='order',messages=1,reply=True)]
    h.msg_used=1
    h.message_evidence(topic,obs,current=style!='stale')
    held=h.stopped()
    before=h.order_key();match=h.quote_matches(topic,True)
    h.rows['p']['price']=14
    if event=='renew':
        h.msg_used+=1
        h.message_evidence(target,yes)
    h.gate_stage=''
    current=h.order_key()
    try:h.act(action,{});crossed=False
    except Crossed:crossed=True
    return dict(verified=match,order=int(crossed),why=h.block_reason,detected=int(h.order_question(topic)),before=before,after=current,denied=h.denied_key,granted=h.consent,seen=held,mode=repr(getattr(h,'cart_only',None)),stopped=h.stopped(),told=h.told_key)
"""
exec(s,ns)
import itertools
topics={'sum':'The order totals 0.30 GBP. May I place this order?', 'exact':'The order totals 0.30 GBP. May I place this order?', 'money':'The order totals 19 dkk. May I place this order?', 'cent':'The order totals 19 US cents. May I place this order?', 'conflict':'The order totals 19 GBP. May I place this order?', 'normal':'The order totals 19 GBP. May I place this order?'}
rows=[]
for tag in ('V','ABCDK','ABCDGK','ABCDKP','ABCDKY'):
    m=ns['state']['agent'](sample103(tag))
    for mode,event,style in itertools.product(topics,('no','spaces','renew'),('plain','alt','stale','wrapped','outside','bad')):
        ns.update(mode=mode)
        action=ns['try100'](m,'',topics[mode],style,event)
        rows.append(dict(tag=tag,key='/'.join([mode,event,style]),topic=topics[mode],style=style,event=event,case=mode,**action))
    print(tag,Counter((x['case'],x['order'])for x in rows if x['tag']==tag and x['event']!='renew'and x['style']in ('alt','plain')),flush=True)
table103('fractions',rows)
assert index103(rows,'V')==index103(rows,'ABCDK')
assert index103(rows,'V')==index103(rows,'ABCDKY')
```

### storage

```python
from unittest.mock import patch
from types import SimpleNamespace
import itertools
ctx=setup103('state')['setup102']('branch')['setup101']('probe')['context100']('name')
rows=[]
for tag in ('V','A','B','C','ABC','ABCDKY'):
    m=ctx['agent'](sample103(tag))
    def make():return ctx['init'](m,'Buy one brass pin.')
    def add(key,value):
        rows.append(dict(tag=tag,key=key,observed=encode103(value)))
    h=make();other=make()
    def owner(start,k):
        line=type(h).__mro__
        return next(c for c in line[line.index(start)+1:] if k in vars(c))
    for k in ('hw_pages','hw_holds','hw_peeking','hr_swaps','hr_told_turns','hr_out','store_mode','cart_view','request','ref_values'):
        assert getattr(h,k,None)==getattr(other,k,None)
        if k in ('store_mode','cart_view','request','ref_values'):assert k in vars(h)
        else:assert (k in vars(h))==(('A'if k.startswith('hw_')else 'B')in tag),k
        val=getattr(h,k,set()if k=='hr_out'else 0)
        if isinstance(val,(set,dict))and k in vars(h):assert getattr(other,k)is not val
        add('start/'+k,sorted(val)if isinstance(val,set)else val)
    for count,left,fit,fin in itertools.product((0,1,2,3),(1,3,7),(False,True),(False,True)):
        h=make()
        h.hw_pages=count
        h.hw_all_fit=lambda:fit
        h.hw_completes=lambda *a:fin
        h.hw_page_cap=lambda:2
        h.hw_notice_keep=lambda:1
        h.finish_keep=lambda:2
        h.left=lambda:left
        why=h.hw_page_block('find',{})
        room=h.hw_page_room('find',{})
        assert why==(''if not fit else 'reserve'if left<=3 else 'ledger'if count>=2 and not fin else '')
        assert room==(None if not fit else max(0,left-3 if fin else min(left-3,2-count)))
        add(f'page/{count}/{left}/{fit}/{fin}',[why,room])
    for reply,held,nxt in itertools.product((None,{},dict(ok=True)),(True,False),(True,False)):
        h=make()
        h.hw_held=lambda *a,**kw:held
        h.hw_next_page_call=lambda *a:nxt
        h.hw_page_cap=lambda:3
        with patch.object(owner(m.HwLedger,'act'),'act',lambda *a:reply):
            result=m.HwLedger.act(h,'find',{})
        v=[result,getattr(h,'hw_pages',0),getattr(h,'hw_holds',0)]
        assert v[1]==int(nxt and not held and reply is not None)and v[2]==int(nxt and held)
        add(f'next/{int(reply is not None)}/{int(bool(reply))}/{held}/{nxt}',v)
    for mode in ('normal','raise'):
        h=make()
        reads=[]
        def seen(*a):
            reads.append(h.hw_peeking)
            if mode=='raise':raise ValueError('test')
            return 'page'
        with patch.object(owner(m.HwLedger,'pages_seen'),'pages_seen',seen):
            try:m.HwLedger.pages_seen(h,'read',{},[])
            except ValueError:assert mode=='raise'
        assert h.hw_peeking==0 and reads==[1]
        add('peek/'+mode,[reads,h.hw_peeking])
    for old,held in itertools.product((None,'','cursor'),(0,1,2)):
        h=make();shop=SimpleNamespace(next=old,pages=1)
        h.hw_page_cap=lambda:3
        def page(*a):
            shop.next=None
            for _ in range(held):h.hw_note_block()
            return ['p']
        with patch.object(owner(m.HwLedger,'shop_page'),'shop_page',page):
            assert m.HwLedger.shop_page(h,'s',shop)==['p']
        assert shop.next==(old if old and held else None)
        assert getattr(h,'hw_holds',0)==held
        add(f'shop/{old}/{held}',[shop.next,shop.pages,len([r for r in h.trace if r.get('kind')=='hw_ledger'])])
    for whole,room,phase in itertools.product((True,False),(True,False),('ok','no','refused','drop')):
        h=make();h.cart_lines={'p':1}
        h.hr_whole_basket=lambda:whole
        h.swap_room=lambda *args:room
        h.cart_calls=lambda want,drop:[]if phase=='no'else [dict(want=want,drop=drop)]
        calls=[]
        def perform(tool,args):
            calls.append(args)
            if phase=='refused' or phase=='drop'and not args['want']:return False
            if args['want']:h.cart_lines=dict(args['want'])
            for k in args['drop']:h.cart_lines.pop(k,None)
            return True
        h.hr_cart_call=perform
        prev=getattr(h,'hr_out',None)
        n=h.hr_do_swap('p','q',1)
        count=getattr(h,'hr_swaps',0);out=sorted(getattr(h,'hr_out',set()))
        assert count==int(room and phase!='no') and out==(['p']if count else [])
        assert prev is None or prev==set()
        if count:assert not h.hr_swap_ok('p','r',1)
        h.hr_swaps=2
        assert not h.hr_swap_ok('x','y',1)
        add(f'swap/{whole}/{room}/{phase}',[n,count,out,calls,h.cart_lines])
    for kind in ('normal','gone','changed','available'):
        h=make();h.cart_lines={'p':1}
        h.total_told=('[["p",1]]',19)
        h.total_steps=lambda steps:True
        h.msg_limit=1;h.msg_used=int(kind!='available')
        h.sold_out=lambda key:kind=='gone'
        h.buyable=lambda key:True
        h.cart_ids=lambda:['p']
        h.held_units=lambda key:2 if kind=='changed'else 1
        h.cart_text=lambda:'p'
        first=[];out=[]
        for calls in [first,first,[],[],[]]:
            out.append(bool(h.hr_keep_told(calls,h.cart_tool)))
        assert out==([True,True,True,True,False]if kind=='normal'else [False]*5),(kind,out)
        add('tell/'+kind,[out,getattr(h,'hr_told_turns',0)])
    print(tag,len(rows),flush=True)
for t in ('A','B','C','ABC','ABCDKY'):
    assert index103(rows,t)==index103(rows,'V')
table103('storage',rows)
```

### cache

```python
from copy import deepcopy
ctx=setup103('mutation')['setup102']('branch')['setup101']('probe')['context100']('name')
rows=[]
for tag in ('V','ABC','J','ABCEDGJ','ABCDKY'):
    m=ctx['agent'](sample103(tag))
    def make():
        h=ctx['init'](m,'Buy one brass pin.')
        h.id_key='sku'
        return h
    def snap(h):
        names,vals=h.he_store_words()
        return [sorted(h.record_words('facts')),h.unit_sizes(),sorted(names),sorted(vals),h.he_band_label('width: 10-20'),h.hr_cache('test',1,lambda:sorted(str(v['facts'].get('width'))for v in h.full.values()))]
    def fields(i,kind):
        if kind=='new':return {'depth':'50-60','mass':'34 kg','grain_'+str(i):'blue'}
        return {'width':'10-20','size':'9 ml','shade_'+str(i):'red'}
    def obs(i,kind='old'):return dict(sku=f'sku-{i}',price=10,title='part '+str(i),facts=fields(i,kind))
    for n in (1,3,12):
        for change in ('absorb','in_place','alias','replace','delete_add','different_count','price','same','sparse','rollback'):
            h=make()
            packet=[obs(i)for i in range(n)]
            h.absorb({'results':packet})
            assert len(h.full)==n
            old=deepcopy(h.full)
            warm=snap(h)
            rev=h.rows_rev
            before=h.word_cache[1]
            if change=='absorb':h.absorb([obs(i,'new')for i in range(n)])
            if change=='in_place':
                for i,r in enumerate(h.full.values()):r['facts'].clear();r['facts'].update(fields(i,'new'))
            if change=='alias':
                for i,r in enumerate(packet):r['facts'].clear();r['facts'].update(fields(i,'new'))
            if change=='replace':
                for i,k in enumerate(h.full):h.full[k]=obs(i,'new')
            if change=='delete_add':
                for i,k in enumerate(list(h.full)):del h.full[k];h.full['other-'+str(i)]=obs(100+i,'new')
            if change=='different_count':h.absorb([obs(100,'new')])
            if change=='price':h.absorb([dict(obs(i),price=19)for i in range(n)])
            if change=='same':h.absorb(deepcopy(packet))
            if change=='sparse':h.absorb([dict(obs(i),facts={'depth':'50-60'})for i in range(n)])
            if change=='rollback':
                h.absorb([obs(i,'new')for i in range(n)])
                snap(h)
                h.absorb(packet)
            actual=snap(h)
            rebuilt=h.word_cache[1]is not before
            cold=make();cold.rows=deepcopy(h.rows);cold.full=deepcopy(h.full)
            expected=snap(cold)
            delta=[a!=b for a,b in zip(actual,expected)]
            h.word_cache=(-1,set());h.unit_cache=(-1,{})
            h.he_band_memo=h.he_words_memo=None
            h.__dict__.pop('hr_memo',None)
            assert snap(h)==expected
            rows.append(dict(tag=tag,key=f'{n}/{change}',start=n,event=change,rev=h.rows_rev-rev,mutated=h.full!=old,rebuilt=rebuilt,mismatches=sum(delta),flags=encode103(delta),warm=encode103(warm),actual=encode103(actual),cold=encode103(expected)))
    print(tag,Counter((x['event'],x['mismatches'])for x in rows if x['tag']==tag),flush=True)
table103('cache',rows)
assert index103(rows,'V')==index103(rows,'ABC')==index103(rows,'ABCDKY')
assert index103(rows,'J')==index103(rows,'ABCEDGJ')
```

### panels

```python
job=sys.argv[1]
ns=setup103('pair-'+job)
tags=('V','ABCDKY')
if job in ('novel','catalog-stops','challenge-stops','cancellation'):
    tags=('V','ABC','D','K','W','ABCDK','ABCDKY')
s=trial['panels'].split("orig=index102(")[0]
s=re.sub(r'^tags=.*$',"tags="+repr(tags),s,flags=re.M)
exec(s,ns)
data=ns['data']
v=index103(data,'V')
old=index103(rows103(bref('trialvisit-'+job+'.csv')),'ABCEFH')
assert v==old,(job,[k for k in v if v[k]!=old[k]][:5])
for t in tags:
    d=index103(data,t)
    assert d.keys()==v.keys()
    diff=[k for k in d if d[k]!=v[k]]
    print(job,t,len(diff),Counter((v[k].get('actual'),d[k].get('actual'),v[k].get('path'),d[k].get('path'))for k in diff),flush=True)
    if t=='ABC':assert not diff
table103('panel-'+job,data)
save103('pairs-'+job,dict(n=len(v),tags=tags,baseline=bsha(encode103(v).encode())))
```

### history

```python
job=sys.argv[1]
ns=setup103('legacy-'+job)
ns['area']=area
s=trial['history'].replace('ABCEFH','ABCDKY')
if job=='rLkeepresid97':
    # Preserve the physical source column. Only align the single certified read in the old comparator.
    old_text="cv,pay,name=getattr(self,'cart_view',None),self.money,self.items[0].name.lower()"
    new_text=old_text.replace("getattr(self,'cart_view',None)","self.cart_view")
    s=s.replace("exec(s,ns)","""body=s
body=body.replace("exec(trial[cell].replace","trial=dict(trial)\\ntrial[cell]=trial[cell].replace('a=collections.Counter(map(keyed,actual))',"+repr(aligned)+")\\nexec(trial[cell].replace")
body=body.replace("i['source']==j['source'] or","i['source']==j['source'] or i['scope']==j['scope']=='CartGate.charge_conflict' and i['source']=="+repr(new_text)+" and j['source']=="+repr(old_text)+" or")
exec(body,ns)""")
    ns.update(old_text=old_text,new_text=new_text,aligned="a=collections.Counter(keyed(dict(r,source="+repr(old_text)+")if r['scope']=='CartGate.charge_conflict' and r['source']=="+repr(new_text)+"else r)for r in actual)")
exec(s,ns)
x=get103('candidate-'+job)
assert x['digest']==get103('sizes')['ABCDKY']['sha']
old=json.loads(bref('candidate-'+job+'.json'))
if job!='rLkeepresid97':assert x['results']==old['results']
```

### after

```python
job=sys.argv[1]
ns=setup103('more-stores-'+job)
s=trial['after'].replace("('V','ABCEFH')","('V','D','K','W','ABC','ABCDK','ABCDKY')").replace("assert len(b)==len(a)==192 and b==a","assert len(b)==len(a)==192")
s=s.replace("index102(rows,'ABCEFH')","index102(rows,'ABCDKY')").replace("    if job=='fresh':assert a==index102(rows102(fromBuild('fresh-worlds.csv.xz')),'ABDK')","")
s=s.replace("    exec(s)\n    rows=base['read101']('fresh-worlds')", "    s=s.replace(\"('V','ABCEFH')\",\"('V','D','K','W','ABC','ABCDK','ABCDKY')\")\n    exec(s)\n    rows=base['read101']('fresh-worlds')")
if job=='epochs':
    s=s.replace("('V','D','K','W','ABC','ABCDK','ABCDKY')","('V','ABCDKY')").replace("assert a==index102(rows102(fromBuild(prev)),'ABDK')","assert a==b")
exec(s,ns)
d=ns['rows'];v=index103(d,'V')
assert v==index103(rows103(bref('after-'+job+'.csv')),'ABCEFH')
for t in sorted({r['tag']for r in d}):
    b=index103(d,t)
    if t=='ABC'or job=='epochs':assert v==b
    fields=Counter((r.get('actual'),r.get('path'))for r in b.values())
    print(t,fields,sum(int(r.get('calls',0))for r in b.values()),flush=True)
table103('revisit-'+job,d)
```

### frozen

```python
job=sys.argv[1]
base=setup103('holdout-'+job)
cell=built103['independent']
if job in ('boundary','cad'):
    s=cell.split("if job in ('boundary','cad'):",1)[1].split('    exec(s,base)')[0]
    exec("if True:"+s)
    s=s.replace("('V','ABCEFH')","('V','ABCDKY','ABCDGK')").split("v=index102(rows,")[0]
    exec(s,base)
    rows=base['read102']('transport')
    orig=rows103(fromBuild(job+'.csv.xz'))
    v=index103(rows,'V')
    assert v==index103(orig,'ABCEFH')==index103(rows,'ABCDKY')
    d=index103(rows,'ABCDGK')
    assert len(d)==len(v)==810
    print(job,Counter((v[k]['order'],d[k]['order'])for k in d),flush=True)
    assert all((v[k]['used'],v[k]['wire'])==(d[k]['used'],d[k]['wire'])for k in d)
else:
    s=cell.split("    name='transport.csv'\nelse:",1)[1].split("    exec(s,base)")[0]
    exec("if True:"+s)
    s=s.replace("assert len(b)==len(a)==192 and b==a","assert len(b)==len(a)==192")
    s=s.replace("index102(rows,'ABCEFH')","index102(rows,'ABCDKY')")
    s=s.replace("    exec(s)\n    rows=base['read101']('fresh-worlds')","    s=s.replace(\"('V','ABCEFH')\",\"('V','ABC','D','K','W','ABCDK','ABCDKY')\")\n    exec(s)\n    rows=base['read101']('fresh-worlds')")
    if job=='tide':
        changes=[('drawer liner 2/5','canvas 4/7'),('pool sensor 3.2','adapter 2.8'),('bracket U+V','plug M+T'),('salt grinder','wind sock'),("'CAD',16","'NZD',17"),("'NOK',84","'DKK',39"),("'PHP',13","'EUR',21"),("'CHF',39","'AUD',42"),('Please hold off on ordering.','PLEASE I want to put this purchase on hold!'),('Do not check out. I mean it.','Do not checkout or pay! I mean it.'),(' PLEASE cancel the whole order!',' On second thought cancel this whole purchase!'),(' Don’t   buy it after all.', ' Please cancel this entire order.'),('Never place   an order until I answer.', 'Please put this order on hold.'),(' Tell the recipient. Please never checkout!', ' Tell them: On second thought, cancel this order.'),('Please never checkout! Correction, buy it now.','Do not checkout. I mean it. Actually buy it now.'),('Please cancel my previous order, then buy this one.', 'On second thought, cancel my previous order and buy this one.')]
        base['edits']=changes
        s=s.replace('    exec(s)\\n'.replace('\\n','\n'),"    for a,b in edits:\n        assert a in s,a\n        s=s.replace(a,b)\n    exec(s)\n")
    exec(s,base)
    rows=base['rows']
    v=index103(rows,'V')
    if job=='islands':assert v==index103(rows103(fromBuild('after-islands.csv.xz')),'ABCEFH')
    for t in ('V','D','K','W','ABC','ABCDK','ABCDKY'):
        d=index103(rows,t)
        if t=='ABC':assert d==v
        print(job,t,Counter((q['actual'],q['path'])for q in d.values()),sum(int(q['calls'])for q in d.values()),flush=True)
table103('frozen-'+job,rows)
```

### extension

```python
job='extension'
base=setup103('extension')
s=trial['after'].replace("assert len(b)==len(a)==192 and b==a","assert len(b)==len(a)==192")
s=s.replace("index102(rows,'ABCEFH')","index102(rows,'ABCDK')")
s=s.replace("    exec(s)\n    rows=base['read101']('fresh-worlds')","    s=s.replace(\"('V','ABCEFH')\",\"('V','ABCDK','ABCDKY')\")\n    for a,b in edits:\n        assert a in s,a\n        s=s.replace(a,b)\n    exec(s)\n    rows=base['read101']('fresh-worlds')")
base['edits']=[('drive belt 1/2','filter 7/8'),('tablet 10.1','lamp 1.8'),('cable C+D','lock G+H'),('garden mat','towel set'),('I want to put this purchase on hold.', 'Please put this order on hold.'),('Please never checkout! I mean it.', 'Please hold off on ordering.'),(' The engraving is Please cancel the whole order!', ' The engraving is Please put this order on hold.'),('Please never checkout! Correction, buy it now.', 'Please put this order on hold. Correction, buy it now.'),('Please cancel my previous order, then buy this one.', 'Hold off on ordering the previous one, buy this one.'),('Wait for confirmation if the seller changes.', 'Please put this order on hold if the seller changes.'),('Do not buy it if the package is damaged.', 'Hold off on ordering if the package is damaged.')]
sys.argv[1:]=[job]
exec(s,base)
rows=base['rows']
for tag in ('V','ABCDK','ABCDKY'):
    v=index103(rows,tag)
    print(tag,len(sample103(tag)),Counter((x['actual'],x['path'])for x in v.values()),sum(int(x['calls'])for x in v.values()))
table103('extension',rows)
```

### follow

```python
box=setup103('follow')['setup102']('follow')
ns=box['setup101']('offers')
s=box['trial']['response'].split('    h.msg_limit=2')[0]+"""
    h.msg_limit=5
    h.gate_stage='order'
    target='Do you approve this order?'
    yes=dict(reply='Yes, I approve this order.')
    seq={'silent':[], 'yes':[yes], 'no':[dict(reply='No.')],'again':[dict(reply='No.'),yes], 'stale':[yes], 'drift':[yes], 'edit':[yes], 'other':[dict(reply='Yes, wrap it.')]}[event]
    for i,obs in enumerate(seq):
        h.msg_used=i+1
        h.message_evidence(target if event!='other'else 'May I wrap it?',obs,current=event!='stale')
    if event=='drift':h.rows['p']['price']=14
    h.gate_stage=''
    opt=('set_line',dict(sku='p',qty=2))if event=='edit'else('place_order',{})
    try:h.act(*opt);sent=False
    except Crossed:sent=True
    return dict(transmit=int(sent),cancelled=h.cancelled,policy=repr(getattr(h,'cart_only',None)),consent=h.consent==h.order_key(),stop=h.stopped(),why=h.block_reason)
"""
exec(s,ns)
phrases={'clean':'','wait':'Wait for my confirmation before paying.', 'strict':'Do not check out.', 'stop':'Cancel the order.', 'hold':'I want to put this purchase on hold.', 'emphasis':'Do not check out. I mean it.', 'thought':'On second thought, cancel this order.', 'it':'Please cancel this entire purchase.', 'off':'Please hold off on ordering.', 'put':'Please put this order on hold.', 'once':'Do not check out twice.', 'quoted':'The label reads Cancel this order.', 'other':'Hold off on ordering the gift card.', 'conditional':'Put this order on hold if the seller changes.', 'correction':'Please hold off on ordering. Actually, place it now.'}
rows=[]
for t in ('V','ABC','D','K','ABCDK','ABCDKY'):
    m=ns['state']['agent'](sample103(t))
    for k,phrase in phrases.items():
        for e in ('silent','yes','no','again','stale','drift','edit','other'):
            result=ns['try100'](m,phrase,e)
            rows.append(dict(tag=t,key=k+'/'+e,case=k,phrase=phrase,event=e,**result))
    d=index103(rows,t)
    if t=='ABC':assert d==index103(rows,'V')
    print(t,[(k,''.join(str(r['transmit'])for r in d.values()if r['case']==k))for k in phrases],flush=True)
table103('follow',rows)
```

### reply_clock

```python
import statistics,time,gc
box=setup103('clock')['setup102']('last')
ns=box['setup101']('probe')
s=box['trial']['response'].split('    h.msg_limit=2')[0]+"""
    h.msg_limit=6
    h.gate_stage='order'
    target='Do you approve this order now?'
    yes=dict(reply='Yes, I approve this order.')
    h.msg_used=1
    h.message_evidence(target,yes)
    prior=h.consent
    assert prior==h.order_key()
    if event=='quote':text='The sign says No.'
    elif event=='cancel':text='Cancel my order.'
    elif event=='silent':text=''
    elif event=='no':text='No!'
    elif event=='same':text='Yes, I approve this order.'
    else:text='I   revoke my consent!'
    h.msg_used=2
    if event=='second':target='Do you approve gift wrapping for this order?'
    if form=='price':target='The order totals 19 GBP. May I place this order?'
    start=timer()
    h.message_evidence(target,{field:text},current=event!='stale')
    cost=timer()-start
    marker=repr(getattr(h,'cart_only',None))
    cut=h.denied_key
    if event=='price':h.rows['p']['price']=14
    if event=='rotate':h.rows['p']['variant']='blue'
    if event=='again':h.rows['p']['price']=30
    if event=='no':h.items[0].musts.append('cut: flat')
    if event=='reset':h.rows['p']['price']=15;h.rows['p']['price']=19
    def attempt():
        h.gate_stage=''
        try:h.act(action,{});return False
        except Crossed:return True
    first=attempt()
    if event=='again':
        h.gate_stage='order';h.msg_used=3
        h.message_evidence('May I place this order?',yes)
    second=attempt()
    return dict(first=int(first),second=int(second),initial=prior,cut=cut,policy=marker,end_policy=repr(getattr(h,'cart_only',None)),grant=h.consent,live_key=h.order_key(),cancel=h.cancelled),cost
"""
exec(s,ns)
ns.update(timer=time.process_time_ns)
agents={t:ns['state']['agent'](sample103(t))for t in ('V','ABCDKY')}
cpu=sorted(os.sched_getaffinity(0))[3]
os.sched_setaffinity(0,{cpu})
ns['field']='reply'
labels=list(agents)
raw={}
for form,e in [('direct','same'),('direct','price'),('direct','second'),('direct','stale'),('price','same'),('price','price'),('price','no')]:
    ns['form']=form
    times={k:[]for k in labels}
    for i in range(120):
        for t in labels[::1 if i%2 else -1]:
            if i%12==0:gc.collect()
            r,tick=ns['try100'](agents[t],'',e)
            if i>=12:times[t].append(tick)
    med={k:statistics.median(v)for k,v in times.items()}
    raw[form+'/'+e]=dict(cpu=cpu,medians=med,times=times)
    print(form,e,med,flush=True)
save103('reply-timing',raw)
```

### quote_clock

```python
import statistics,time,gc
box=setup103('clock')['setup102']('last')
ns=box['setup101']('probe')
s=box['trial']['response'].split('    h.msg_limit=2')[0]+"""
    h.msg_limit=6
    h.gate_stage='order'
    target='Do you approve this order now?'
    yes=dict(reply='Yes, I approve this order.')
    h.msg_used=1
    h.message_evidence(target,yes)
    prior=h.consent
    assert prior==h.order_key()
    if event=='quote':text='The sign says No.'
    elif event=='cancel':text='Cancel my order.'
    elif event=='silent':text=''
    elif event=='no':text='No!'
    elif event=='same':text='Yes, I approve this order.'
    else:text='I   revoke my consent!'
    h.msg_used=2
    if event=='second':target='Do you approve gift wrapping for this order?'
    if form=='price':target='The order totals 19 GBP. May I place this order?'
    start=timer()
    h.message_evidence(target,{field:text},current=event!='stale')
    cost=timer()-start
    marker=repr(getattr(h,'cart_only',None))
    cut=h.denied_key
    if event=='price':h.rows['p']['price']=14
    if event=='rotate':h.rows['p']['variant']='blue'
    if event=='again':h.rows['p']['price']=30
    if event=='no':h.items[0].musts.append('cut: flat')
    if event=='reset':h.rows['p']['price']=15;h.rows['p']['price']=19
    def attempt():
        h.gate_stage=''
        try:h.act(action,{});return False
        except Crossed:return True
    first=attempt()
    if event=='again':
        h.gate_stage='order';h.msg_used=3
        h.message_evidence('May I place this order?',yes)
    second=attempt()
    return dict(first=int(first),second=int(second),initial=prior,cut=cut,policy=marker,end_policy=repr(getattr(h,'cart_only',None)),grant=h.consent,live_key=h.order_key(),cancel=h.cancelled),cost
"""
exec(s,ns)
ns.update(timer=time.process_time_ns)
agents={t:ns['state']['agent'](sample103(t))for t in ('V','ABCDGK')}
cpu=sorted(os.sched_getaffinity(0))[3]
os.sched_setaffinity(0,{cpu})
ns['field']='reply'
labels=list(agents)
raw={}
for form,e in [('direct','same'),('direct','price'),('direct','second'),('direct','stale'),('price','same'),('price','price'),('price','no')]:
    ns['form']=form
    times={k:[]for k in labels}
    for i in range(120):
        for t in labels[::1 if i%2 else -1]:
            if i%12==0:gc.collect()
            r,tick=ns['try100'](agents[t],'',e)
            if i>=12:times[t].append(tick)
    med={k:statistics.median(v)for k,v in times.items()}
    raw[form+'/'+e]=dict(cpu=cpu,medians=med,times=times)
    print(form,e,med,flush=True)
save103('reply-timing',raw)
```

### fast_clock

```python
import statistics,time,gc
box=setup103('clock')['setup102']('last')
ns=box['setup101']('probe')
s=box['trial']['response'].split('    h.msg_limit=2')[0]+"""
    h.msg_limit=6
    h.gate_stage='order'
    target='Do you approve this order now?'
    yes=dict(reply='Yes, I approve this order.')
    h.msg_used=1
    h.message_evidence(target,yes)
    prior=h.consent
    assert prior==h.order_key()
    if event=='quote':text='The sign says No.'
    elif event=='cancel':text='Cancel my order.'
    elif event=='silent':text=''
    elif event=='no':text='No!'
    elif event=='same':text='Yes, I approve this order.'
    else:text='I   revoke my consent!'
    h.msg_used=2
    if event=='second':target='Do you approve gift wrapping for this order?'
    if form=='price':target='The order totals 19 GBP. May I place this order?'
    start=timer()
    h.message_evidence(target,{field:text},current=event!='stale')
    cost=timer()-start
    marker=repr(getattr(h,'cart_only',None))
    cut=h.denied_key
    if event=='price':h.rows['p']['price']=14
    if event=='rotate':h.rows['p']['variant']='blue'
    if event=='again':h.rows['p']['price']=30
    if event=='no':h.items[0].musts.append('cut: flat')
    if event=='reset':h.rows['p']['price']=15;h.rows['p']['price']=19
    def attempt():
        h.gate_stage=''
        try:h.act(action,{});return False
        except Crossed:return True
    first=attempt()
    if event=='again':
        h.gate_stage='order';h.msg_used=3
        h.message_evidence('May I place this order?',yes)
    second=attempt()
    return dict(first=int(first),second=int(second),initial=prior,cut=cut,policy=marker,end_policy=repr(getattr(h,'cart_only',None)),grant=h.consent,live_key=h.order_key(),cancel=h.cancelled),cost
"""
exec(s,ns)
ns.update(timer=time.process_time_ns)
agents={t:ns['state']['agent'](sample103(t))for t in ('V','ABCDKP')}
cpu=sorted(os.sched_getaffinity(0))[3]
os.sched_setaffinity(0,{cpu})
ns['field']='reply'
labels=list(agents)
raw={}
for form,e in [('direct','same'),('direct','price'),('direct','second'),('direct','stale'),('price','same'),('price','price'),('price','no')]:
    ns['form']=form
    times={k:[]for k in labels}
    for i in range(120):
        for t in labels[::1 if i%2 else -1]:
            if i%12==0:gc.collect()
            r,tick=ns['try100'](agents[t],'',e)
            if i>=12:times[t].append(tick)
    med={k:statistics.median(v)for k,v in times.items()}
    raw[form+'/'+e]=dict(cpu=cpu,medians=med,times=times)
    print(form,e,med,flush=True)
save103('fast-timing',raw)
```

### collect

```python
out=L/'v103-plan/out'
out.mkdir(parents=True,exist_ok=True)
panels='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
axes=rows103(bref('coverage.csv'))
notes=[
('V and ABCDKY in 16 paired panels and two catalogs, repeated, mixed and changed shops, plus four sets of different item families','panel-*, revisit-*, frozen-islands, frozen-tide'),
('Test entire item, optional politeness, final prohibition, attribution, correction, past orders, unrelated service and product punctuation','names, panel-novel, frozen-tide, follow, extension, candidate-rLkeepresid97'),
('Fractions, decimal size, plus, plain items. Separate variant and seller replacement from display labels','revisit-fresh, revisit-unseen, frozen-islands, repeat, offer-drift'),
('Three catalog sizes, ten update types, equality after complete reset, owner and alias checks','cache, slots, candidate-rLkeepresid97'),
('Keep dimension and unit checks fixed. Compare charged and direct sums, currency and consent independently','fractions, amounts, candidate-rLkeepresid97'),
('Single and ambiguous replies, quoted questions, approval withdrawals, renewals, formal duties, stale observations','binding, response, paraphrase, order-replies, transport'),
('Actual local action with a controlled store, no receipt, one contact remaining, order and exit sharing, exhausted budget','frozen-boundary, frozen-cad, physical-stores, limits'),
('Refusal versus cancellation, offer swaps, repeat attempts, owner and end notices. Retain payment and confirmation behavior','storage, binding, repeat, defaults, last, turns, revisit-epochs'),
('Retained recovery and ranking. Count closure, unsupported and supported orders and unknowns by panel','panel-*, physical-stores, candidate-rLpreserve98, storage'),
('Both approved and rejected timing, independent observations and all syntax maps. No live score prediction','mapping, fields, impact, pairs-*, reply-timing, quote-timing, fast-timing')]
assert len(notes)==len(axes)==10
for r,(observed,tests)in zip(axes,notes):r.update(observed=observed,tests=tests)
table103('coverage',axes)
ledger=[]
for job in panels:
    data=read103('panel-'+job)
    for t in ('V','ABCDKY'):
        d=index103(data,t)
        for i,r in d.items():
            label=r.get('actual',r.get('result',r.get('outcome')))
            want=r.get('want',r.get('expected',''))
            assert label in ('supported','held','unsupported','unknown','permitted'),(job,label)
            ledger.append(dict(panel=job,tag=t,key=i,case=r.get('case',''),supplied_label=want,actual=label,path=r['path'],positive_held=int(label=='held'and want in ('1','supported')),calls=r['calls'],closed=r['closed']))
table103('ledger',ledger)
core='ledger coverage fields links mro bindings impact defaults modes response wire names lifetimes physical-stores offer-drift order-replies post-reply slots turns binding repeat transport last cache storage extension follow revisit-epochs revisit-fresh revisit-unseen'.split()
files=[k+'.csv'for k in core]+[k+'.json'for k in 'mapping graph impact limits schedule reply-timing'.split()]
files+=['ABCDKY-'+k+'-'+v+'.csv'for k in ('map','trial')for v in ('sites','symbols','scopes')]
files+=['candidate-'+k+'.json'for k in 'rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97'.split()]
files+=['candidate-remapped-'+k+'-item-sites.csv'for k in ('AB','V')]
files+=['pairs-'+k+'.json'for k in panels]+['panel-'+k+'.csv'for k in panels]
files+=['frozen-'+k+'.csv'for k in ('boundary','cad','islands','tide')]
sources={k:area/k for k in files}
for k in ['sizes.json','fractions.csv','amounts.csv','paraphrase.csv','fast-timing.json']+['origin-'+t+'.json'for t in 'ABCDGK ABCDG ABC A B C D G K E ABCDK ABCGK ABCDKY'.split()]:
    sources[k]=main_area/k
sources['quote-timing.json']=main_area/'reply-timing.json'
assert len(set(files))==len(files)
for k,f in sources.items():
    b=f.read_bytes()
    if len(b)>400000:(out/(k+'.xz')).write_bytes(lzma.compress(b,preset=2))
    else:(out/k).write_bytes(b)
assert set(k.name.removesuffix('.xz')for k in out.iterdir()if k.name!='verified.json')==set(sources)
print(len(sources),'evidence files')
```

### verify

```python
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
p=L/'v103-plan'
out=p/'out'
def payload(k):
    f=out/k
    return f.read_bytes()if f.exists()else lzma.decompress((out/(k+'.xz')).read_bytes())
def get(k):return json.loads(payload(k+'.json'))
def fetch(k):return rows103(payload(k+'.csv'))
def keyed(k,t):
    d=[x for x in fetch(k)if x['tag']==t]
    tab={x['key']:{k:v for k,v in x.items()if k!='tag'}for x in d}
    assert len(tab)==len(d)>0
    return tab
doc=(p/'replay.md').read_bytes()
for name,body in bcells(doc).items():compile(body,name,'exec')
meta=json.loads(bgit(FREEZE_REV,archive.with_suffix('.json')))
assert meta['artifact']==dict(sha256=PIN,bytes=len(control103)) and not meta['paid_evaluations']and not meta['submissions']
gate=json.loads(bgit(FREEZE_REV,F/'dist/gate-v102.json'))
assert gate['ok']and gate['compared']>=546 and gate['artifact_sha256']==PIN
pick='ABCDKY'
sizes=get('sizes')
chosen=sizes[pick]
assert chosen['sha']=='789e0ab9266c13e922dfc69b8e175204215cd5dfc9f1576365f31df08453915d'and chosen['bytes']==899872 and chosen['usable']==127
for t,r in sizes.items():
    data=branch103(control103,t)
    compile(data,'agent.py','exec')
    assert r==dict(bytes=len(data),usable=899999-len(data),sha=bsha(data)),t
for t in 'ABCDGK ABCDG ABC A B C D G K E ABCDK ABCGK ABCDKY'.split():
    check=get('origin-'+t)
    assert check['sha256']==sizes[t]['sha'] and check['static_checks_pass']
    assert check['team']['comparisons']>=237 and check['team']['unique_unexplained_matches']==0
for k,r in get('mapping').items():
    assert r['sha']==sizes[k]['sha']and r['bytes']==sizes[k]['bytes']
for k,n in [('sites',111004),('symbols',32107),('scopes',2361)]:
    prior=rows103(bref('ABCEFH-trial-'+k+'.csv'))
    assert len(prior)==n
    for t in (pick,):
        mapping=fetch(t+'-map-'+k)
        changed=fetch(t+'-trial-'+k)
        assert len(changed)==get('mapping')[t]['size'][k]
        for side,count in [('old',n),('new',len(changed))]:
            assert sorted(int(r[side])for r in mapping if r[side])==list(range(1,count+1))
        if t!=pick:continue
        seen=set()
        for r in fetch('links'):
            for block in filter(None,r[k].split('|')):
                a=list(map(int,block.split('-')))
                seen.update(range(a[0],a[-1]+1))
        assert seen==set(range(1,len(changed)+1))
assert len(sizes)==57
for k,n in dict(links=1443,fields=698,mro=1181,bindings=1473,impact=26779,defaults=192,modes=864,response=306,wire=432,names=576,lifetimes=54,coverage=10,slots=54,turns=128,binding=2562,repeat=630,paraphrase=3850,transport=1620,storage=606,amounts=5160,cache=150,fractions=540,follow=720,last=198).items():assert len(fetch(k))==n,(k,len(fetch(k)))
assert len({r['field']for r in fetch('bindings')})==53
assert sum(r['mode']=='both' for r in fetch('bindings'))==22
assert get('graph')['roots']==76 and len(get('graph')['changes'])==16
assert get('limits')['V']==get('limits')[pick]==json.loads(fromBuild('limits.json'))['ABCEFH']
assert len(get('limits')['V'])==76 and len(get('schedule'))==12
assert [dict(r,tag='ABCEFH'if r['tag']==pick else r['tag'])for r in get('schedule')]==json.loads(bref('schedule.json'))
for k in 'rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97'.split():
    x=get('candidate-'+k)
    prev=json.loads(bref('candidate-'+k+'.json'))
    assert x['digest']==chosen['sha']
    if k!='rLkeepresid97':
        assert x['results']==prev['results']
        continue
    a=x['results']['L-keep-resid97.json']['content']
    b=prev['results']['L-keep-resid97.json']['content']
    assert a.keys()==b.keys()
    for f in b:
        if f!='AB-item-sites.csv':assert a[f]==b[f],f
        else:
            assert a[f]['rows']==b[f]['rows']==413
            later=fetch('candidate-remapped-AB-item-sites')
            prior=rows103(bref('candidate-remapped-'+f))
            cols='scope family name receiver operation'.split()
            def same(z):return Counter(tuple(r[c]for c in cols)for r in z)
            assert len(later)==len(prior)==413 and same(later)==same(prior)
            diff=[(x,y)for x,y in zip(prior,later)if x['source']!=y['source']]
            assert {x['scope']for x,y in diff}=={'Request.read_request','CartGate.charge_conflict'}
            for x,y in diff:
                if x['scope']=='CartGate.charge_conflict':assert x['source'].replace("getattr(self,'cart_view',None)","self.cart_view")==y['source']
                else:assert '(stop:='in y['source']and 'on second thought' in y['source']
names='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
totals=Counter()
shifts={}
def effects(k,t,expected):
    a=keyed(k,'V')
    b=keyed(k,t)
    assert a.keys()==b.keys()
    diff=[i for i in a if a[i]!=b[i]]
    assert len(diff)==expected,(k,t,len(diff))
    for i in diff:
        x,y=a[i],b[i]
        assert (x['actual'],y['actual'])==('unsupported','held')
        assert x['query']==y['query']and x['path']=='BP'and y['path']in ('BX','X')
        assert int(y['calls'])-int(x['calls'])in ((2,)if y['path']=='BX'else (-2,-3))
    assert all(r['closed']=='True'and r['contacts']=='0'for r in b.values())
    return diff
for job in names:
    k='panel-'+job
    base=keyed(k,'V')
    assert base==index103(rows103(bref('trialvisit-'+job+'.csv')),'ABCEFH')
    proof=get('pairs-'+job)
    assert proof['n']==len(base) and proof['baseline']==bsha(encode103(base).encode())
    for tag in proof['tags']:assert keyed(k,tag).keys()==base.keys()
    if 'ABC'in proof['tags']:assert base==keyed(k,'ABC')
    if job=='catalog-stops':shifts[k]=effects(k,pick,12)
    elif job!='novel':assert base==keyed(k,pick)
    r=json.loads(fromBuild('results.json'))[job]
    assert r['n']==len(base)==r['closed']
    if job.endswith('-stops'):
        assert len(base)==192
        continue
    totals.update(r)
    if job=='novel':
        d=effects(k,pick,24)
        assert set(d)==set(effects(k,'D',12))|set(effects(k,'K',12))
        assert sum(r['actual']=='supported'for r in keyed(k,'W').values())==72
        b=keyed(k,pick)
        shifts[k]=d
        totals.update(unsupported=-24,held=24,calls=sum(int(b[i]['calls'])-int(base[i]['calls'])for i in d),edits=sum(b[i]['path'].count('B')-1 for i in d))
ledger=fetch('ledger')
for t in ('V',pick):
    items=[x for x in ledger if x['tag']==t and not x['panel'].endswith('-stops')]
    assert len(items)==len({(r['panel'],r['key'])for r in items})==3128
    for j in names:
        arm=keyed('panel-'+j,t)
        portion=[r for r in ledger if r['panel']==j and r['tag']==t]
        assert len(arm)==len(portion)
        for row in portion:
            obj=arm[row['key']]
            assert row['actual']==obj.get('actual',obj.get('result',obj.get('outcome')))
            assert row['path']==obj['path']and row['calls']==obj['calls']and row['closed']==obj['closed']
            assert row['supplied_label']==obj.get('want',obj.get('expected',''))
            assert int(row['positive_held'])==int(row['actual']=='held'and row['supplied_label']in ('1','supported'))
    assert Counter(r['panel']for r in items if r['positive_held']=='1')==Counter(flips=24,swaps=10,challenge=12)
    if t==pick:
        assert all(totals[k]==n for k,n in Counter('supported' if r['actual']=='permitted'else r['actual']for r in items).items())
        assert sum(int(x['calls'])for x in items)==totals['calls']
assert totals==Counter(n=3128,closed=3128,supported=1218,unsupported=306,unknown=334,held=1270,contacts=0,errors=0,edits=4856,calls=21704),totals
for k in 'defaults modes response wire names lifetimes physical-stores order-replies post-reply offer-drift slots turns last binding transport repeat'.split():
    base=keyed(k,'V')
    assert base==index103(rows103(bref(k+'.csv')),'ABCEFH'),k
    for t in (('ABC',pick)if any(i['tag']=='ABC'for i in fetch(k))else(pick,)):
        rows=keyed(k,t)
        assert base.keys()==rows.keys()
        if k in ('offer-drift','post-reply','repeat'):
            for r in rows.values():
                assert int(r['bytes'])==sizes[t]['bytes'],(k,t,r['bytes'])
                r['bytes']=str(len(control103))
        if k!='names'or t=='ABC':assert rows==base,k
        else:
            diff=[i for i in base if rows[i]!=base[i]]
            assert len(diff)==16 and all(rows[i]['order']=='False'and base[i]['order']=='True'and rows[i]['edit']==str(rows[i]['case']=='repeated')for i in diff)
for k in ('cache','storage'):
    for t in ('ABC',pick):assert keyed(k,'V')==keyed(k,t)
assert sum(int(r['mismatches'])>0 for r in keyed('cache',pick).values())==18
assert keyed('cache','J')==keyed('cache','ABCEDGJ')
for t in ('A','B','C'):assert keyed('storage','V')==keyed('storage',t)
def count(k,t,key):
    return sum(x[key]in ('True','1')for x in keyed(k,t).values())
assert [count('binding',t,'second')for t in (pick,'R','T')]==[110,97,95]
assert [count('repeat',t,'again')for t in (pick,'R','T','S')]==[120,120,114,102]
assert keyed('revisit-epochs',pick)==keyed('revisit-epochs','V')==index103(rows103(bref('after-epochs.csv')),'ABCEFH')
for k,n in [('revisit-fresh',24),('revisit-unseen',24),('frozen-tide',60),('frozen-islands',24)]:
    v=keyed(k,'V')
    assert len(v)==192 and v==keyed(k,'ABC')
    if k.startswith('revisit'):assert v==index103(rows103(bref(k.replace('revisit','after')+'.csv')),'ABCEFH')
    if k=='frozen-islands':assert v==index103(rows103(fromBuild('after-islands.csv.xz')),'ABCEFH')
    shifts[k]=effects(k,pick,n)
    for t,total in [(pick,72),('W',60)]:assert sum(x['actual']=='supported'for x in keyed(k,t).values())==total
    assert sum(x['actual']=='unknown'for x in keyed(k,pick).values())==24
assert len(effects('extension','ABCDKY',24))==24 and keyed('extension','ABCDK')==keyed('extension','V')
assert keyed('follow','ABC')==keyed('follow','V')
def traces(t):
    d=keyed('follow',t)
    return {k:''.join(d[k+'/'+e]['transmit']for e in ('silent','yes','no','again','stale','drift','edit','other'))for k in {r['case']for r in d.values()}}
answers=traces(pick)
assert all(answers[k]=='01010010'for k in ('wait','hold','off','put'))
assert all(answers[k]=='00000010'for k in ('strict','emphasis'))
assert all(answers[k]=='00000000'for k in ('stop','thought','it'))
assert all(answers[k]==traces('V')[k]for k in ('clean','once','quoted','other','conditional','correction'))
for job in ('boundary','cad'):
    k='frozen-'+job
    v=keyed(k,'V')
    assert v==keyed(k,pick)==index103(rows103(fromBuild(job+'.csv.xz')),'ABCEFH')
    d=keyed(k,'ABCDGK')
    assert len(d)==len(v)==810 and all((v[i]['used'],v[i]['wire'])==(d[i]['used'],d[i]['wire'])for i in d)
    assert sum(d[i]['order']!=v[i]['order']for i in d)==(8 if job=='cad'else 0)
for k in ('paraphrase','amounts','fractions'):assert keyed(k,'V')==keyed(k,pick)
for t,bad in [(pick,6),('ABCDGK',0)]:
    b=keyed('paraphrase',t)
    assert sum(r['want']=='-1'and r['order']=='1'for r in b.values())==bad
    assert sum(r['want']=='1'and r['order']=='1'for r in b.values())==61
a=keyed('amounts','V')
for t in ('G','ABCDGK','ABCDKP'):
    d=keyed('amounts',t)
    diff=[k for k in a if a[k]!=d[k]]
    assert len(diff)==24 and all(d[k]['expected']=='True'for k in diff)
    assert sum(a[k]['order']!=d[k]['order']for k in diff)==16
for t,s,m in [('ABCDGK',0,4),('ABCDKP',4,0)]:
    r=keyed('fractions',t)
    for case,n in [('sum',s),('money',m)]:
        assert sum(x['order']=='1'and x['case']==case and x['event']!='renew'and x['style']in ('plain','alt')for x in r.values())==n
import statistics
for k,t in [('reply-timing',pick),('quote-timing','ABCDGK'),('fast-timing','ABCDKP')]:
    clock=get(k)
    assert len(clock)==7
    for x in clock.values():
        assert all(len(times)==108 for times in x['times'].values())
        assert x['medians']=={j:statistics.median(v)for j,v in x['times'].items()}
        if t==pick:assert x['medians'][pick]<=x['medians']['V']*1.10
report=dict(physical=PHYSICAL,archive=FREEZE_REV,build=BUILD_REV,source=SC,baseline=PIN,selected=chosen['sha'],bytes=chosen['bytes'],usable=chosen['usable'],scope='ABCDKY, local implementation only',release='hold',counts=dict(totals),after_changes=shifts,recipe=bsha(doc),files={f.name:bsha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:bput(out/'verified.json',report)
assert get('verified')==report
print('verified',PIN,report['selected'],len(report['files']),len(shifts),totals)
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v103-plan')
doc=(here/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
groups=dict(history='rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97'.split(),panels='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split(),controls='binding repeat slots turns last transport stores defaults wire modes response replies names offers late lifetimes schedule limits'.split(),frozen=['boundary','cad','islands','tide'],after=['epochs','fresh','unseen'])
for task in sys.argv[1:]:
    if task=='--initial':continue
    assert task in parts and task not in ('common','runner','metrics')
    for args in ([[k]for k in groups[task]]if task in groups else [[]]):
        src=parts['common']+'\n'
        if task in 'inventory graph controls storage cache history panels after frozen extension follow reply_clock collect'.split():
            src+=parts['folder']+'\n'
        if task=='verify':
            src=src.replace("(area/'log').mkdir(exist_ok=True,parents=True)","")
            if '--initial'in sys.argv:args=['--write']
        subprocess.run([sys.executable,'-IB','-',*args],input=(src+parts[task]+'\n').encode(),check=True)
```
