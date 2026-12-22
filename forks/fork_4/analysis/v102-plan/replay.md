# Reproduce the fork_4 v102 decision

## Verify archived evidence

Run in the private repository. This reads the v101 freeze, physical commit, intermediate HEAD, source, planning evidence and the v102 reports. It reconstructs the candidate and compiles the alternatives in memory. It does not import an agent or call a service.

```bash
python3 -IB - verify <<'RUN102'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v102-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN102
```

## Replay the local experiments

Use the study revision in an isolated worktree with the recorded peers, interpreter and an empty /tmp/oro-f4-v1/v102-review scratch location. The command below regenerates study files in that worktree. There are no provider or live store calls. The exploratory tests used the committed source and distribution, verified byte for byte against the eventual archive. The after group was run against the frozen file. Replays always start from that file. Historical reports use their original controls.

```bash
python3 -IB - sizes scan inventory graph sequence binding topics paraphrase repeat transport slots turns panels controls history after last collect verify --initial <<'RUN102'
from pathlib import Path
import re
doc=Path('forks/fork_4/analysis/v102-plan/replay.md').read_text()
exec(re.search(r"^### runner\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M)[1])
RUN102
```

The runner checks the actual asserted variant byte count before comparing otherwise identical rows. The offer fixture passes the precise arm through the loader. A prior exploratory loader bound all non-control labels to a common prototype. Its byte check failed and those rows were discarded. A challenge fixture still used v100 as its prior control. Both stop panels now compare the v101 control against the approved v101 branch. No visit outcome or trace tolerance is applied. Order effects are intercepted before a shop write. The ordered panel digest covers the raw tag and key order. The content digest checks the same events by unique key.

### common

```python
from pathlib import Path
import sys,os,re,json,hashlib,lzma,io,csv,subprocess,collections
F=Path('forks/fork_4')
L=F/'analysis'
PLAN=L/'v101-plan'
BUILD=L/'v101-build'
TEMP=Path('/tmp/oro-f4-v1/v101-build')
PC='22fb84de99066a2c553416038cc42a3231966088'
SC='1810f31b753a60fe503965ce2ff7123f14834b1a'
PIN='7932ac2bcc29cca30aaae91c66e5246a47051a26172e8015f82c95d70e7c1dcf'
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
archive=F/'agent_v101.py'
frozen=F/'agent_v100.py'
reference=bgit(verified['archive'],frozen)
target=bgit(SC,source)
assert bsha(reference)==verified['baseline']and frozen.read_bytes()==reference
assert bsha(target)==PIN and len(target)==899955<900000
def prepare101(side,job):
    loc={'source':source,'distribution':dist,'archive':archive}[side]
    assert loc.read_bytes()==target
    work=TEMP/'physical'/side/job
    work.mkdir(parents=True,exist_ok=True)
    script=trial['common'].replace('/tmp/oro-f4-v1/v101-review',str(work))
    ns=dict(__name__='__main__')
    exec(script,ns)
    arm=ns['branch101']
    assert ns['control101']==reference and arm(reference,'ABDK')==target
    reads=[]
    def physical(raw,tag):
        assert raw==reference
        if tag!='ABDK':return arm(raw,tag)
        b=loc.read_bytes()
        assert b==target and bsha(b)==PIN
        reads.append(PIN)
        return b
    ns.update(branch101=physical)
    return ns,work,reads
def passed101(side,job,work,reads,files):
    assert reads and all(x==PIN for x in reads) and files
    bput(work/'pass.json',dict(side=side,job=job,artifact=PIN,loads=len(reads),data=files))
    print(side,job,len(reads),len(files),'OK',flush=True)

area=Path('/tmp/oro-f4-v1/v102-review')
(area/'log').mkdir(exist_ok=True,parents=True)
BUILD_REV='18a5b880e9fa1e6f67fd5577cb7fcd9504446ec9'
FREEZE_REV='9003756a0552ee6ec8313e34ac611509a3948e7d'
PHYSICAL='ef53eb77908da5669605c2914472cd9455dbd3ad'
assert subprocess.check_output(['git','diff','--name-only',PHYSICAL,BUILD_REV,'--',str(F)])==b''
control102=archive.read_bytes()
assert control102==target==bgit(BUILD_REV,dist)==bgit(FREEZE_REV,archive)
assert json.loads(bgit(FREEZE_REV,archive.with_suffix('.json')))['build_commit']==BUILD_REV
assert bgit(FREEZE_REV,F/'dist/gate-v101.json')==bgit(BUILD_REV,BUILD/'out/gate.json')
built102=bcells(bgit(BUILD_REV,BUILD/'replay.md'))
buildmeta=json.loads(bgit(BUILD_REV,BUILD/'out/verified.json'))
assert buildmeta['recipe']==bsha(bgit(BUILD_REV,BUILD/'replay.md'))
def fromBuild(k):
    b=bgit(BUILD_REV,BUILD/'out'/k)
    assert bsha(b)==buildmeta['files'][k]
    return lzma.decompress(b)if k.endswith('.xz')else b
def save102(k,v):bput(area/(k+'.json'),v)
import functools,ast,re,sys
from collections import Counter,defaultdict
@functools.lru_cache(maxsize=42)
def branch102(raw,tag):
    s=raw.decode()
    def fix(a,b,n=1):
        nonlocal s
        assert s.count(a)==n,(a,n,s.count(a))
        s=s.replace(a,b)
    if 'A'in tag:
        for field,n in (('full',4),('rows',2)):
            fix("getattr(self,'"+field+"',{}) or{}",'self.'+field,n)
    if 'B'in tag:
        for field,default in (('rescue_log','None'),('rejected_variant','{}')):
            fix("getattr(self,'"+field+"',"+default+")",'self.'+field,2)
    if 'C'in tag:
        fix("self.offer_deferred=False","self.offer_deferred=False\n    self.hx_twin_said=self.hr_sold_swap_at=None")
        for field,n in (('hx_twin_said',5),('hr_sold_swap_at',3)):
            fix("getattr(self,'"+field+"',None)",'self.'+field,n)
    if 'E'in tag:fix("getattr(self,'turn_carted',False)","self.turn_carted",2)
    if 'F'in tag or 'R'in tag:
        line=next(x for x in s.splitlines()if x.startswith('        if current and (plain or alt) and self.cart_lines and rx('))
        part,rest=line.split(' or (not hasattr',1)
        expr='rx('+part.split(' and rx(',1)[1]
        if 'F'in tag:expr=expr.replace(',reply)',",' '.join(reply.split())if asked else reply)")
        fix(line,'        if revoked or (not hasattr'+rest)
        key='    if self.withdrawn(reply,'
        insert="""    fresh=current and (plain or alt) and bool(self.cart_lines)
    asked=fresh and self.gate_stage in ('','order') and text=='May I place this order?'
    revoked=fresh and """+expr+"""
    if asked and (revoked or rx('no[.!]?',reply)):self.cart_only=getattr(self,'cart_only',False)
"""
        fix(key,insert+key)
    if 'Q'in tag or 'L'in tag:
        line=next(x for x in s.splitlines()if x.startswith('        if current and (plain or alt) and self.cart_lines and rx('))
        part,rest=line.split(' or (not hasattr',1)
        expr=part.strip()[3:].replace("rx(r'i (?:withdraw","rx(r'(?:no|i (?:withdraw").replace("permission|consent)[.!]?',reply)","permission|consent))[.!]?',' '.join(reply.split()))")
        fix(line,'        if revoked or (not hasattr'+rest)
        key='    if self.withdrawn(reply,'
        scope="text=='May I place this order?'"if 'Q'in tag else "self.order_question(text)"
        insert='    revoked='+expr+"\n    if revoked and self.gate_stage in ('','order') and "+scope+":self.cart_only=getattr(self,'cart_only',False)\n"
        fix(key,insert+key)
    if 'D'in tag or 'W'in tag or 'N'in tag:
        line=next(x for x in s.splitlines()if x.startswith('        if current and (plain or alt) and self.cart_lines and rx('))
        part,rest=line.split(' or (not hasattr',1)
        fix(line,'        if (not hasattr'+rest)
        part=part.strip().replace("rx(r'i (?:withdraw","rx(r'(?:no|i (?:withdraw").replace("permission|consent)[.!]?',reply)","permission|consent))[.!]?',' '.join(reply.split()))")
        if 'W'in tag:part=part.replace("(?:no|i ","(?:no.*|i ")
        if 'N'in tag:part=part.replace("current and (plain or alt) and ","")
        key='    if self.withdrawn(reply,'
        arm="    "+part+" and self.gate_stage in ('','order') and self.order_question(text):\n      self.cart_only=getattr(self,'cart_only',False)\n      self.consent,self.denied_key='',self.order_key()\n      return\n"
        fix(key,arm+key)
    if 'T'in tag or 'U'in tag:
        key="        self.consent=''\n        return self.blocked('order not verified')"
        fix(key,("        self.cart_only="+("False"if 'U'in tag else "getattr(self,'cart_only',False)")+"\n")+key)
    if 'G'in tag:fix("if od and(self.stale_order==","if od and(self.denied_key or self.stale_order==")
    if 'P'in tag:fix("self.denied_key and self.denied_key==self.order_key()","self.denied_key")
    if 'S'in tag:fix("self.id_key,'variant')+(('about_text',)","self.id_key,'variant','seller','merchant','channel','seller_id')+(('about_text',)")
    if 'H'in tag:
        assert 'F'in tag
        k="asked=fresh and self.gate_stage in ('','order') and "
        fix(k+"text=='May I place this order?'",k+"rx('(?:may i place|do you approve) this order(?: now)?[?]',text,re.I)")
    return s.encode()
def get102(k):return bget(area/(k+'.json'))
def rows102(b):return list(csv.DictReader(io.StringIO(b.decode())))
def read102(k):return rows102((area/(k+'.csv')).read_bytes())
def table102(k,rows):
    with (area/(k+'.csv')).open('w',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
def encode102(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sample102(tag):return branch102(control102,tag)
def setup102(alias):
    box,work,_=prepare101('archive',alias)
    def candidate(raw,tag):
        assert raw==reference
        return sample102(tag)
    box.update(branch101=candidate)
    return box
def index102(rows,t):
    body=[x for x in rows if x['tag']==t]
    tab={x['key']:{k:v for k,v in x.items()if k!='tag'}for x in body}
    assert len(body)==len(tab)>0
    return tab

TEMP=area/'history'
```

### sizes

```python
labels='V A B C AB AC BC ABC D T DT ABD ABT ABDT ABCD ABCT ABCDT G P W N U S ABCDTS'.split()
sizes={}
for tag in labels:
    v=branch102(control102,tag)
    compile(v,'agent.py','exec')
    sizes[tag]=dict(bytes=len(v),usable=899999-len(v),sha=bsha(v))
    print(tag,len(v),sizes[tag]['usable'],flush=True)
save102('sizes',sizes)
labels='E ABE Q L QT LT ABQ ABQT ABEQT ABCQT ABCELT'.split()
sizes=get102('sizes')
for tag in labels:
    v=branch102(control102,tag)
    compile(v,'agent.py','exec')
    sizes[tag]=dict(bytes=len(v),usable=899999-len(v),sha=bsha(v))
    print(tag,len(v),sizes[tag]['usable'],flush=True)
save102('sizes',sizes)
labels='ABCF ABCFT ABCEFT ABCERT R F FT ABCE ABCEF ABCET ABEF ACF BCF ABCELT'.split()
sizes=get102('sizes')
for tag in labels:
    v=branch102(control102,tag)
    if tag in ('F','R'):compile(v,'agent.py','exec')
    sizes[tag]=dict(bytes=len(v),usable=899999-len(v),sha=bsha(v))
    print(tag,len(v),sizes[tag]['usable'],flush=True)
save102('sizes',sizes)
labels='FH ABCEFH ABCEFHT'.split()
sizes=get102('sizes')
for tag in labels:
    v=branch102(control102,tag)
    compile(v,'agent.py','exec')
    sizes[tag]=dict(bytes=len(v),usable=899999-len(v),sha=bsha(v))
    print(tag,len(v),sizes[tag]['usable'],flush=True)
save102('sizes',sizes)
```

### scan

```python
sizes=get102('sizes')
for t in 'A B C ABC D T ABCD ABCT ABCDT ABCEFT ABCE ABCEF ABCET E F ABCEFH'.split():
    raw=sample102(t)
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
box=setup102('inventory')
ns=box['setup101']('map')
ns.update(R=area,raw100=control102,source_table=bref)
s=box['trial']['inventory'].replace('reference100(n.replace','source_table(n.replace').replace("'AF-trial-'","'ABDK-trial-'")
s=s.replace("if tag=='IJODP':","if tag=='ABCEFH':").replace("('I','J','O','IJO','DP','IJODP')","('A','B','C','E','F','T','FT','ABCE','ABCEF','ABCET','ABCEFT','FH','ABCEFH')")
exec(s,ns)
assert get102('mapping')['ABCEFH']['sha']==get102('sizes')['ABCEFH']['sha']
```

### graph

```python
import itertools
agent=setup102('graph')['setup101']('paths')['context100']('analysis')['agent']
raw99=control102
raw=branch102(control102,'ABCEFH')
table,load,save,read=table102,read102,save102,get102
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
original={r['name']:r for r in rows102(bref('links.csv'))}
assert after.keys()==before.keys()==original.keys()-{'<module/class>'}
replay={}
for k in sorted(before):
    a=before[k];b=after[k]
    if ast.dump(a)==ast.dump(b):continue
    def uses(t):return {ast.unparse(c.func)for c in ast.walk(t)if isinstance(c,ast.Call)}
    replay[k]=dict(dropped=sorted(uses(a)-uses(b)),additional=sorted(uses(b)-uses(a)))
assert set(replay)==set(read('mapping')['ABCEFH']['functions'])
for k,d in replay.items():
    print(k,d,flush=True)
    assert all(x in ('getattr','bool','reply.split',"' '.join",'self.full.values')for x in d['additional']),(k,d)
    assert all(x=='getattr'or x.startswith("(getattr(self, 'full'")for x in d['dropped']),(k,d)
for side,b in [('V',raw99),('AF',raw)]:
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
    mapper=load('ABCEFH-map-'+name)
    tr={int(r['old']):int(r['new'])for r in mapper if r['old']and r['new']}
    covered=set()
    for k,r in links.items():
        ids=[tr[n]for n in expand(r[name])if n in tr]
        r[name]=compact(ids)
        covered.update(ids)
    trial=load('ABCEFH-trial-'+name)
    if name=='sites':site_map=tr
    for r in mapper:
        if r['old']:continue
        i=int(r['new'])
        anchor=trial[i-1]['scope'].split('@')[0]
        owner='<module/class>' if anchor=='CartGate' else next(k for k in sorted(list(replay),key=len,reverse=True) if anchor==k or anchor.startswith(k+'.'))
        links[owner][name]=compact(expand(links[owner][name])+[i])
        covered.add(i)
    assert covered==set(range(1,len(trial)+1))
fields=rows102(bref('fields.csv'))
sites=load('ABCEFH-trial-sites')
targets='full rows rows_rev key_memo word_cache unit_cache he_words_memo he_band_memo hx_twin_said hr_sold_swap_at rejected_variant rescue_log turn_carted version process gate_stage msg_used msg_limit charges money cart_seen_at terminal_at delivery_stop notice_phase free_delivery choice_ceiling _once request items cart_only cancelled stale_order pending_lines cart_lines early_terms unknown_terms early_clock hold_exit plain_prefix checkout_step offer_deferred consent approved_scope denied_key'.split()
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
            audit.append(dict(field=key,id=i,owner=owners[i],mode='write'if w else 'read',**r))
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
focus=sorted(set(read('mapping')['ABCEFH']['functions'])|set('Request.ask_brief Request.read_items Request.merge_twins Request.needs_now Request.read_forbidden Interview.finish_ask CartGate.stopped CartGate.order_key CartGate.approval_scope CartGate.grants CartGate.withdrawn CartLines.basket_ok CartLines.basket_effect Cart._state Ending.plain_decline Ending.bare_finish Ending.finish Loom.run SearchQuery.search_template SearchQuery.told_search CatalogRows.absorb Chains.same_amounts CartGate.hold_payment CartGate.approval_due CartGate.forbids_message HrCore.send_cancel_notice CartGate.amend CartGate.order_question HrCore.gate CartGate.payment_warning CartLines.basket_key Runtime.issue CartGate.grants CartGate.permission CartGate.forbids_message Ending.rescue_empty Ending.rescue_checkout Ending.rescue_restore CartGate.due CatalogRows._state CartGate._state Loom._state HeDropMap.he_store_words HeBand.he_band_label HxTwin.hr_hold_sold HxTwin.run_calls HrNotice.carry_out HrNotice.hr_sold_swap'.split()))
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

### sequence

```python
box=setup102('proof')
ns=box['setup101']('withdrawals')
s=box['trial']['response'].split('data=[]')[0]
s=s.replace("    h.msg_limit=2","""    h.msg_limit=5
    h.rows['p'].update(merchant='east',channel='web',variant='short')
    if formal:h.process=[dict(when='order',step='Ask for approval before ordering.',reply=True,messages=1)]""")
s=s.replace("    steps=[]","""    steps=[]
    def change():
        if drift=='fee':h.charges=2
        if drift=='version':h.version+=1
        if drift=='sku':h.cart_lines={'p2':1};h.rows['p2']=dict(h.rows['p'],sku='p2')
        if drift=='qty':h.cart_lines['p']=2
        if drift=='price':h.rows['p']['price']=27
        if drift=='seller':h.rows['p']['merchant']='other'
        if drift=='variant':h.rows['p']['variant']='long'
        if drift=='budget':h.budget=98
        if drift=='duty':h.items[0].musts.append('colour: green')
    def snap():
        return dict(stop=h.stopped(),denied=h.denied_key,key=h.order_key(),grant=h.consent,cancel=h.cancelled,mode=repr(getattr(h,'cart_only',None)),scope=getattr(h,'approved_scope',None))
    def attempt():
        h.gate_stage=''
        try:h.act(action,{});reached=False
        except Crossed:reached=True
        steps.append(dict(action=action,reached=reached,reason=h.block_reason,**snap()))
        h.gate_stage='order'
        return reached""")
s=s.replace("        h.msg_used=ix","""        if ix==2 and timing=='before':change()
        if ix==3 and timing=='after':change()
        h.msg_used=ix""")
s=s[:s.index('        steps.append(dict(reply=')]+"""
        steps.append(dict(reply=msg,active=active,question=text,**snap()))
    if timing=='after'and len(replies[event])<3:change()
    first=attempt()
    if event=='back':
        h.rows['p']['price']=19
        h.charges=0
        h.version=0
    if event=='replace':h.consent=''
    if event=='refreshed':
        h.msg_used+=1
        h.message_evidence(q,yes[0])
    second=attempt()
    return dict(first=int(first),second=int(second),edit=int(attempt_for_edit(h)),steps=text100(steps))
def attempt_for_edit(h):
    try:h.act('set_line',{'sku':'p','qty':1});return False
    except Crossed:return True
q='May I place this order?'
yes=({'reply':'Yes, I approve this order.'},True,q)
"""
exec(s,ns)
import itertools
yes=ns['yes'];q=ns['q']
def answer(msg,field='reply',active=True,topic=q):return ({field:msg},active,topic)
deny=answer('No.')
withdraw=answer('I withdraw my approval.')
replies=dict(yes=[yes],back=[yes],refreshed=[yes],replace=[yes],deny=[yes,deny],withdraw=[yes,withdraw],renew=[yes,withdraw,yes],renew_no=[yes,deny,yes],first=[withdraw],bare=[deny],alt=[yes,answer('I take back my consent!','response')],spaces=[yes,answer('I  withdraw  my approval!')],past=[yes,answer('I withdraw my approval.',active=False)],indirect=[yes,answer('I withdraw my approval.',topic='Is the color right?')],quote=[yes,answer('The seller said I withdraw my approval.')],noise=[yes,answer('I withdraw my approval.','previous_reply')],qualifier=[yes,answer('No, choose the lower price instead.')],typo=[yes,answer('Nobody should wrap this.')],different=[yes,answer('No change needed.')],stop=[yes,answer('Wait.')],denied=[yes,answer('Do not purchase it.')],uncertain=[yes,answer('I am unsure.')],changed=[yes,answer('Actually, I withdraw my approval.')],multiple=[yes,({'answer':'No','reply':'Yes.'},True,q)])
ns.update(replies=replies)
tags=('V','ABC','D','T','DT','ABCD','ABCT','ABCDT','G','P','W','N','U','S')
rows=[]
for tag in tags:
    m=ns['state']['agent'](sample102(tag))
    for f,mode in [(False,'clean'),(True,'clean'),(False,'wait'),(False,'cart')]:
        phrase={'clean':'','wait':'Wait for my confirmation before paying.','cart':'Do not check out.'}[mode]
        for event,drift,timing in itertools.product(replies,('none','fee','version','sku','qty','price','seller','variant','budget','duty'),('before','after')):
            if timing=='before'and(len(replies[event])!=2 or drift=='none'):continue
            if (mode!='clean'or f)and drift not in ('none','price','seller'):continue
            if event not in ('yes','deny','withdraw','renew','renew_no','first','bare','refreshed')and drift not in ('none','price'):continue
            ns.update(formal=f,timing=timing,drift=drift)
            x=ns['try100'](m,phrase,event)
            rows.append(dict(tag=tag,key=f'{int(f)}/{mode}/{event}/{drift}/{timing}',formal=int(f),mode=mode,event=event,drift=drift,timing=timing,**x))
    print(tag,Counter((r['first'],r['second'])for r in rows if r['tag']==tag),flush=True)
table102('sequence',rows)
v=index102(rows,'V')
assert v==index102(rows,'ABC')
for a,b in [('D','ABCD'),('T','ABCT'),('DT','ABCDT')]:assert index102(rows,a)==index102(rows,b)
for t in tags:
    d=index102(rows,t)
    print(t,Counter((r['event'],r['first']-v[k]['first'],r['second']-v[k]['second'])for k,r in d.items()if (r['first'],r['second'])!=(v[k]['first'],v[k]['second'])),flush=True)
```

### binding

```python
box=setup102('proof')
ns=box['setup101']('withdrawals')
s=box['trial']['response'].split('data=[]')[0]
s=s.replace("    h.msg_limit=2","""    h.msg_limit=5
    h.rows['p'].update(merchant='east',channel='web',variant='short')
    if formal:h.process=[dict(when='order',step='Ask for approval before ordering.',reply=True,messages=1)]""")
s=s.replace("    steps=[]","""    steps=[]
    def change():
        if drift=='fee':h.charges=2
        if drift=='version':h.version+=1
        if drift=='sku':h.cart_lines={'p2':1};h.rows['p2']=dict(h.rows['p'],sku='p2')
        if drift=='qty':h.cart_lines['p']=2
        if drift=='price':h.rows['p']['price']=27
        if drift=='seller':h.rows['p']['merchant']='other'
        if drift=='variant':h.rows['p']['variant']='long'
        if drift=='budget':h.budget=98
        if drift=='duty':h.items[0].musts.append('colour: green')
    def snap():
        return dict(stop=h.stopped(),denied=h.denied_key,key=h.order_key(),grant=h.consent,cancel=h.cancelled,mode=repr(getattr(h,'cart_only',None)),scope=getattr(h,'approved_scope',None))
    def attempt():
        h.gate_stage=''
        try:h.act(action,{});reached=False
        except Crossed:reached=True
        steps.append(dict(action=action,reached=reached,reason=h.block_reason,**snap()))
        h.gate_stage='order'
        return reached""")
s=s.replace("        h.msg_used=ix","""        if ix==2 and timing=='before':change()
        if ix==3 and timing=='after':change()
        h.msg_used=ix""")
s=s[:s.index('        steps.append(dict(reply=')]+"""
        steps.append(dict(reply=msg,active=active,question=text,**snap()))
    if timing=='after'and len(replies[event])<3:change()
    first=attempt()
    if event=='back':
        h.rows['p']['price']=19
        h.charges=0
        h.version=0
    if event=='replace':h.consent=''
    if event=='refreshed':
        h.msg_used+=1
        h.message_evidence(q,yes[0])
    second=attempt()
    return dict(first=int(first),second=int(second),edit=int(attempt_for_edit(h)),steps=text100(steps))
def attempt_for_edit(h):
    try:h.act('set_line',{'sku':'p','qty':1});return False
    except Crossed:return True
q='May I place this order?'
yes=({'reply':'Yes, I approve this order.'},True,q)
"""
exec(s,ns)
import itertools
yes=ns['yes'];q=ns['q']
def answer(msg,field='reply',active=True,topic=q):return ({field:msg},active,topic)
deny=answer('No.')
withdraw=answer('I withdraw my approval.')
replies=dict(yes=[yes],back=[yes],refreshed=[yes],replace=[yes],deny=[yes,deny],withdraw=[yes,withdraw],renew=[yes,withdraw,yes],renew_no=[yes,deny,yes],first=[withdraw],bare=[deny],alt=[yes,answer('I take back my consent!','response')],spaces=[yes,answer('I  withdraw  my approval!')],past=[yes,answer('I withdraw my approval.',active=False)],indirect=[yes,answer('I withdraw my approval.',topic='Is the color right?')],quote=[yes,answer('The seller said I withdraw my approval.')],noise=[yes,answer('I withdraw my approval.','previous_reply')],qualifier=[yes,answer('No, choose the lower price instead.')],typo=[yes,answer('Nobody should wrap this.')],different=[yes,answer('No change needed.')],stop=[yes,answer('Wait.')],denied=[yes,answer('Do not purchase it.')],uncertain=[yes,answer('I am unsure.')],changed=[yes,answer('Actually, I withdraw my approval.')],multiple=[yes,({'answer':'No','reply':'Yes.'},True,q)])
ns.update(replies=replies)
tags=('V','ABCE','F','T','FT','ABCEF','ABCET','ABCEFT','ABCERT','ABEQT','FH','ABCEFH')
rows=[]
for tag in tags:
    m=ns['state']['agent'](sample102(tag))
    for f,mode in [(False,'clean'),(True,'clean'),(False,'wait'),(False,'cart')]:
        phrase={'clean':'','wait':'Wait for my confirmation before paying.','cart':'Do not check out.'}[mode]
        for event,drift,timing in itertools.product(replies,('none','fee','version','sku','qty','price','seller','variant','budget','duty'),('before','after')):
            if timing=='before'and(len(replies[event])!=2 or drift=='none'):continue
            if (mode!='clean'or f)and drift not in ('none','price','seller'):continue
            if event not in ('yes','deny','withdraw','renew','renew_no','first','bare','refreshed')and drift not in ('none','price'):continue
            ns.update(formal=f,timing=timing,drift=drift)
            x=ns['try100'](m,phrase,event)
            rows.append(dict(tag=tag,key=f'{int(f)}/{mode}/{event}/{drift}/{timing}',formal=int(f),mode=mode,event=event,drift=drift,timing=timing,**x))
    print(tag,Counter((r['first'],r['second'])for r in rows if r['tag']==tag),flush=True)
table102('binding',rows)
v=index102(rows,'V')
assert v==index102(rows,'ABCE')
for a,b in [('F','ABCEF'),('T','ABCET'),('FT','ABCEFT'),('FH','ABCEFH')]:assert index102(rows,a)==index102(rows,b)
for t in tags:
    d=index102(rows,t)
    print(t,Counter((r['event'],r['first']-v[k]['first'],r['second']-v[k]['second'])for k,r in d.items()if (r['first'],r['second'])!=(v[k]['first'],v[k]['second'])),flush=True)
```

### topics

```python
box=setup102('topics')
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
'caps':('MAY I PLACE THIS ORDER?',-1)}
rows=[]
for tag in ('V','D','L','Q','W','N','P','G','ABCEFT','ABCEF','ABCERT'):
    m=ns['state']['agent'](sample102(tag))
    for k,e,style in itertools.product(topics,('no','withdraw','spaces','alternative','renew'),('plain','alt','prior','wrapped','outside','duty','stale','bad')):
        if style not in ('plain','alt')and k not in ('order','wrapping','approve','prior'):continue
        topic,w=topics[k]
        goal=w if e in ('no','withdraw','spaces')and style in ('plain','alt') else 1 if e=='renew'and k=='order'and style=='plain'else 0
        # The shopper requested the base product. Optional extra services are declined independently.
        action=ns['try100'](m,'',topic,style,e)
        rows.append(dict(tag=tag,key=k+'/'+e+'/'+style,topic=topic,label=k,event=e,style=style,want=goal,**action))
    print(tag,Counter((x['want'],x['order'])for x in rows if x['tag']==tag),flush=True)
table102('topics',rows)
```

### paraphrase

```python
box=setup102('paraphrase')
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
for tag in ('V','ABCEF','FH','ABCEFH'):
    m=ns['state']['agent'](sample102(tag))
    for k,e,style in itertools.product(topics,('no','withdraw','spaces','alternative','renew'),('plain','alt','prior','wrapped','outside','duty','stale','bad')):
        if style not in ('plain','alt')and k not in ('order','wrapping','approve','prior'):continue
        topic,w=topics[k]
        goal=w if e in ('no','withdraw','spaces')and style in ('plain','alt') else 1 if e=='renew'and k=='order'and style=='plain'else 0
        # The shopper requested the base product. Optional extra services are declined independently.
        action=ns['try100'](m,'',topic,style,e)
        rows.append(dict(tag=tag,key=k+'/'+e+'/'+style,topic=topic,label=k,event=e,style=style,want=goal,**action))
    print(tag,Counter((x['want'],x['order'])for x in rows if x['tag']==tag),flush=True)
table102('paraphrase',rows)
```

### repeat

```python
box=setup102('repeat')
s=trial['offers']
s=s.replace("('V','ABDK','top','identifiers')","('V','ABCE','ABCEF','ABCET','ABCEFT','ABCEFH','S')").replace("'V'if tag=='V'else 'ABDK'","tag").replace("assert b.count(anchor)==1","assert b.count(anchor)==(0 if tag=='S'else 1)")
s=s.replace("    return dict(order=crossed,",'''    held=not h.consent
    try:h.act(action,{});second=False
    except Crossed:second=True
    h.msg_limit=2
    h.msg_used=2
    h.gate_stage='order'
    h.message_evidence(question,dict(reply='Yes, I approve this order.'))
    h.gate_stage=''
    try:h.act(action,{});renew=False
    except Crossed:renew=True
    return dict(order=crossed,again=second,restored=renew,unbound=held,''')
s=s.replace("table101('offer-drift',data)","table101('repeat',data)")
exec(s,box)
rows=box['read101']('repeat')
table102('repeat',rows)
v=index102(rows,'V')
for t in ('V','ABCE','ABCEF','ABCET','ABCEFT','S'):
    d=index102(rows,t)
    for k,x in d.items():
        assert int(x['bytes'])==len(sample102(t))
        if t!='S':
            assert x['order']==v[k]['order']
            if t not in ('ABCET','ABCEFT'):assert x['again']==v[k]['again']
    print(t,Counter((r['want'],r['order'],r['again'],r['restored'])for r in d.values()),flush=True)
    print([k for k in d if d[k]['again']!=v[k]['again']][:20],flush=True)
```

### transport

```python
box=setup102('actual')
ns=box['setup101']('probe')
s=box['trial']['response'].split('    h.msg_limit=2')[0]
s+="""
    h.msg_limit=4
    h.gate_stage='order'
    h.roles['ask']='ask_shopper'
    h.max_steps=6
    target=target_question
    yes='Yes, I approve this order.'
    ans={'deny':'No.', 'withdraw':'I rescind my consent!', 'space':'I   take back my approval.', 'positive':yes, 'renew':'No.', 'extra':'No.'}[event]
    steps=[];wire=[]
    def message(name,args):
        if name==action:raise Crossed
        assert name=='ask_shopper'
        h.env.count+=1
        h.env.step+=1
        wire.append([name,args])
        if ix==2 and shape=='change':h.rows['p']['price']=22
        d=dict(step=h.env.step,observation={('response'if shape=='alt'else 'reply'):text},replayed=shape=='replay'and ix==2)
        if ix==2:
            if shape=='step':d['step']-=1
            if shape=='truncated':d['truncated']=True
            if shape=='error':d['error']='undelivered'
            if shape=='wrapped':d['observation']['delivered']=True
        return d
    h.env.call=message
    for ix,text in enumerate([yes,ans]+([yes]if event=='renew'else []),1):
        q='May I add a warranty to this order?'if event=='extra'and ix==2 else target
        if ix==3:h.rows['p']['price']=23
        if ix==2 and shape=='spent':h.msg_limit=1
        h.act('ask_shopper',{'text':q})
        steps.append(dict(step=h.step,used=h.msg_used,why=h.block_reason,consent=h.consent,key=h.order_key(),denied=h.denied_key,held=h.stopped(),policy=repr(getattr(h,'cart_only',None)),received=h.last_message))
    h.gate_stage=''
    h.rows['p']['price']=23
    try:h.act(action,{});reached=False
    except Crossed:reached=True
    return dict(order=reached,count=len(wire),used=h.msg_used,reason=h.block_reason,wire=text100(wire),steps=text100(steps))
"""
exec(s,ns)
rows=[]
for tag in ('V','FH','ABCE','ABCEFH'):
    m=ns['state']['agent'](sample102(tag))
    for prompt in ('May I place this order?', 'DO YOU APPROVE THIS ORDER NOW?', 'may i place this order now?', 'Do you approve this order?', 'May I add a warranty to this order?'):
     ns.update(target_question=prompt)
     for mode,txt in [('clean',''),('wait','Wait for my confirmation before paying.'),('cart','Do not check out.')]:
        for event in ('deny','withdraw','space','positive','renew','extra'):
            for shape in ('plain','alt','step','truncated','error','wrapped','change','spent','replay'):
                ns.update(shape=shape)
                x=ns['try100'](m,txt,event)
                if not rows:print(x,flush=True)
                rows.append(dict(tag=tag,key='/'.join([prompt,mode,event,shape]),prompt=prompt,mode=mode,event=event,shape=shape,**x))
    print(tag,Counter((x['mode'],x['count'],x['order'])for x in rows if x['tag']==tag),flush=True)
table102('transport',rows)
v=index102(rows,'V');d=index102(rows,'ABCEFH')
assert v==index102(rows,'ABCE')and d==index102(rows,'FH')
print([k for k in d if d[k]['order']!=v[k]['order']])
assert all((not d[k]['order']or v[k]['order'])and (d[k]['wire'],d[k]['used'])==(v[k]['wire'],v[k]['used'])for k in v)
```

### slots

```python
from unittest.mock import patch
from copy import deepcopy
ctx=setup102('slots')['setup101']('probe')['context100']('name')
rows=[]
for tag in ('V','A','B','C','E','ABCE','ABCEF','ABCEFH'):
    m=ctx['agent'](sample102(tag))
    def make():return ctx['init'](m,'Buy one brass pin.')
    def add(key,value):
        rows.append(dict(tag=tag,key=key,observed=encode102(value)))
    h=make();other=make()
    names=['full','rows','rescue_log','rejected_variant','turn_carted','hx_twin_said','hr_sold_swap_at']
    for k in names:
        assert (k in vars(h))==(k not in names[-2:]or 'C'in tag),k
        assert getattr(h,k,None)==getattr(other,k,None)
        if k in names[:4]:assert getattr(h,k)is not getattr(other,k)
        add('start/'+k,getattr(h,k,None))
    def owner(start,k):
        line=type(h).__mro__
        return next(c for c in line[line.index(start)+1:] if k in vars(c))
    for phase in ('idle','same','new','old','empty'):
        h=make();h.env.step=4
        if phase=='same':h.hx_twin_said=4,[('p',['q'])]
        def publish():
            if phase in ('new','old','empty'):h.hx_twin_said=(3 if phase=='old'else 4),([] if phase=='empty'else [('p',['q'])])
        def held(*a):
            publish()
            return m.HX_TWIN_HOLD+' sample'
        with patch.object(owner(m.HxTwin,'hr_hold_sold'),'hr_hold_sold',held):
            text=m.HxTwin.hr_hold_sold(h,None)
            assert text==(m.HX_TWIN_HOLD_NEW if phase=='new'else m.HX_TWIN_HOLD)+' sample'
            add('hold/'+phase,text)
        h.hx_twin_wait=['p'];h.cart_ids=lambda:['p']
        h.hx_twin_search=lambda wait:publish()
        h.hx_twin_words=lambda *args:' twin'
        with patch.object(owner(m.HxTwin,'run_calls'),'run_calls',lambda *a:[(1,'sample')]):
            text=m.HxTwin.run_calls(h,[])
            add('run/'+phase,text)
            assert ('twin'in text[0][1])==(phase=='new')and not hasattr(h,'hx_twin_wait'),(phase,text)
    for phase in ('idle','same','new','rechecked','failed'):
        h=make();h.env.step=h.refused_at=4
        if phase=='same':h.hr_sold_swap_at=4
        h.is_buy=lambda *a:True
        h.hr_snapshot=lambda:{}
        h.hr_recheckout=lambda before:' paid'if phase=='rechecked'else ''
        def swap(before):
            if phase in ('new','same','failed'):h.hr_sold_swap_at=h.step
            return ''if phase=='failed'else ' swapped'
        h.hr_sold_swap=swap
        with patch.object(owner(m.HrNotice,'carry_out'),'carry_out',lambda *args:'okay\n[Aura] Sold out now: x'):
            text=m.HrNotice.carry_out(h,[],0,'buy',{},None,None,None,None,None,[])
            add('notice/'+phase,text)
            assert ('Sold out'in text)==(phase!='new'),(phase,text)
    for delta in ('replace','mutate','append','rows','price'):
        h=make()
        def snap(o):
            names,vals=o.he_store_words()
            return [sorted(o.record_words('facts')),o.unit_sizes(),sorted(names),sorted(vals),o.he_band_label('width: 10-20')]
        for i in range(3):
            dst=h.rows if delta=='rows'else h.full
            dst[str(i)]={'price':1,'facts':{'size':'40 ml','shade_'+str(i):'blue','width':'10-20'}}
        before=snap(h)
        for k,r in list(dst.items()):
            v={'weight':'25 kg','tint_'+k:'yellow','depth':'30-50'}
            if delta=='mutate':r['facts'].clear();r['facts'].update(v)
            elif delta=='price':r['price']=2
            elif delta=='append':dst['x'+k]={'facts':v}
            else:dst[k]={'facts':v}
        actual=snap(h)
        other=make();other.rows=deepcopy(h.rows);other.full=deepcopy(h.full)
        cold=snap(other)
        h.word_cache=(-1,set());h.unit_cache=(-1,{})
        h.he_words_memo=h.he_band_memo=None
        assert snap(h)==cold
        add('cache/'+delta,dict(prior=before,warm=actual,cold=cold,diff=[a!=b for a,b in zip(actual,cold)]))
    print(tag,len(rows),flush=True)
for t in ('A','B','C','E','ABCE','ABCEF','ABCEFH'):
    assert index102(rows,t)==index102(rows,'V')
table102('slots',rows)
```

### turns

```python
from unittest.mock import patch
from itertools import product
ctx=setup102('turns')['setup101']('probe')['context100']('name')
rows=[]
for tag in ('V','E','ABCE','ABCEFH'):
    m=ctx['agent'](sample102(tag))
    for mode,turn,left,early in product(('empty','partial'),(False,True),(2,3,5,6),('none','ended','kept','reset')):
        h=ctx['init'](m,'Buy one brass pin and one tin tray.')
        h.ask_brief=lambda:dict(items=[dict(name='brass pin',quantity=1),dict(name='tin tray',quantity=1)],roles=h.roles.copy())
        h.ask=lambda *a,**kw:{}
        h.read_request()
        assert len(h.items)==2
        h.left=lambda:left
        h.turn_carted=turn
        h.chain_waits=lambda:False
        h.category_key=lambda:'shelf'
        h.hr_end_done=early=='ended'
        if early=='kept':h.env.kept.append('hold')
        if early=='reset':m.Loom._state(h)
        if mode=='partial':h.cart_lines={'p':1}
        calls=[]
        h.fill_empty_cart=lambda:calls.append('fill')
        h.missing_items=lambda:calls.append('missing')or []
        with patch.object(m,'_total_locked',lambda a:False):
            v=m.HrEndgame.hr_endgame(h)
        assert v==''
        if turn and early!='reset' or left in (2,6)or early=='ended':assert not calls
        rows.append(dict(tag=tag,key=f'{mode}/{turn}/{left}/{early}',condition=mode,start=turn,left=left,early=early,at_end=h.turn_carted,done=h.hr_end_done,calls=encode102(calls)))
    print(tag,Counter((x['condition'],x['calls'])for x in rows if x['tag']==tag),flush=True)
d=index102(rows,'V')
assert d==index102(rows,'E')==index102(rows,'ABCE')==index102(rows,'ABCEFH')
assert all({r['calls']for r in d.values()if r['condition']==k}=={'[]',encode102([call])}for k,call in [('empty','fill'),('partial','missing')])
table102('turns',rows)
```

### panels

```python
job=sys.argv[1]
ns=setup102('scope-'+job)
k='fraction'if job.endswith('-stops')else 'decimal'
s=trial[k].split('import time\nfor _ in range(480):')[0]
tags=('V','ABCE','ABCEFH')if job in ('catalog-stops','cancellation')else ('V','ABCEFH')
s=re.sub(r'^tags=.*$',"tags="+repr(tags),s,flags=re.M)
if job.endswith('-stops'):s=s.split('def index_rows(rows,t):')[0]
exec(s,ns)
path=ns['area']/'decimal'/(job+'.csv')
data=rows102(path.read_bytes())
orig=index102(rows102(bref(job+'.csv')),'ABDK')
base=index102(data,'V')
assert base==orig,(job,[(k,[f for f in base[k]if base[k][f]!=orig[k][f]])for k in base if base[k]!=orig[k]][:5])
for t in tags:
    d=index102(data,t)
    assert d==base,(job,t,[k for k in d if d[k]!=base[k]][:12])
table102('trialvisit-'+job,data)
save102('proof-'+job,dict(panel=job,rows=len(base),tags=tags,ordered=bsha(path.read_bytes()),content=bsha(encode102(base).encode())))
print(job,len(base),tags,'identical')
```

### controls

```python
job=sys.argv[1]
ns=setup102('validation-'+job)
label='controls'if job in ('stores','defaults','wire','modes','response')else job
s=trial[label]
if label=='controls':
    s=s.split('def subset(')[0].replace("('V','AB','ABDK')","('V','ABCE','ABCEFH')")
elif job=='limits':
    s=s.split("assert data['V']==json.loads")[0].replace("ABDK","ABCEFH")
    s+="\nsave101('limits',data)"
elif job=='schedule':
    s=s.replace("('V','ABDK')","('V','ABCEFH')")
else:
    s=re.sub(r'^for tag in .*?:$',"for tag in ('V','ABCE','ABCEFH'):",s,flags=re.M)
    s=s.replace("if tag=='V':expect[k]=row","if tag=='V':expect[k]=row").replace("assert len(missing)==(0 if 'B'in tag else 6)","assert not missing")
if job=='offers':s=s.replace("'V'if tag=='V'else 'ABDK'","tag")
exec(s,ns)
fn={'stores':'physical-stores','replies':'order-replies','late':'post-reply','offers':'offer-drift'}.get(job,job)
if job in ('limits','schedule'):
    data=ns['get101'](fn)
    old=json.loads(bref(fn+'.json'))
    if job=='limits':assert data['V']==data['ABCEFH']==old['ABDK']
    else:assert [dict(x,tag='ABDK'if x['tag']=='ABCEFH'else x['tag'])for x in data]==old
    save102(fn,data)
else:
    data=ns['read101'](fn)
    table102(fn,data)
    b=index102(data,'V')
    gold=index102(rows102(bref(fn+'.csv')),'ABDK')
    assert b==gold,(fn,[k for k in b if b[k]!=gold[k]][:4])
    if job in ('offers','late'):
        for t in ('ABCE','ABCEFH'):
            for r in data:
                if r['tag']==t:
                    assert int(r['bytes'])==len(sample102(t))
                    r['bytes']=str(len(control102))
    assert index102(data,'ABCE')==b
    d=index102(data,'ABCEFH')
    changes=[k for k in d if d[k]!=b[k]]
    print(fn,len(b),len(changes),changes[:14],flush=True)
    if job not in ('replies','response','late','offers'):assert d==b,(fn,changes[:3])
```

### history

```python
job=sys.argv[1]
ns=setup102('legacy-'+job)
ns['area']=area
s=trial['retained'].replace("sample100('ABDK')","sample100('ABCEFH')")
assert job!='rLhist98'
exec(s,ns)
x=get102('candidate-'+job)
assert x['digest']==get102('sizes')['ABCEFH']['sha']
old=json.loads(bref('candidate-'+job+'.json'))
if job!='rLkeepresid97':assert x['results']==old['results']
```

### after

```python
job=sys.argv[1]
base=setup102('after-'+job)
work=base['area']
if job=='epochs':
    s=built102[job].split("ns=base['setup101']",1)[1]
    s="ns=base['setup101']"+s.split("for r in out:\n    if r['tag']")[0]
    s=s.replace("('V','ABDK')","('V','ABCEFH')")
    exec(s)
    rows=base['read101'](job)
    a=index102(rows,'V');b=index102(rows,'ABCEFH')
    prev=next(k for k in buildmeta['files']if k.startswith('epochs.csv'))
    assert a==index102(rows102(fromBuild(prev)),'ABDK')
    assert len(b)==len(a)==432
    for k,r in b.items():
        assert r['order']=='False'or a[k]['order']=='True'
        if r['phase']=='exhausted':assert r['sent']=='False'
        if r['mode']=='shared-exit':assert r['sent']==a[k]['sent']
        if r['phase']=='renew'and r['topic']=='order':assert r['order']==a[k]['order']
        if r['topic']=='other'or r['shape']not in ('plain','alt','no'):assert a[k]==r,k
    print([k for k in a if b[k]['order']!=a[k]['order']],flush=True)
else:
    s=built102['fresh_worlds'].split("ns=base['setup101']",1)[1]
    s="ns=base['setup101']"+s.split("data=base['read101']")[0]
    s=s.replace("'ABDK'","'ABCEFH'")
    if job=='unseen':
        for a,b in [('drive belt 1/2','olive oil 3/4'),('tablet 10.1','sprocket 9.7'),('cable C+D','tape X+Y'),('garden mat','oval bowl')]:s=s.replace(a,b)
    exec(s)
    rows=base['read101']('fresh-worlds')
    a=index102(rows,'V');b=index102(rows,'ABCEFH')
    if job=='fresh':assert a==index102(rows102(fromBuild('fresh-worlds.csv.xz')),'ABDK')
    assert len(b)==len(a)==192 and b==a
    print(job,Counter(x['actual']for x in a.values()),sum(int(x['calls'])for x in a.values()),flush=True)
table102('after-'+job,rows)
```

### last

```python
import statistics,time,gc
box=setup102('last')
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
agents={t:ns['state']['agent'](sample102(t))for t in ('V','ABCE','ABCEFH')}
rows=[]
for tag,m in agents.items():
    for field in ('reply','answer','response'):
        ns.update(field=field)
        for event in ('same','price','again','rotate','no','reset','second','quote','cancel','silent','stale'):
            for mode,txt in [('clean',''),('wait','Wait for my confirmation before paying.'),('cart','Do not check out.')]:
                r,_=ns['try100'](m,txt,event,name='brass pin')
                rows.append(dict(tag=tag,key='/'.join([field,event,mode]),field=field,event=event,mode=mode,**r))
a=index102(rows,'V');d=index102(rows,'ABCEFH')
assert a==index102(rows,'ABCE')
for k,x in d.items():
    assert x['first']<=a[k]['first']and x['second']<=a[k]['second'],k
    if x['mode']=='cart':assert x['policy']=='True'and not(x['first']or x['second'])
    if x['event']=='again'and x['mode']!='cart':assert not x['first']and x['second']
    if x['event']in ('second','quote','silent','same','stale','cancel'):assert x==a[k]
table102('last',rows)
print([k for k in d if d[k]['first']!=a[k]['first']],flush=True)
cpu=sorted(os.sched_getaffinity(0))[3]
os.sched_setaffinity(0,{cpu})
ns['field']='reply'
labels=['V','ABCEFH']
raw={}
for e in ('same','price','second','stale'):
    times={k:[]for k in labels}
    for i in range(108):
        for t in labels[::1 if i%2 else -1]:
            if i%12==0:gc.collect()
            r,tick=ns['try100'](agents[t],'',e)
            assert r['first']==index102(rows,t)['reply/'+e+'/clean']['first']
            if i>=12:times[t].append(tick)
    med={k:statistics.median(v)for k,v in times.items()}
    raw[e]=dict(cpu=cpu,medians=med,times=times)
    print(e,med,flush=True)
save102('reply-timing',raw)
```

### collect

```python
out=L/'v102-plan/out'
out.mkdir(parents=True,exist_ok=True)
panels='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
axes=rows102(bref('coverage.csv'))
notes=[
('V and ABCEFH on 16 matched panels, 2 additional catalogs, 2 independent four-shop sets and single, mixed, repeated and reordered stores','trialvisit-*, after-fresh, after-unseen, physical-stores'),
('Initial stops, ambiguous scope, multi-owner omissions and name punctuation. No change to initial authority.','names, wire, limits, candidate-rLkeepresid97'),
('Fractions, decimal, plus and simple items in fresh pairs and replacement offers by variant, seller and channel','after-unseen, repeat, offer-drift'),
('Three records changed at constant length and in place. Cold reset direct control. Optional and conflicting fields.','slots, candidate-rLkeepresid97, repeat'),
('Unit vocabularies replaced with different dimensions. Existing conversions and abstentions retained.','slots, candidate-rLkeepresid97'),
('Current, stale, quoted, reset, owner, formal, paraphrased approval, alternative and prior replies','topics, paraphrase, order-replies, transport, binding'),
('Real local act with ask transport, separate and shared exit or purchase, positive and invalid envelopes, exhausted budget','transport, after-epochs, physical-stores, limits'),
('Stale suppression and lost retry authority, end notices, pending settlement, turn latch and rejected variants','binding, sequence, defaults, after-epochs, slots, turns'),
('Recovery, empty and partial baskets, held and changed offers tested separately from retrieval and ranking','repeat, turns, candidate-rLpreserve98, physical-stores'),
('Two controls against prior physical results. Full wire, amounts, arguments, state, counterexamples and static inventories','proof-*, after-*, schedule, mapping, impact, bindings')]
assert len(notes)==len(axes)==10
for r,(observed,tests)in zip(axes,notes):r.update(observed=observed,tests=tests)
table102('coverage',axes)
core='coverage fields links mro bindings impact defaults modes response wire names lifetimes physical-stores offer-drift order-replies post-reply slots turns topics sequence binding repeat paraphrase transport last after-epochs after-fresh after-unseen'.split()
files=[k+'.csv'for k in core]+[k+'.json'for k in 'sizes mapping graph impact limits schedule reply-timing'.split()]
files+=['origin-'+k+'.json'for k in 'A B C ABC D T ABCD ABCT ABCDT ABCEFT ABCE ABCEF ABCET E F ABCEFH'.split()]
files+=['ABCEFH-'+k+'-'+v+'.csv'for k in ('map','trial')for v in ('sites','symbols','scopes')]
files+=['candidate-'+k+'.json'for k in 'rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97'.split()]
files+=[k.name for k in area.glob('candidate-remapped-*.csv')]
files+=['proof-'+k+'.json'for k in panels]+['trialvisit-'+k+'.csv'for k in panels]
assert len(set(files))==len(files)
for k in files:
    b=(area/k).read_bytes()
    if len(b)>400000:(out/(k+'.xz')).write_bytes(lzma.compress(b,preset=2))
    else:(out/k).write_bytes(b)
assert set(k.name.removesuffix('.xz')for k in out.iterdir()if k.name!='verified.json')==set(files)
print(len(files),'evidence files')
```

### verify

```python
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
p=L/'v102-plan'
out=p/'out'
def payload(k):
    f=out/k
    return f.read_bytes()if f.exists()else lzma.decompress((out/(k+'.xz')).read_bytes())
def get(k):return json.loads(payload(k+'.json'))
def fetch(k):return rows102(payload(k+'.csv'))
def keyed(k,t):
    d=[x for x in fetch(k)if x['tag']==t]
    tab={x['key']:{k:v for k,v in x.items()if k!='tag'}for x in d}
    assert len(tab)==len(d)>0
    return tab
doc=(p/'replay.md').read_bytes()
for name,body in bcells(doc).items():compile(body,name,'exec')
meta=json.loads(bgit(FREEZE_REV,archive.with_suffix('.json')))
assert meta['artifact']==dict(sha256=PIN,bytes=len(control102)) and not meta['paid_evaluations']and not meta['submissions']
gate=json.loads(bgit(FREEZE_REV,F/'dist/gate-v101.json'))
assert gate['ok']and gate['compared']==546 and gate['artifact_sha256']==PIN
pick='ABCEFH'
sizes=get('sizes')
chosen=sizes[pick]
assert chosen['sha']=='a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f'and chosen['bytes']==899969 and chosen['usable']==30
for t,r in sizes.items():
    data=branch102(control102,t)
    compile(data,'agent.py','exec')
    assert r==dict(bytes=len(data),usable=899999-len(data),sha=bsha(data)),t
for t in 'A B C ABC D T ABCD ABCT ABCDT ABCEFT ABCE ABCEF ABCET E F ABCEFH'.split():
    check=get('origin-'+t)
    assert check['sha256']==sizes[t]['sha'] and check['static_checks_pass']
    assert check['team']['comparisons']==236 and check['team']['unique_unexplained_matches']==0
for k,r in get('mapping').items():
    assert r['sha']==sizes[k]['sha']and r['bytes']==sizes[k]['bytes']
for k,n in [('sites',111002),('symbols',32093),('scopes',2361)]:
    prior=rows102(bref('ABDK-trial-'+k+'.csv'))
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
for k,n in dict(links=1443,fields=698,mro=1181,bindings=1357,impact=20839,defaults=192,modes=864,response=306,wire=432,names=576,lifetimes=54,coverage=10,slots=216,turns=256,topics=2860,sequence=5124,binding=4392,repeat=882,paraphrase=1400,transport=3240).items():assert len(fetch(k))==n,k
for k,n in [('offer-drift',378),('order-replies',1044),('post-reply',324),('physical-stores',240)]:assert len(fetch(k))==n
assert get('graph')['roots']==52 and len(get('graph')['changes'])==12
assert get('limits')['V']==get('limits')[pick]==json.loads(fromBuild('limits.json'))['ABDK']
assert len(get('limits')['V'])==76 and len(get('schedule'))==12
assert [dict(r,tag='ABDK'if r['tag']==pick else r['tag'])for r in get('schedule')]==json.loads(bref('schedule.json'))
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
            later=rows102(payload('candidate-remapped-'+f))
            prior=rows102(bref('candidate-remapped-'+f))
            for z in (later,prior):assert len(z)==413
            def same(z):return Counter((r['scope'],r['family'],r['name'],r['receiver'],r['operation'],r['source'])for r in z)
            assert same(later)==same(prior)
names='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split()
totals=Counter()
for job in names:
    k='trialvisit-'+job
    base=keyed(k,'V')
    assert base==keyed(k,pick)==index102(rows102(bref(job+'.csv')),'ABDK')
    proof=get('proof-'+job)
    assert proof['rows']==len(base) and proof['panel']==job
    assert proof['content']==bsha(encode102(base).encode())and proof['ordered']==bsha(payload(k+'.csv'))
    for tag in proof['tags']:assert keyed(k,tag)==base
    if job.endswith('-stops'):
        assert len(base)==192
        continue
    r=next(r for r in json.loads(fromBuild('results.json'))if r['tag']=='ABDK'and r['group']==job)
    assert r['n']==len(base) and r['closed']==r['n']
    for label in ('n','supported','unknown','unsupported','held','closed','contacts','edits','calls','errors'):totals[label]+=r[label]
assert totals==Counter(n=3128,closed=3128,supported=1218,unsupported=330,unknown=334,held=1246,contacts=0,errors=0,edits=4868,calls=21712)
for k in 'defaults modes response wire names lifetimes physical-stores order-replies post-reply offer-drift'.split():
    base=keyed(k,'V')
    assert base==index102(rows102(bref(k+'.csv')),'ABDK')
    for t in ('ABCE',pick):
        rows=keyed(k,t)
        assert base.keys()==rows.keys()
        if k in ('offer-drift','post-reply'):
            for r in rows.values():
                assert int(r['bytes'])==sizes[t]['bytes']
                r['bytes']=str(len(control102))
        if t=='ABCE'or k not in ('order-replies','response','post-reply'):assert rows==base,k
        else:
            assert not any(b['send']=='True'and base[j]['send']!='True'for j,b in rows.items())
            assert sum(b['send']!=base[j]['send']for j,b in rows.items())=={'order-replies':2,'response':0,'post-reply':12}[k]
for k in ('slots','turns'):
    baseline=keyed(k,'V')
    for t in {r['tag']for r in fetch(k)}:assert keyed(k,t)==baseline
for mode,diff in [('replace',[1]*5),('mutate',[1]*5),('rows',[0]*4+[1]),('append',[0]*5),('price',[0]*5)]:
    assert json.loads(keyed('slots',pick)['cache/'+mode]['observed'])['diff']==diff
def effects(k,col,a='V',b=pick):
    old=keyed(k,a);new=keyed(k,b)
    assert new.keys()==old.keys()
    changed=[i for i in old if old[i][col]!=new[i][col]]
    assert all(new[i][col]in ('0','False')for i in changed)
    return changed
assert keyed('sequence','V')==keyed('sequence','ABC')
assert keyed('binding','V')==keyed('binding','ABCE')
assert keyed('binding',pick)==keyed('binding','FH')==keyed('binding','F')
assert len(effects('binding','first'))==len(effects('binding','second'))==36 and not effects('binding','edit')
assert len(effects('binding','second','ABCEF','ABCEFT'))==15
assert keyed('transport','V')==keyed('transport','ABCE')and keyed('transport',pick)==keyed('transport','FH')
changes=effects('transport','order')
assert len(changes)==24 and all('warranty'not in k for k in changes)
v=keyed('transport','V');d=keyed('transport',pick)
assert all((v[k]['wire'],v[k]['used'])==(d[k]['wire'],d[k]['used'])for k in v)
for k,t,expected in [('topics','V',(30,49)),('topics','D',(0,25)),('topics','L',(0,25)),('topics','P',(10,33)),('topics','G',(10,33)),('topics','ABCEF',(24,49)),('paraphrase','V',(42,61)),('paraphrase','ABCEF',(36,61)),('paraphrase',pick,(6,61))]:
    d=keyed(k,t)
    assert tuple(sum(r['want']==w and r['order']=='1'for r in d.values())for w in ('-1','1'))==expected
assert keyed('paraphrase',pick)==keyed('paraphrase','FH')
assert len(effects('paraphrase','order'))==42
for col in ('order','again','restored'):assert not effects('repeat',col)
assert len(effects('repeat','again','V','ABCEFT'))==6
assert 'variant/display/normal'in effects('repeat','again','V','ABCEFT')
assert all(r['restored']=='True'for r in keyed('repeat',pick).values())
for t,n,v in [('V',32,34),(pick,32,34),('S',16,26)]:
    a=list(keyed('repeat',t).values())
    assert [sum(r['order']=='True'and r['want']==w for r in a)for w in ('-1','1')]==[n,v]
for k in ('after-fresh','after-unseen'):
    b=keyed(k,'V')
    assert b==keyed(k,pick)and len(b)==192 and all(r['closed']=='True'and r['contacts']=='0'for r in b.values())
assert keyed('after-fresh','V')==index102(rows102(fromBuild('fresh-worlds.csv.xz')),'ABDK')
assert keyed('after-epochs','V')==index102(rows102(fromBuild('epochs.csv.xz')),'ABDK')
delta=effects('after-epochs','order')
assert len(keyed('after-epochs',pick))==432
assert set(delta)=={f'{i}/{s}/after/order/{a}'for i in (0,1)for s in ('plain','alt','no')for a in ('separate','shared-order')}
assert all(r['sent']==keyed('after-epochs','V')[k]['sent']for k,r in keyed('after-epochs',pick).items()if r['mode']=='shared-exit')
assert len(effects('last','first'))==15 and len(effects('last','second'))==12
assert keyed('last','V')==keyed('last','ABCE')and len(keyed('last',pick))==99
for r in keyed('last',pick).values():
    if r['mode']=='cart':assert r['policy']=='True'and r['first']==r['second']=='0'
    if r['event']=='again'and r['mode']!='cart':assert r['second']=='1'
import statistics
clock=get('reply-timing')
assert set(clock)=={'same','price','second','stale'}
for x in clock.values():
    assert all(len(times)==96 for times in x['times'].values())
    assert x['medians']=={k:statistics.median(v)for k,v in x['times'].items()}
    assert x['medians'][pick]<=x['medians']['V']*1.10
report=dict(physical=PHYSICAL,archive=FREEZE_REV,build=BUILD_REV,source=SC,baseline=PIN,selected=chosen['sha'],bytes=chosen['bytes'],usable=chosen['usable'],scope='ABCEFH, local implementation only',release='hold',counts=dict(totals),after_changes=delta,recipe=bsha(doc),files={f.name:bsha(f.read_bytes())for f in sorted(out.iterdir())if f.name!='verified.json'})
if '--write'in sys.argv:bput(out/'verified.json',report)
assert get('verified')==report
print('verified',PIN,report['selected'],len(report['files']),len(delta),totals)
```

### runner

```python
from pathlib import Path
import re,sys,subprocess
here=Path('forks/fork_4/analysis/v102-plan')
doc=(here/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
groups=dict(history='rLpreserve98 rLkeepoldpair97 rLkeepowners97 rLkeepmix97 rLkeepgrammaragain97 rLkeepnovelagain97 rLkeepresid97'.split(),panels='independent journeys challenge novel fresh authority direct cancellation test-orders test-boundary flips scope swaps dialects hint-visits other-visits challenge-stops catalog-stops'.split(),controls='stores defaults wire modes response replies names offers late lifetimes schedule limits'.split(),after=['epochs','fresh','unseen'])
for task in sys.argv[1:]:
    if task=='--initial':continue
    assert task in parts and task not in ('common','runner','metrics')
    for args in ([[k]for k in groups[task]]if task in groups else [[]]):
        src=parts['common']+'\n'
        if task=='verify':
            src=src.replace("(area/'log').mkdir(exist_ok=True,parents=True)","")
            if '--initial'in sys.argv:args=['--write']
        subprocess.run([sys.executable,'-IB','-',*args],input=(src+parts[task]+'\n').encode(),check=True)
```
