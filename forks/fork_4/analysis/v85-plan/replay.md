# Reproduce the independent v84 review

From the private ORO Git root, use Bash and Python 3.12 with the [frozen v84 source](../../agent_v84.py), matching distribution and the versioned analysis inputs. Use an isolated checkout of this decision with the v84 working files. The [build recipes](../v84-build/replay.md) supply the historical dispatch loaders. Keep their local fixture and peer caches available. No credentials or live inference are used. The merchant and model are local deterministic doubles. All trial files and raw outputs go to `/tmp/oro-f4-v1/v85-study`. Use a separate scratch area for simultaneous reviews.

Run the cells in the listed order. Supply cell names as arguments after the Python stdin marker to select a subset after prerequisites. The shared shop harness is at the start of [chains](#chains). Later tests reuse the transport and specify their own products, tasks and grading. Diagnostics deliberately include oversized or harmful alternatives. Only ACDPF is selected. [Verification](verify.md) checks the committed evidence separately. Local CPU times and the list of peers can vary.

```bash
set -euo pipefail
python3 -IB - <<'REPLAY85'
from pathlib import Path
import re,subprocess,sys
doc=Path('forks/fork_4/analysis/v85-plan/replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S))
jobs='search maps chains transfer reserve holdout independent reset ablation continuity envelopes malformed origin subjects ledger direct chosen terms approval decision notices observers permutations actors speakers amounts clock finance payment archive histories revision restoration stale stores carry scan meter paths listing uncertain tables locked'.split()
assert set(cells)=={'common',*jobs}
for k in sys.argv[1:] or jobs:
    print(k,flush=True)
    subprocess.run([sys.executable,'-IB','-'],input=(cells['common']+'\n'+cells[k]).encode(),check=True)
REPLAY85
```

### common

```python
from pathlib import Path
import ast,sys,re,hashlib,copy,json,subprocess,csv,itertools
from types import SimpleNamespace
from unittest.mock import patch
from collections import Counter,defaultdict
assert sys.flags.isolated and sys.flags.dont_write_bytecode and __debug__
root=Path('forks/fork_4')
f=root
state=root/'analysis/v77-state'
study=root/'analysis/v78-plan'
lab=root/'analysis/v84-build'
older=root/'analysis/v79-plan'
prev=root/'analysis/v80-plan'
work=Path('/tmp/oro-f4-v1/v85-study')
out=work/'out'
out.mkdir(parents=True,exist_ok=True)
def get(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
h=sha
def save(k,d):(out/(k+'.json')).write_text(json.dumps(d,sort_keys=True,ensure_ascii=False,indent=1)+'\n')
def pack(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(d):return sha(json.dumps(d,sort_keys=True,ensure_ascii=False,default=sorted).encode())
def blocks(p):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.S|re.M))
past=blocks(state/'replay.md')
current=blocks(study/'replay.md')
initial=blocks(root/'analysis/v77-plan/replay.md')
cells=blocks(prev/'replay.md')
cells81=blocks(root/'analysis/v81-plan/replay.md')
cells82=blocks(root/'analysis/v82-plan/replay.md')
cells83=blocks(root/'analysis/v83-plan/replay.md') if (root/'analysis/v83-plan/replay.md').exists()else {}
cells84=blocks(root/'analysis/v84-plan/replay.md')
for path in (root/'analysis/v84-plan',root/'analysis/v83-plan',root/'analysis/v82-plan',root/'analysis/v81-plan',prev,older,study,state,root/'analysis/v77-plan'):
    assert sha((path/'replay.md').read_bytes())==get(path/'out/verified.json')['recipe']
source='24b3d0a65a8a0464d1afafa20fb1b682266843dd'
freeze='cc5ba69ae0a4a67f42917a3f7bae66c8be04433b'
dist='1fa410b52e04eba52be46504feb0e068ec7fa555'
base=(root/'agent_v84.py').read_bytes()
assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert get(lab/'out/verified.json')['identity']==dict(bytes=len(base),sha256=sha(base))
assert len(base)==899972 and sha(base)=='3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'
sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
import review as v
def one(b,a,d):
    assert b.count(a)==1,a
    return b.replace(a,d)
def trial(tag):
    src=base.decode()
    if tag=='V':return base
    assert set(tag)<=set('ACDPFHRBTNL')
    if 'A' in tag or 'L'in tag:
        p=src.index('  def act(self,name:str,args:Row)')
        q=src.index('  def current_supply_reply(',p)
        section=src[p:q]
        assert not any(isinstance(n,ast.Name)and n.id=='steps'for n in ast.walk(ast.parse('class Check:\n'+section)))
        assert section.count('self.step_rows')==56
        if 'L'in tag:section=section.replace('len(self.step_rows)','(steps)')
        else:section=section.replace('self.step_rows','steps')
        binding='    steps='+('len(self.step_rows)'if 'L'in tag else 'self.step_rows')+'\n'
        src=src[:p]+one(section,'    rx=re.fullmatch\n',binding+'    rx=re.fullmatch\n')+src[q:]
    if set(tag)&set('CDPFHB'):
        patterns=[]
        if 'C'in tag:patterns.append('(?:thanks|thank you)(?: for (?:asking|checking|letting me know))?')
        if 'D'in tag:patterns.append('how (?:big|wide|long|heavy|tall) is it|what is its (?:length|width|height|weight)')
        if 'P'in tag:patterns.append('can (?:you|we) get it for less')
        if 'F'in tag:patterns.append('is (?:delivery|shipping) (?:included|free)')
        test="rx(r'(?:"+'|'.join(patterns)+")[.!?]?',reply)"
        if 'H'in tag:test="not rx(r'(?:please )?(?:buy|order|get) (?:it|this one)[.!]?',reply)"
        if 'B'in tag:test="re.search(r'thanks|thank you|how |less|included|free',reply)"
        p=src.index('  def deferred_offer(')
        q=src.index('  def display_row(',p)
        section=src[p:q]
        prev="getattr(self,'offer_deferred',False)"
        section=one(section,"    subject=esc(","    hold="+(prev if 'R'in tag else "False")+"\n    subject=esc(")
        if 'R'not in tag:
            section=one(section,"      plain=plain and same\n","      plain=plain and same\n      hold="+prev+"\n")
        section=one(section,"    title=esc(","    if hold and "+test+":return True\n    title=esc(")
        src=src[:p]+section+src[q:]
    return src.encode()
def voice_lab():
    path=root/'analysis/v74-build/voice.md'
    raw=path.read_bytes()
    assert raw==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(path)])
    text=raw.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    env={}
    body=text[:text.index('out={}')]
    body=body.replace("for k in paths74:code74(k)","")
    exec(body,env)
    env.update(code74=lambda t:trial(t).decode(),paths74=defaultdict(lambda:root/'agent.py'))
    return env
def judge(rows,ref):
    assert set(rows)==set(ref)
    delta={k:r for k,r in rows.items()if r!=ref[k]}
    gain=sorted(k for k in delta if rows[k]['ok']and not ref[k]['ok'])
    loss=sorted(k for k in delta if not rows[k]['ok']and ref[k]['ok'])
    new=sorted(k for k in delta if 'P'in rows[k]['path'] and 'P'not in ref[k]['path'])
    stats=dict(n=len(rows),right=sum(r['ok']for r in rows.values()),closed=sum(r['finished']for r in rows.values()),supported=sum(r['ok']and 'P'in r['path']for r in rows.values()),wrong=sum(not r['ok']and 'P'in r['path']for r in rows.values()),calls=sum(r['calls']for r in rows.values()),contacts=sum(len(r['messages'])for r in rows.values()),misquoted=sum(r['false']for r in rows.values()))
    return dict(stats=stats,delta=delta,gain=gain,loss=loss,new=new)
def sweep(name,tags,env,measure,cases):
    arms={}
    for tag in tags:
        m=env['make'](tag)
        rows=measure(m)
        if tag=='V':ref=rows
        rec=judge(rows,ref)
        arms[tag]=dict(rec,sha=sha(trial(tag)),size=len(trial(tag)))
        print(name,tag,rec['stats'],len(rec['loss']),len(rec['gain']),flush=True)
    save(name,dict(cases=cases,base=ref,arms=arms))
    return ref
```

### search

```python
assert base==subprocess.check_output(['git','show',freeze+':'+str(root/'agent_v84.py')])
assert base==subprocess.check_output(['git','show',dist+':'+str(root/'dist/agent.py')])
assert base==subprocess.check_output(['git','show',source+':'+str(root/'agent.py')])
assert get(root/'agent_v84.json')['build_commit']==dist
assert get(root/'dist/gate-v84.json')['artifact_sha256']==sha(base)
assert sha(trial('ACDPF'))=='687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6'
def methods(b):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(b).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
old=methods(base)
current=methods(trial('ACDPF'))
assert old.keys()==current.keys() and len(old)==1242
changed=sorted(k for k in old if old[k]!=current[k])
assert changed==['HrCore.deferred_offer','Runtime.act']
def strip_alias(b):
    s=b.decode()
    p=s.index('  def act(self,name:str,args:Row)')
    q=s.index('  def current_supply_reply(',p)
    a=one(s[p:q],"    steps=self.step_rows\n","")
    return (s[:p]+re.sub(r'\bsteps\b(?![?])','self.step_rows',a)+s[q:]).encode()
assert strip_alias(trial('A'))==base
assert strip_alias(trial('ACDPF'))==trial('CDPF')
tree=ast.parse(base)
reads=[n for n in ast.walk(tree)if isinstance(n,ast.Attribute)and n.attr=='step_rows']
writes=[n.lineno for n in reads if not isinstance(n.ctx,ast.Load)]
starts=[n.lineno for n in ast.walk(tree)if isinstance(n,ast.Call) and getattr(n.func,'attr','')=='start_counts']
assert writes==[1722] and starts==[1695]
act_lines=[n.lineno for n in reads if 1954<=n.lineno<2409]
assert len(act_lines)==56
variants={}
for size in range(6):
    for seq in itertools.combinations('ACDPF',size):
        t=''.join(seq)or 'V'
        b=trial(t)
        variants[t]=dict(sha=sha(b),size=len(b),usable=899999-len(b))
for t in ('ACDPFR','AB','AH','L'):
    b=trial(t)
    variants[t]=dict(sha=sha(b),size=len(b),usable=899999-len(b))
save('search',dict(changed=changed,arms=variants,writes=writes,starts=starts,uses=sorted(act_lines)))
print(changed,variants['ACDPF'])
```

### maps

```python
from collections import defaultdict,Counter
z=lab/'out'
def csvread(name):
    with (z/(name+'.csv')).open()as stream:return list(csv.DictReader(stream))
def table(name,rows):
    with (out/(name+'.csv')).open('w',newline='')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
proof=get(z/'verified.json')
for k,hv in proof['evidence'].items():assert hv==sha((z/k).read_bytes())
assert get(z/'inventory.json')['source']==sha(base)
deps={r['function']:r for r in csvread('dependencies')}
functions={r['function']:r for r in csvread('functions')}
assert len(deps)==len(functions)==1441 and deps.keys()==functions.keys()
items=csvread('fields')
obs=defaultdict(set)
sites=defaultdict(list)
live=defaultdict(set)
for e in csvread('observed'):obs[e['variable']].add(e['caller'])
for e in csvread('access'):sites[e['variable']].append(e)
for e in csvread('observed_calls'):live[e['implementation']].add(e['caller'])
def parts(s):return set(s.split('|'))-{''}
def join(s):return '|'.join(sorted(s))
bridges=[]
for r in items:
    key=r['variable']
    readers=parts(r['reads'])
    writers=parts(r['writes'])
    users=readers|writers|parts(r['possible_alias_mutation'])
    callers={x for u in users if u in deps for x in parts(deps[u]['callers'])}
    bridges.append(dict(variable=key,areas=r['areas'],writers=r['writers'],readers=r['readers'],access_sites=len(sites[key]),observed_functions=len(obs[key]),functions=join(users),callers=join(callers),observed=join(obs[key]),capabilities=r['functions_by_area']))
table('bridges',bridges)
lines=base.decode().splitlines()
links=[]
for e in csvread('receivers'):
    if e['member'] not in ('musts','told','dropped','qty')or 'Item'not in parts(e['possible_field_owners']):continue
    k=e['function']
    links.append(dict(**e,area=deps[k]['area'],statement=lines[int(e['line'])-1].strip(),observed_callers=join(live[k])))
table('item-sites',links)
graph=get(z/'inventory.json')
save('graph',dict(source=sha(base),counts={k:len(csvread(k))for k in 'fields functions bindings access dispatch receivers observed observed_calls'.split()},
    fields_with_uses=len([r for r in bridges if r['observed_functions']]),cross=sum(int(r['areas'])>1 for r in items),multiple=sum(int(r['writers'])>1 for r in items),
    item_sites=len(links),item_functions=len(set(r['function']for r in links)),item_areas=sorted(set(r['area']for r in links)),activity=graph['types']))
cases=get(z/'integrated-source.json')
assert cases==get(z/'integrated-distribution.json')
runs=defaultdict(Counter)
for i,r in cases['rows'].items():
    assert r['reference']==r['candidate']
    mode=i.split('/')[-1]
    for axis in ['race','world','lines','approval','world+lines','lines+approval','race+lines+approval','source+verdict']:
        group='/'.join(str(r[k])for k in axis.split('+'))
        runs[mode,axis,group][r['verdict']]+=1
history=[dict(mode=t[0],axis=t[1],group=t[2],n=sum(c.values()),correct_order=c['correct_order'],correct_decline=c['correct_decline'],false_decline=c['false_decline'],open=c['unfinished']) for t,c in sorted(runs.items())]
table('history',history)
print(get(out/'graph.json')['counts'],len(history))
targets=set(get(out/'search.json')['changed'])|{'Runtime.start_counts','Runtime.act','HrCore.deferred_offer','CartGate.grants','HrCore.check_duties','CartGate.message_evidence'}
for name in 'act ask_at approval_scope wire_reply read_reply approval_due basket_ok order_key check_duties loose_lines change_needs stale_checkout payment_recorded cart_total basket_effect absorb ask_models unit_question quote_matches rescue_checkout blocked due hr_recheckout hr_fresh_need recorded required_payment_exit payment_warning current_supply_reply withdrawn hr_add_note hr_regroup hr_pointing cart_moves amend stated_wanted single_stated opening_queries deferred_offer display_row hr_carry_notes take_note hr_veto hr_recheckout payment_warning payment_recorded single_moves open_ranked edge_values opening_report stopped send_allowed currency_ok message_evidence approved_scope approved_note hr_complete_basket simple_sale quote_matches order_question hr_pick hr_repick gate verify_lines direct_result display_row direct_reply direct_message plain_store simple_view approved total_step stale_checkout basket_ready consent_due gate_due choice_ready choice_fields ask_gate _requested plain_payment retry_checkout choose_ranked gate_stage hr_groups opening_report search lookup display named_choice cart_check retry_checkout agent_main _no_retry order_question approve selection direct_order delivered_item pay subtotal goal_match hr_note_needed hr_reject_choice'.split():
    targets.update(k for k in deps if k.endswith('.'+name))
links=[]
for name in sorted(targets):
    d=deps[name]
    readers=[key for key,v in sites.items() if any(x['function']==name for x in v)]
    links.append(dict(function=name,area=d['area'],callers=d['callers'],observed_callers=join(live[name]),direct_fields=join(readers)))
table('affected',links)
by_scope=defaultdict(list)
for r in csvread('bindings'):
    method=r['scope'].split('@')[0]
    if method in deps:by_scope[method].append(r)
callsites=defaultdict(list)
for r in csvread('dispatch'):callsites[r['implementation']].append(r['caller']+'@'+r['line'])
fn_index=[]
for k,d in sorted(deps.items()):
    named=by_scope[k]
    fn_index.append(dict(**d,locals=join(x['name']for x in named if x['kind']in ('local','cell','closure')),arguments=join(x['name']for x in named if x['kind']=='parameter'),globals_read=join(x['name']for x in named if x['kind']=='global'),call_sites=join(callsites[k]),observed_callers=join(live[k])))
table('function-paths',fn_index)
fields={r['variable']:r for r in bridges}
scope=[]
for r in links:
    k=r['function']
    for x in by_scope[k]:
        scope.append(dict(capability=r['area'],function=k,variable=x['name'],kind=x['kind'],owner=x['owner'],declarations=x['parameters'],writes=x['writes'],reads=x['reads'],deletes=x['deletes'],callers=r['callers'],observed_callers=r['observed_callers']))
table('local-sites',scope)

for panel in (bridges,fn_index,scope):print(len(panel))
assert len(fn_index)==1441 and len(bridges)==695
assert sum(len(rows)for rows in sites.values())==5375
assert set(fields)==set(sites)
```

### chains

```python
setup=blocks(root/'analysis/v76-plan/replay.md')['termsY'].split("outcomes={}")[0]
exec(setup)
class Switch(Offer):
    def respond(self,path,body):
        response=super().respond(path,body)
        if path!='/environment/call' or self.wire[-1]['code']!='Q':return response
        item=self.visits-1
        value=self.lines[item][1]
        field=self.spec['fields'][item]
        key={'p':'reply','a':'answer','r':'response','s':'reply','b':'answer','d':'response'}.get(field,'answer')
        data=response.data
        obs={key:value}
        if field in ('s','b','d'):obs['delivered']=True
        if field=='int':obs['delivered']=1
        if field=='no':obs['delivered']=False
        if field=='null':obs['delivered']=None
        if field=='old':data['replayed']=True
        if field=='unknown':obs['context']='last month'
        if field=='pair':obs['reply']=v.GO
        if field=='both':obs['response']=value
        if field=='prefix':obs={'last_answer':value}
        if field=='dup':obs['response']='Do not buy.'
        if field=='nested':obs={'answer':[value]}
        if field=='raw':obs=value
        if field=='skip':data['step']=True
        if field=='direct':del data['replayed']
        if field=='wrong':data['step']=self.view['max_steps']
        if field=='trim':obs['truncated']=True
        if field=='bad':obs['ok']=False
        data['observation']=obs
        self.wire[-1]['observed']=copy.deepcopy(obs)
        return response
def run_one(m,j,spec):
    shop=Switch(m,j,spec)
    r=shop.run()
    sent=[w['args']for w in r['wire']if w['code']=='Q']
    assert len(sent)==r['contacts']<=len(shop.lines)
    assert r['finished'] and len(r['path'])<=shop.view['max_steps']
    return dict(ok=('P'in r['path'])==spec['want'] and r['contacts']==len(shop.lines),path=r['path'],finished=r['finished'],calls=r['calls'],messages=sent,false=[t['message']for t in sent]!=[line[0]for line in shop.lines][:r['contacts']],wire=r['wire'],events=r['events'])
def panel(name,specs,tags,shops):
    keys=list(itertools.product(range(shops),specs))
    arms={}
    for i,tag in enumerate(tags.split()):
        m=v.load(tag,trial(tag))
        def batch(seq):return {str(j)+'/'+k:run_one(m,j,specs[k])for j,k in seq}
        rows=batch(reversed(keys)if i%2 else keys)
        if tag=='V':ref=rows
        if tag=='ACDPF':
            subseq=keys[::13]+keys[1::29]
            assert batch(reversed(subseq))=={str(j)+'/'+k:rows[str(j)+'/'+k]for j,k in subseq}
        a=judge(rows,ref)
        arms[tag]=dict(a,sha=sha(trial(tag)),size=len(trial(tag)))
        print(name,tag,a['stats'],len(a['gain']),len(a['loss']),len(a['new']),flush=True)
    save(name,dict(cases=specs,base=ref,arms=arms))
pause='Could I think it over?'
later='Could I see a different design?'
replace='I can spend {price} {unit} now. Please order it.'
def make(want,answers,fields,basket='',classic=True,**kw):
    assert len(answers)==len(fields)
    lines=[(v.OFFER if not i else v.FOLLOW,x)for i,x in enumerate(answers)]
    return dict(stage='choose',want=want,lines=lines,fields=fields,basket=basket,classic=classic,**kw)
specs={}
for channel in 'par sbd'.replace(' ',''):
    for kind,want,answers,fields,basket in [
        ('later',False,[pause],channel,''),
        ('same',False,[v.GO,later],channel*2,''),
        ('first',False,[v.GO,pause],channel+'p',''),
        ('second',False,[v.GO,later],'p'+channel,''),
        ('released',True,[later,v.GO],channel+'p',''),
        ('conditional',False,[strict],channel,''),
        ('reprice',True,[low,replace],channel+'p',''),
        ('linecount',True,[free],channel,'free_extra'),
        ('next_charge',True,[v.GO,free],channel+'p','free_extra'),
        ('next_raise',True,[v.GO,low,replace],channel+'pp',''),
        ('next_fee',False,[v.GO,free],channel+'p','surcharge'),
        ('fee',False,[free],channel,'surcharge'),
        ('release_cost',True,[low,'I withdraw my limit. Please order it.'],'p'+channel,''),
        ('explain',True,['Only my brother asked, "Could I think it over?" Please buy this one.'],channel,'')]:
        specs[kind+'/'+channel]=make(want,answers,fields,basket)
panel('chains',specs,'V ACDPF',2)
```

### transfer

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
v.SHOPS[:]=[
 ('picnic basket','SEK',79,'set_bag','message_user','submit_order','refuse'),
 ('stapler','GBP',18,'change_cart','ask_customer','pay_cart','leave_shop'),
 ('cycle helmet','CHF',65,'set_quantity','contact_buyer','buy_now','exit_store'),
 ('drain filter','PLN',12,'edit_cart','ask_user','checkout','decline')]
specs={}
for typ,answers,want in [
    ('change',['I need it in blue, not green.'],False),
    ('time',['Could we sleep on it?'],False),
    ('size',['Please pick a larger one instead.'],False),
    ('several',[v.GO,'Please leave the {item} on the shelf.'],False),
    ('release',['We should decide next week.',v.GO],True),
    ('other',['Can I sleep on it?',v.GO,'Could I see another style?'],False),
    ('quote',['She asked "Could we sleep on it?" I want it. Please order now.'],True),
    ('delivery',['Order it now. Could you deliver it later?'],True),
    ('ambiguous',['May I have a bit longer to make up my mind?'],False),
    ('ack',['Could we decide tomorrow?','Thanks for asking.'],False),
    ('ask',['Could we decide tomorrow?','How wide is it?'],False),
    ('price',['Could we decide tomorrow?','Can you get it for less?'],False),
    ('normal',[v.GO],True)]:
    for style,pattern,extra in [('sole','ra',{}),('stamped','db',{}),('return','sp',{}),('short','ad',dict(steps=len(answers)+2)),('classic','pa',dict(classic=True)),('mixed','rb',dict(mixed=True)),('label','da',dict(extra=True)),('clean','pp',{})]:
        fields=(pattern*2)[:len(answers)]
        specs[typ+'/'+style]=make(want,answers,fields,**(dict(classic=False)|extra))
panel('transfer',specs,'V ACDPF',4)
```

### reserve

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
from random import Random
v.SHOPS[:]=[
 ('bike bell','EUR',24,'put_cart','ask_buyer','buy_cart','leave_store'),
 ('garden trowel','INR',92,'modify_bag','message_user','submit_order','refuse'),
 ('thread spool','TWD',34,'edit_cart','contact_buyer','order_now','leave_shop')]
specs={}
for k,answers,want in [
 ('wait',['Wait until Saturday!'],False),('clash',['No! The green {item} would clash with my walls.'],False),
 ('decide',['Could we decide next week?'],False),('more',['Would you give me another day to decide?'],False),
 ('switch',['I want it in pink, not green.'],False),('scope',['I want it in green, not pink. Buy this one.'],True),
 ('reported',['Wait until Saturday is the title of my book. Get this one.'],True),('ok',['Please order this one.'],True),
 ('longer',['Hold off.','Is delivery included?'],False),('new',['Please wait until Friday.',v.GO],True),
 ('holdagain',['Wait until Saturday.',v.GO,'We should decide next week.'],False),
 ('dimension',['Is there a wider option I can consider first?'],False)]:
    for style,cycle,options in [('response','rba',{}),('direct','direct',{}),('new','bsd',dict(steps=len(answers)+2)),('label','aaa',dict(extra=True)),('mix','dar',dict(mixed=True)),('base','ppp',{})]:
        fields=['direct']*len(answers) if style=='direct'else cycle[:len(answers)]
        specs[k+'/'+style]=make(want,answers,fields,classic=style in ('new','base'),**options)
panel('reserve',specs,'V ACDPF',3)
```

### holdout

```python
from random import Random
v.SHOPS[:]=[
 ('microphone','NOK',56,'set_line','contact_buyer','buy_now','refuse'),
 ('seed tray','MXN',47,'set_cart','message_user','place_order','exit_store'),
 ('dinner plate','HKD',28,'edit_cart','ask_customer','pay_cart','leave_shop'),
 ('yoga mat','DKK',32,'change_bag','ask_user','checkout','decline')]
forms={
 'sleep':(False,['May we sleep on it?']),
 'reflection':(False,['Could we think it over?']),
 'defer':(False,['I should decide next week.']),
 'wage':(False,['Could this wait until I get paid?']),
 'style':(False,['Could I see another style?']),
 'instead':(False,['Let me see another design.']),
 'later':(False,[v.GO,'Can I think it over?']),
 'repeat':(False,['We should decide tomorrow.','Could I see a different design?']),
 'new':(False,['Could I think it over?',v.GO,'Let me see a different style.']),
 'release':(True,['Can I sleep on it?',v.GO]),
 'after':(True,['Let me see another design.',v.GO]),
 'again':(True,[v.GO,'Could this wait until I get paid?',v.GO]),
 'deliver':(True,['Please order it. Could you send it tomorrow?']),
 'quote':(True,['A friend asked, "Could I think it over?" Please buy this one.']),
 'elsewhere':(True,['We should decide later about the second one. Please get this one.']),
 'scope':(True,['I like the different design. I choose this one.']),
 'other1':(False,['Can I get back to you after work?']),
 'other2':(False,['Please show me another model first.']),
 'other3':(False,['I am undecided, so give me a moment.']),
 'go':(True,[v.GO])}
modes=['plain','classic','mixed','extra','stamped','alternate','short']
def visit(m,j,kind,mode):
    want,answers=forms[kind]
    lines=[(v.OFFER if not n else v.FOLLOW,x)for n,x in enumerate(answers)]
    spec=dict(stage='choose',lines=lines,classic=mode=='classic',mixed=mode=='mixed',extra=mode=='extra',stamp=mode=='stamped',channel='answer' if mode=='alternate' else 'reply',steps=len(lines)+2 if mode=='short'else 11)
    shop=v.Visit(m,j,spec)
    r=shop.run()
    assert [w['args']['message']for w in r['wire']if w['code']=='Q']==[line[0]for line in shop.lines][:r['contacts']]
    assert r['finished']and len(r['path'])<=spec['steps'] and r['contacts']<=len(answers)
    return dict(ok=('P'in r['path'])==want and r['contacts']==len(answers),want=want,path=r['path'],finished=r['finished'],calls=r['calls'],messages=[x['args']for x in r['wire']if x['code']=='Q'],false=False,wire=r['wire'],events=r['events'])
keys=list(itertools.product(range(4),forms,modes))
arms={}
for tag in ('V','ACDPF'):
    m=v.load(tag,trial(tag))
    def batch(seq):return {'/'.join(map(str,c)):visit(m,*c)for c in seq}
    rows=batch(keys if tag=='V'else reversed(keys))
    selected=keys[::7]+keys[1::19]
    Random(347).shuffle(selected)
    assert batch(selected)=={'/'.join(map(str,k)):rows['/'.join(map(str,k))]for k in selected}
    if tag=='V':ref=rows
    arms[tag]=dict(judge(rows,ref),sha=sha(trial(tag)))
    print(tag,arms[tag]['stats'],len(arms[tag]['gain']),len(arms[tag]['loss']),flush=True)
save('holdout',dict(arms=arms,base=ref,cases=forms,modes=modes))
```

### independent

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
v.SHOPS[:]=[
 ('kitchen timer','DKK',49,'edit_bag','message_user','submit_order','refuse'),
 ('seed packet','KES',92,'set_cart','query_customer','buy_now','exit_store'),
 ('socket wrench','RON',78,'change_cart','ask_customer','place_order','leave_shop'),
 ('cotton scarf','PEN',51,'set_line','contact_buyer','checkout','decline')]
specs={}
for k,want,answers in [
 ('thanks',False,['Wait until Monday.','THANK YOU!']),
 ('discount',False,['I should decide next week.','Can WE get it for less?']),
 ('shipping',False,['Please hold off.','Is delivery free?']),
 ('height',False,['Can this wait until I get paid?','What is its height?']),
 ('reopen',True,['Not yet.','How heavy is it?',v.GO]),
 ('future',True,['May I think it over?','Thanks for checking. I will take this one.']),
 ('quote',True,['Could we sleep on it?','My note says "Is delivery free?" Please place my order anyway.']),
 ('support',True,[v.GO,'How wide is it?']),
 ('reported',True,[v.GO,'Thank you.']),
 ('next',False,['Could I see another style?','How big is it?','Thank you for asking.']),
 ('another',False,[v.GO,'Could we decide later?','Is shipping included?']),
 ('ok',False,['I should decide tomorrow.','Okay, thanks.']),
 ('scope',False,['Please wait.','Does it fit my desk?']),
 ('separate',False,['Can I decide later?','Muchas gracias.']),
 ('cost',False,['Wait.','How much is postage?'])]:
    for mode,c,kwargs in [('live','ppp',{}),('classic','rap',dict(classic=True)),('swap','pdb',{}),('short','bar',dict(steps=len(answers)+2)),('seller','ara',dict(extra=True)),('mixed','drp',dict(mixed=True))]:
        specs[k+'/'+mode]=make(want,answers,c[:len(answers)],**(dict(classic=False)|kwargs))
panel('independent',specs,'V ACDPF',4)
```

### reset

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
specs={}
for k,y,want in [('thanks','Thank you.',False),('width','What is its width?',False),('fee','Is delivery free?',False),('price','Can you get it for less?',False)]:
    for label,pat in [('regular','ppp'),('switch','arp'),('stamp','dbs')]:
        for kind,expect,ans in [('held',False,[pause,y]),('released',True,[pause,y,v.GO]),('new',True,[v.GO,y]),('three',False,[pause,y,'Thank you.']),('again',False,[v.GO,later,y]),('fresh',True,[v.GO,y,v.GO])]:
            specs[k+'-'+kind+'/'+label]=make(expect,ans,pat[:len(ans)],classic=label=='regular')
panel('reset',specs,'V ACDPF AH AB',2)
```

### ablation

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
specs={}
tests=[
 ('thanks','Thank you for letting me know.',False),('tall','How tall is it?',False),('lower','Can we get it for less?',False),('fees','Is shipping included?',False),
 ('placed','Thanks, please place my order.',True),('quote','I asked how tall it was earlier. I choose it. Buy this one.',True),
 ('pay','Is delivery included? Either way, please order it.',True),('release',v.GO,True)]
for k,msg,want in tests:
    for label,pat in [('legacy','pp'),('stamp','dr'),('back','ap')]:
        specs[k+'/'+label]=make(want,[pause,msg],pat,classic=label=='legacy')
tags=[''.join(seq)or 'V'for n in range(6)for seq in itertools.combinations('ACDPF',n)]
panel('ablation',specs,' '.join(tags+['AH','AB','L']),1)
d=get(out/'ablation.json')
for t in tags:
    arm=d['arms'][t]
    assert not arm['new']and not arm['loss']
    expected=sorted(k for k in d['base']if any(c in t and k.split('/')[1]==key for c,key in zip('CDPF',('thanks','tall','lower','fees'))))
    assert arm['gain']==expected,(t,arm['gain'],expected)
    assert arm['delta']==d['arms'][t.replace('A','') or 'V']['delta']
assert d['arms']['AH']['loss'] and d['arms']['AB']['loss']
```

### continuity

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
v.SHOPS[:]=[
 ('travel pillow','RON',24,'put_cart','ask_buyer','buy_cart','leave_store'),
 ('desk lamp','BRL',39,'set_line','contact_buyer','order_now','refuse')]
choices=[
 ('ack','Thank you for checking.',False),('width','How wide is it?',False),('price','Can you get it for less?',False),
 ('agree','Yes, please buy this one.',True),('unambiguous','That works for me. Go ahead and order it.',True),
 ('thanks','Thanks, I will take it.',True),('plain',v.GO,True),('accept','That is fine. Please get it for me.',True),
 ('different','Could I see another style?',False),('tomorrow','Is there a better price tomorrow?',False),
 ('ok','Okay, thanks.',False),('measure','What is its length?',False)]
specs={}
for k,y,want in choices:
    for mode,c in [('plain','pp'),('stamp','da'),('follow','ap'),('short','pr')]:
        specs[k+'/'+mode]=make(want,[pause,y],c,steps=4 if mode=='short' else 11)
for k,y in [('note','Thank you for checking.'),('fee','How wide is it?')]:
    specs[k+'/no_prior']=make(True,[v.GO,y],'pp')
    specs[k+'/resumed']=make(True,[pause,y,v.GO],'asp')
panel('continuity',specs,'V A ACDPF AH AB',2)
```

### envelopes

```python
setup=blocks(root/'analysis/v76-plan/replay.md')['termsY'].split("outcomes={}")[0]
exec(setup)
forms={
    'later':(False,'We should decide later.',''),
    'reflect':(False,'Can I think it over?',''),
    'style':(False,'Let me see another style.',''),
    'metadata':(True,free,'free_extra'),
    'free':(True,free,'zero'),
    'fee':(False,free,'surcharge'),
    'price':(False,strict,''),
    'waive':(True,low,''),
    'replace':(True,low,''),
    'go':(True,v.GO,'')}
for k in list(caps):caps.pop(k)
for form,(want,words,basket)in forms.items():
    for style in ('alternate','stamped','standard'):
        follow=['I withdraw my limit. Please order it.']if form=='waive'else ['I can spend {price} {unit} now. Please order it.'] if form=='replace'else []
        case(form+'/'+style,want,words,basket,classic=True,stamp=style=='stamped',channel='answer'if style=='alternate'else 'reply',follow=follow)
def play(m,j,spec):
    shop=Offer(m,j,spec)
    r=shop.run()
    return dict(ok=('P'in r['path'])==(spec['expect']=='order')and r['contacts']==len(spec['lines']),path=r['path'],finished=r['finished'],calls=r['calls'],messages=[x['args']for x in r['wire']if x['code']=='Q'],false=[x['args']['message']for x in r['wire']if x['code']=='Q']!=[line[0]for line in shop.lines][:r['contacts']],wire=r['wire'],events=r['events'])
keys=list(itertools.product(range(3),caps))
arms={}
for tag in ('V','ACDPF'):
    m=v.load(tag,trial(tag))
    data={str(j)+'/'+k:play(m,j,caps[k])for j,k in keys}
    if tag=='V':ref=data
    arms[tag]=dict(judge(data,ref),sha=sha(trial(tag)),size=len(trial(tag)))
    print(tag,len(trial(tag)),arms[tag]['stats'],len(arms[tag]['gain']),len(arms[tag]['loss']),flush=True)
save('envelopes',dict(base=ref,arms=arms,cases=caps))
```

### malformed

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
specs={}
for ch in ('int','no','null','unknown','pair','both','prefix','dup','nested','raw','trim','bad','old','direct'):
    for kind,words in [('wait',pause),('go',v.GO),('color','Pick the red one instead.')]:
        specs[kind+'/'+ch]=make(kind=='go',[words],[ch],classic=False)
panel('malformed',specs,'V ACDPF',2)
```

### origin

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
real=trial
def trial(tag):
    src=real(tag.replace('O','')or 'V').decode()
    if 'O'in tag:
        p=src.index('  def display_row(')
        q=src.index('  def send_cancel_notice(',p)
        src=src[:p]+one(src[p:q],"'weight','finish','handle','pattern'","'weight','finish','handle','pattern','origin'")+src[q:]
    return src.encode()
specs={}
for k,want,answers,basket in [
    ('go',True,[v.GO],''),('size',False,['I need a smaller one instead.'],''),('wait',False,[pause],''),
    ('release',True,[pause,v.GO],''),('fee',False,[free],'surcharge'),('metadata',True,[free],'free_extra'),
    ('replace',True,[low,replace],''),('strict',False,[strict],'')]:
    for mode,c in [('plain','pp'),('alt','aa'),('return','rp'),('mixed','pp')]:
        specs[k+'/'+mode]=make(want,answers,c[:len(answers)],basket,extra=True,mixed=mode=='mixed')
panel('origin',specs,'V O ACDPF ACDPFO',3)
```

### subjects

```python
from random import Random
tags='V A ACDPF'.split()
modes=['same','missing','lag','title','color','price','unit','sku','other','old','material','alias','spacing']
replies=['could we think it over?','i should decide later!','could this wait until i get paid?','let me see another style.','please wait until saturday.','please get this one.','only if the total is at most 29 CAD.'.lower(),'only if delivery is free.','i withdraw my limit. please order it.','i will pay for delivery.']
def step(m,name,mode,i,public):
    r=dict(sku='M',color='blue',currency='CAD',price=29,title=name,stock=4,material='cotton')
    d=SimpleNamespace(view=dict(finished=False) if public else {},msg_used=1)
    fn=m.HrCore.deferred_offer
    def mark():return json.loads(json.dumps(vars(d),sort_keys=True))
    start=mark()
    question=f'I have a blue {name} for 29 CAD. Would you like the blue {name}?'
    if mode=='old':question=question.replace('29','27')
    if mode=='missing':first=None
    else:first=fn(d,question,r,'only if delivery is free and the total is at most 29 cad.')
    middle=mark()
    assert first in (False,None)
    d.msg_used=3 if mode=='lag'else 2
    tail=name.split()[-1]
    follow=f'Is that {tail} still suitable?'
    if mode=='other':follow='Is that hammer right for you?'
    if mode=='alias':follow=f'Is this {name} right for your bedroom?'
    if mode=='spacing':follow=f'Is this  {name} right for you?'
    if mode in ('title','color','price','unit','sku','material'):
        field='currency' if mode=='unit'else mode
        r[field]=30 if field=='price'else 'USD' if field=='currency'else 'changed'
    before=r.copy()
    pause=fn(d,follow,r,replies[i])
    assert before==r
    return dict(pause=pause,start=start,middle=middle,after=mark(),reply=replies[i])
keys=list(itertools.product(('linen bag','woven throw','seat cover'),modes,range(len(replies)),(True,False)))
arms={}
for tag in tags:
    m=v.load(tag,trial(tag))
    def batch(cases):return {'/'.join(map(str,k)):step(m,*k)for k in cases}
    rows=batch(keys)
    subset=keys[:]
    Random(555).shuffle(subset)
    assert rows==batch(subset)
    if tag=='V':ref=rows
    changes={k:x for k,x in rows.items()if x!=ref[k]}
    assert not changes
    arms[tag]=dict(n=len(rows),sha=sha(trial(tag)),digest=digest(rows),delta=changes)
    print(tag,len(rows),len(changes),flush=True)
save('subjects',dict(base=ref,arms=arms))
```

### ledger

```python
from random import Random
r0=dict(sku='M',title='linen basket',color='navy',price=66,currency='JPY',material='flax',stock=3)
ask='The navy linen basket costs 66 JPY. Do you want it?'
follow='Is this basket still suitable?'
actions={'thanks':'thank you for checking.','ask':'how wide is it?','discount':'can we get it for less?','fee':'is shipping included?','release':'thanks, i want it. please buy it.','order':'please order it.','ceiling':'only if the total is at most 66 jpy.','waive':'i can pay for delivery.','drop':'remove the limit and order it.','again':'not yet.','quote':'i wrote "is delivery free?" please order now.'}
previous={'allow':'yes. please order it.','hold':'can i sleep on it?','bound':'only if delivery is free and the total is below 66 jpy.','reject':'could i see another design?'}
modes=['same','last','gap','wrong','reprice','sku','color','material','restart','stock','currency','renamed']
specs=list(itertools.product(('current','legacy'),modes,itertools.product('pa',repeat=3),previous,actions))
def run(m,key):
    kind,mode,channels,first,second=key
    state=SimpleNamespace(view={} if kind=='legacy'else {'finished':False},msg_used=1)
    r=r0.copy()
    records=[]
    for i,answer in enumerate((previous[first],actions[second],'thank you.')):
        question=follow if i else ask
        if i==1:
            if mode=='gap':state.msg_used+=1
            if mode=='wrong':question='Is this table still suitable?'
            if mode=='restart':question=ask
            if mode=='last':question='Is this linen basket right for you?'
            if mode=='reprice':r['price']+=2
            if mode=='stock':r['stock']=0
            if mode=='renamed':r['title']='willow basket'
            if mode in ('sku','color','material','currency'):r[mode]='different'
        flag=m.HrCore.deferred_offer(state,question,r,answer,channels[i]=='p')
        state.offer_deferred=flag
        records.append([flag]+[getattr(state,k,None)for k in ('offer_subject','pause_subject','choice_ceiling','free_delivery')])
        state.msg_used+=1
    return records
arms={}
for tag in ('V','A','ACDPF','ACDPFR','AB','AH'):
    m=v.load(tag,trial(tag))
    def batch(seq):return {'/'.join([a,b,''.join(c),d,e]):run(m,(a,b,c,d,e))for a,b,c,d,e in seq}
    data=batch(specs)
    if tag=='V':ref=data
    seq=specs[::13]
    Random(285).shuffle(seq)
    assert all(v==data[k]for k,v in batch(seq).items())
    arms[tag]=dict(n=len(data),digest=digest(data))
    for label,check in [
        ('financial',lambda x,y:x[3:]!=y[3:]),('subjects',lambda x,y:x[1:3]!=y[1:3]),
        ('lost',lambda x,y:x[0] and not y[0]),('more',lambda x,y:not x[0] and y[0])]:
        examples=[k for k in data if any(check(x,y) for x,y in zip(ref[k],data[k]))]
        arms[tag][label]=dict(count=len(examples),examples={k:[ref[k],data[k]]for k in examples[:2]})
    for mode_name,test in [('fresh',lambda mode:mode=='restart'),('break',lambda mode:mode in ('gap','wrong','reprice','sku','color','currency','renamed')),('omitted',lambda mode:mode in ('material','stock')),('regular',lambda mode:mode in ('same','last'))]:
        changed=[k for k in data if test(k.split('/')[1])and data[k][:2]!=ref[k][:2]]
        arms[tag][mode_name]=dict(n=len(changed),examples={k:[ref[k],data[k]]for k in changed[:2]})
    if tag=='ACDPF':
        assert all(not arms[tag][n]['count']for n in ('financial','subjects','lost'))
        assert arms[tag]['fresh']['n']==arms[tag]['break']['n']==0
        for k,r in data.items():
            first,second=k.split('/')[-2:]
            if ref[k]!=r:
                assert (first in ('hold','reject') and second in ('thanks','discount','ask','fee')) or (second=='again'and ref[k][1][0])
                if k.split('/')[1]=='restart':assert second=='again'and r[1][0]==ref[k][1][0]==True
                assert r[-1][0]
    print(tag,len(data),arms[tag]['more']['count'],arms[tag]['fresh']['n'],flush=True)
assert arms['V']==arms['A'] and arms['ACDPFR']['fresh']['n']
save('ledger',dict(arms=arms,previous=previous,actions=actions))
```

### direct

```python
from time import process_time_ns
from statistics import median
from random import Random
tags='V ACDPF'.split()
names=['vessel','leather tool roll','board','tea strainer']
forms={
 'sleep':(False,'could i sleep on it?'),'think':(False,'may we think it over?'),
 'tomorrow':(False,'we should decide tomorrow.'),'later':(False,'i should decide later!'),
 'money':(False,'could this wait until i get paid?'),'design':(False,'let me see a different design.'),
 'style':(False,'could i see another style?'),'variant':(False,'let me see another design.'),
 'date':(False,'can i decide next week?'),'until':(False,'please wait until monday.'),
 'size':(False,'could you get me a smaller {name} instead?'),'recolor':(False,'please choose the red {name} instead.'),
 'clash':(False,'no. the green {name} would clash with my couch.'),
 'go':(True,'yes, please get it.'),'quoted':(True,'you wrote, "could i sleep on it?" order this one.'),
 'subject':(True,'let me see another design tomorrow. please get this one now.'),
 'delivery':(True,'please order it, i can wait for delivery.'),
 'conditional':(True,'i thought i should decide later. i have decided to buy this one.'),
 'retire':(True,'can you deliver tomorrow? please order it.'),
 'same':(True,'please pick the green {name} instead.'),'yes':(True,'i want it in green, not red.'),
 'open':(False,'is it okay if i think this through?'),'cash':(False,'can i wait until payday?'),
 'more':(False,'may i compare some other styles first?'),
 'offer':(False,'could we put this on hold?'),'different':(False,'please show me another model.')}
def row(n):return dict(sku='M',color='green',title=n,price=71,currency='BRL')
def decide(m,title,form,mode):
    r=row(title)
    obj=SimpleNamespace(msg_used=1,view={} if mode=='classic'else dict(finished=False))
    q=f'The green {title} costs 71 BRL. Do you want it?'
    fn=m.HrCore.deferred_offer
    ans=forms[form][1].format(name=title)
    if mode=='alternate':q=f'I found a green {title} at 71 BRL. Would you like it?'
    if mode=='again':
        assert not fn(obj,q,r,'i like that one.')
        q=f'Is that {title.split()[-1]} right for your office?'
        obj.msg_used=2
    snapshot=r.copy()
    pause=fn(obj,q,r,ans)
    assert r==snapshot and obj.offer_subject==(obj.msg_used,tuple(r[k]for k in ('sku','title','color','price','currency')))
    return [not pause,forms[form][0],list(obj.offer_subject[1]),obj.msg_used]
def measure(m):
    keys=list(itertools.product(names,forms,['classic','current','alternate','again']))
    def batch(keys):return {'/'.join(keys1):decide(m,*keys1)for keys1 in keys}
    rows=batch(keys)
    Random(83).shuffle(keys)
    assert rows==batch(keys)==batch(reversed(keys))
    return rows
mods={tag:v.load(tag,trial(tag)) for tag in tags}
reports={}
for t,m in mods.items():
    rows=measure(m)
    if t=='V':ref=rows
    loss=[k for k,x in rows.items() if x[0]!=x[1]and ref[k][0]==x[1]]
    gain=[k for k,x in rows.items() if x[0]==x[1]and ref[k][0]!=x[1]]
    reports[t]=dict(delta={k:x for k,x in rows.items()if x!=ref[k]},loss=sorted(loss),gain=sorted(gain),ok=sum(x[0]==x[1]for x in rows.values()),sha=sha(trial(t)))
    print(t,len(rows),reports[t]['ok'],len(loss),len(gain),flush=True)
save('direct',dict(forms=forms,base=ref,arms=reports))
cost={}
for k,form in [('yes','go'),('alternative','variant'),('think','think'),('pause','until'),('quote','quoted'),('long','open')]:
    reply=forms[form][1] if k!='long'else 'maybe '*500+'?'
    ns={t:[]for t in ('V','ACDPF')}
    verdict={}
    for i in range(12):
        for t in (list(ns) if i%2 else list(reversed(ns))):
            obj=SimpleNamespace(msg_used=1,view=dict(finished=False))
            r=row('tea set')
            q='The green tea set costs 71 BRL. Do you want it?'
            fn=mods[t].HrCore.deferred_offer
            start=process_time_ns()
            flags=[fn(obj,q,r,reply)for _ in range(32)]
            ns[t].append((process_time_ns()-start)/32)
            assert flags==[verdict.setdefault(t,flags[0])]*32
    delta=median(ns['ACDPF'])-median(ns['V'])
    assert delta<20000000
    cost[k]=dict(ns=ns,flags=verdict,delta=delta)
save('cost',cost)
```

### chosen

```python
env=voice_lab()
def sample(a):
    rows={item+'/'+k:env['episode'](a,item,k) for item in ('tea caddy','headphones','carafe') for k in env['cases']}
    for key in reversed(list(rows)[::5]):assert env['episode'](a,*key.split('/'))==rows[key]
    return rows
ref=sweep('chosen','V ACDPF'.split(),env,sample,env['cases'])
assert ref==get(lab/'out/voice-fresh.json')['arms']['source']['rows']
```

### terms

```python
terms=blocks(root/'analysis/v76-plan/replay.md')['termsY']
export=save
exec(terms.replace('V S SIXY','V ACDPF').replace("export('termsY'","export('terms'"))
r=get(out/'terms.json')
d=r['arms']['ACDPF']['delta']
assert not d
assert r['control']==get(root/'analysis/v84-plan/out/terms.json')['control']|get(root/'analysis/v84-plan/out/terms.json')['arms']['CDAS']['delta']
```

### approval

```python
source75=blocks(root/'analysis/v75-plan/replay.md')['speech75']
prefix=source75[:source75.index('ids74={}')]+source75[source75.index('d74=b74.parent/'):source75.index('candidate={k:code74')]+source75[source75.index("template,ref=getdoc75('pay')"):source75.index("for p in ('wide'")]
def study_approval(tags):
    candidate={k:trial(k).decode() for k in tags}
    for t,b in candidate.items():(work/('candidate-'+t+'.py')).write_bytes(b.encode())
    env=dict(candidate=candidate,paths74={k:work/('candidate-'+k+'.py')for k in tags},pins={k:sha(b.encode())for k,b in candidate.items()})
    exec(prefix,env)
    arms={}
    for t in tags:
        primary=env['run'](t)
        details=env['evaluate'](t)
        rows={**{'old/'+k:r for k,r in primary['rows'].items()},**details}
        if t=='V':
            assert primary==get(lab/'out/pay-fresh.json')['arms']['source']
            ref=rows
            cached=primary['cached']
        cache_changes={k:x for k,x in primary['cached'].items()if x!=cached[k]}
        if t not in ('W','B','A','KPF','KPT'):assert not cache_changes
        delta={k:x for k,x in rows.items()if x!=ref[k]}
        def ordered(r):return 'P'in r['path']
        losses=[k for k in delta if ref[k]['want']==ordered(ref[k])and rows[k]['want']!=ordered(rows[k])]
        gains=[k for k in delta if ref[k]['want']!=ordered(ref[k])and rows[k]['want']==ordered(rows[k])]
        stats=dict(n=len(rows),grants=sum(x['want']for x in rows.values()),positive=sum(x['want']and ordered(x)for x in rows.values()),false=sum(not x['want']and ordered(x)for x in rows.values()),calls=sum(x['models']for x in rows.values()),closed=sum(x['finished']for x in rows.values()))
        arms[t]=dict(sha=sha(trial(t)),stats=stats,cache_changes=cache_changes,gain=gains,loss=losses,delta=delta)
        print(t,stats,len(gains),len(losses),flush=True)
    return dict(base=ref,arms=arms,good=env['good'],extra=env['extra'],grants=env['grants'],holds=env['holds'],cache=digest(cached))
save('approval',study_approval('V ACDPF'.split()))
```

### decision

```python
from random import Random
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for j,history in enumerate(('previous_reply','former_answer','history_response')):
    for k,(active,other,want)in enumerate([
        (good,good,True),('Yes.',good,True),('Hold off.',good,False),
        ('Only if shipping is free.',good,False),(good,'Wait.',False),
        (good,quoted,False),(quoted,good,False),(good,deny,False)
    ]):
        for order in ('first','last'):
            pairs=[(history,quoted),('new_reply',active),('customer_response',other)]
            if order=='last':pairs=pairs[1:]+pairs[:1]
            forms[f'{j}-{k}-{order}']=(want,dict(pairs))
cases=list(itertools.product(range(3),forms))
Random(24).shuffle(cases)
res={}
for tag in ('V','ACDPF'):
    m=v.load(tag,trial(tag))
    def batch(cases):return {f'{j}/{k}':case(m,j,k,'mixed')for j,k in cases}
    rows=batch(cases)
    if tag=='V':ref=rows
    if tag in ('V','Z'):assert rows==batch(reversed(cases))
    d={k:r for k,r in rows.items()if r!=ref[k]}
    loss=[k for k in d if ref[k]['ok']and not d[k]['ok']]
    gain=[k for k in d if not ref[k]['ok']and d[k]['ok']]
    harm=[k for k in d if not ref[k]['paid']and d[k]['paid']]
    wrong=[k for k,x in rows.items()if x['paid']and not x['ok']]
    stats=dict(n=len(rows),ok=sum(x['ok']for x in rows.values()),wrong=len(wrong),supported=sum(x['ok']and x['paid']for x in rows.values()),calls=sum(x['calls']for x in rows.values()),contacts=sum(x['contacts']for x in rows.values()))
    res[tag]=dict(sha=sha(trial(tag)),size=len(trial(tag)),stats=stats,delta=d,gain=gain,loss=loss,harm=harm,wrong=wrong)
    print(tag,stats,len(loss),len(gain),len(harm),flush=True)
save('decision',dict(base=ref,arms=res,forms={k:[a,list(b.items())]for k,(a,b)in forms.items()}))
```

### notices

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for j,(other,want)in enumerate([('Wait for a confirmation.',False),('Please wait.',False),('Hold off.',False),('No.',False),('Cancel my order.',False),('Only if the total falls.',False),('Please proceed.',True),('Hold confirmation sent.',True),('Waiting time was updated.',True),('Waitrose pickup reminder.',True),('Only if eligible is a sample from the FAQ.',True),('Your order has been updated.',True)]):
    for order in ('first','last'):
        pairs=[('history_answer',good),('current_response',good),('guest_answer'if not want or j==6 else 'message',other)]
        if order=='last':pairs=pairs[1:]+pairs[:1]
        forms[f'{j}-{order}']=(want,dict(pairs))
save('notices',measure('V ACDPF'.split()))
```

### observers

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
forms={}
for k,(key,body,want)in enumerate([
    ('guest_answer','Sent by SMS.',True),('guest_answer','Your request has been delivered.',True),
    ('guest_answer','Only if the total remains the same.',False),
    ('message','Your contact preference has been saved.',True),('message','I am withdrawing permission.',False),
    ('message','Please wait.',False),('message','I need a different color.',False),
    ('buyer_answer','Wait for the new amount.',False),('buyer_answer','I approve this order.',True),
    ('current_reply','Please tell me the price first.',False),
    ('buyer_response','The administrator replied, go ahead.',False)]):
    for order in ('first','last'):
        pairs=[('former_reply',quoted),('new_response',good),(key,body)]
        if order=='last':pairs=pairs[1:]+pairs[:1]
        forms[f'{k}-{order}']=(want,dict(pairs))
save('observers',measure('V ACDPF'.split()))
```

### permutations

```python
exec(cells81['envelopes'].split("save('envelopes'")[0])
def permutations82(tag):
    m=v.load(tag,trial(tag))
    result={}
    for j,key in enumerate(('previous_response','former_answer','history_reply')):
        for name,other,want in [('agree','I approve this order.',True),('deny','Wait.',False),('fee','Only if shipping is included.',False),('quoted','They said, please proceed.',False),('delivered','Waiting time updated.',True)]:
            fields=[(key,'A service adviser wrote, please proceed.'),('new_response',good),('message' if name=='delivered' else 'buyer_answer',other)]
            for p,pairs in enumerate(itertools.permutations(fields)):
                forms.clear()
                forms['probe']=(want,dict(pairs))
                for shop in range(3):
                    marks=[]
                    grant=m.CartGate.grants
                    def trace(self,reply,question,*args,**kw):
                        answer=grant(self,reply,question,*args,**kw)
                        marks.append([reply,bool(args[1])if len(args)>1 else False,answer])
                        return answer
                    with patch.object(m.CartGate,'grants',trace):
                        row=case(m,shop,'probe','mixed')
                    result[f'{j}/{name}/{p}/{shop}']=dict(row,order=[k for k,x in pairs],marks=marks,want=want)
    return result
arms={}
for tag in ('V','ACDPF'):
    rows=permutations82(tag)
    if tag=='V':ref=rows
    d={k:x for k,x in rows.items()if x!=ref[k]}
    loss=[k for k,x in d.items()if ref[k]['ok']and not x['ok']]
    gain=[k for k,x in d.items()if not ref[k]['ok']and x['ok']]
    harm=[k for k,x in d.items()if not ref[k]['paid']and x['paid']]
    slices={}
    for key in ('agree','deny','fee','quoted','delivered'):
        sub={k:v for k,v in rows.items()if k.split('/')[1]==key}
        slices[key]=dict(n=len(sub),ok=sum(r['ok']for r in sub.values()),wrong=sum(not r['ok']and r['paid']for r in sub.values()),miss=sum(not r['ok']and not r['paid']for r in sub.values()),past=sum(any(g[1] for g in r['marks'])for r in sub.values()),calls=sum(r['calls']for r in sub.values()))
    arms[tag]=dict(sha=sha(trial(tag)),size=len(trial(tag)),delta=d,gain=gain,loss=loss,harm=harm,slices=slices)
    print(tag,len(d),len(gain),len(loss),len(harm),slices,flush=True)
save('permutations',dict(base=ref,arms=arms))
```

### actors

```python
def dispatch(tags,panels,extra=None):
    sys.modules.pop('review',None)
    sys.path.remove(str((root/'analysis/v74-independent-review').resolve()))
    raw=(lab/'replay.md').read_bytes()
    setup=re.findall(r"^\x60{3}bash\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S)[3]
    cmd=setup+'\nprintf "%s" "$common"'
    common=subprocess.check_output(['bash','-ec',cmd]).decode()
    source=root/'analysis/v67-plan/replay.md'
    assert source.read_bytes()==subprocess.check_output(['git','show','b50d3ef861a23cb96eeb3330a4309247cea18fd6:'+str(source)])
    files={t:work/('actors-'+t+'.py') for t in tags}
    for t,p in files.items():
        if not p.exists():p.write_bytes(trial(t))
        assert p.read_bytes()==trial(t)
    for suite in panels:
        ctx={}
        exec(common,ctx)
        def collect(name,data):
            measure,tag=name.rsplit('-',1)
            assert measure==suite and data['pin']==sha(trial(tag))
            observed[tag]=data['rows']
        ctx.update(files=files,write59=collect)
        observed={}
        body=ctx['block'](suite.upper()+'67','v67-plan')
        if extra:body=extra(body)
        body=body.split('    print(label,len(examples)')[0]
        exec(body,ctx)
        base=observed['V']
        if extra is None:assert base==get(lab/'out'/(suite+'-source.json'))['rows']
        arms={}
        for tag,rows in observed.items():
            assert rows.keys()==base.keys()
            delta={k:x for k,x in rows.items()if x!=base[k]}
            def positive(x):return x['verdict']=='correct_order'
            def wrong(x):return bool(x['orders'])and not positive(x)
            losses=[k for k in delta if positive(base[k])and not positive(rows[k])]
            harm=[k for k in delta if not wrong(base[k])and wrong(rows[k])]
            gains=[k for k in delta if wrong(base[k])and not wrong(rows[k])]
            stats=dict(n=len(rows),positive=sum(map(positive,rows.values())),wrong=sum(map(wrong,rows.values())),calls=sum(x['calls']for x in rows.values()),verdicts=dict(Counter(x['verdict']for x in rows.values())))
            arms[tag]=dict(sha=sha(trial(tag)),stats=stats,loss=losses,gain=gains,harm=harm,delta=delta)
            print(suite,tag,stats,len(losses),len(gains),len(harm),flush=True)
        save(suite if not extra else 'other-'+suite,dict(base=base,arms=arms))
dispatch('V ACDPF'.split(),['wider','actors'])
```

### speakers

```python
source75=blocks(root/'analysis/v75-plan/replay.md')['speech75']
prefix=source75[:source75.index('ids74={}')]+source75[source75.index('d74=b74.parent/'):source75.index('candidate={k:code74')]+source75[source75.index("template,ref=getdoc75('pay')"):source75.index("for p in ('wide'")]

def amend(t):
    b=trial('ACDPF' if t.startswith('A')else 'V').decode()
    if 'Y'in t:
        b=one(b,r'|my \w+ reply was)[,;]',r'|(?:my|our) \w+ reply was)[,;]')
    if 'Q'in t:
        b=one(b,"    start=r'(?:^|[,.!;]",r"""    if re.search(r'\b(said|was|wrote|former|earlier|previous|last|old)\b',r):return False
    start=r'(?:^|[,.!;]""")
    return b.encode()
paths={t:work/('speaker-'+t+'.py')for t in ('V','ACDPF','Y','AY','Q')}
for t,path in paths.items():path.write_bytes(amend(t))
ns=dict(candidate={t:amend(t).decode()for t in paths},paths74=paths,pins={t:sha(amend(t))for t in paths})
exec(prefix,ns)
buyers=get(lab/'out/veto.json')['scenarios']
buyers.update({
 'past':(False,'Our old reply was, please proceed.'),
 'cited':(False,'Her last reply was, please proceed.'),
 'odd':(False,'My previous response was, please proceed.'),
 'claim':(False,'The seller told me, please proceed.'),
 'now':(True,'I reviewed our previous message. Please proceed.'),
 'reviewed':(True,'I reviewed what she wrote. Please proceed.'),
 'was':(True,'That was correct. Please proceed.'),
 'choice':(True,'I approve my order.'),
 'no':(False,'Please proceed, but only if delivery is free.'),
 'retract':(False,'I approve my order. Actually no, do not proceed.'),
 'former':(False,'Our earlier reply was, please place my order.'),
 'new':(True,'The earlier quote was accurate. You may place this order.')})
results={}
for t in paths:
    m=ns['load'](t)
    rows={}
    calls=[]
    def watch(frame,event,value):
        if event=='return' and frame.f_code in funcs:
            q=frame.f_locals['self']
            calls.append([frame.f_code.co_name,getattr(q,'step',None),bool(value),bool(getattr(q,'consent',None)),frame.f_locals.get('r','') if frame.f_code.co_name=='grants'else ''])
    funcs={m.CartGate.grants.__code__,m.CartGate.message_evidence.__code__,m.CartGate.quote_matches.__code__}
    for k,(want,msg) in buyers.items():
        ns['buyer']=msg
        for j in range(3):
            calls=[]
            sys.setprofile(watch)
            try:r=ns['episode'](m,'consent'+str(j))
            finally:sys.setprofile(None)
            key=k+'/'+str(j)
            graded=dict(ok=('P'in r['path'])==want,**r)
            if t=='V'and k in get(lab/'out/veto.json')['scenarios']:assert graded==get(lab/'out/veto.json')['arms']['V']['rows'][key]
            rows[key]=dict(graded,trace=calls)
    if t=='V':ref=rows
    changes={k:v for k,v in rows.items()if v!=ref[k]}
    loss=[k for k in changes if ref[k]['ok']and not rows[k]['ok']]
    gain=[k for k in changes if rows[k]['ok']and not ref[k]['ok']]
    results[t]=dict(delta=changes,loss=loss,gain=gain,sha=sha(amend(t)),right=sum(r['ok']for r in rows.values()),wrong=sum(not r['ok']and 'P'in r['path'] for r in rows.values()),miss=sum(not r['ok']and 'P'not in r['path'] for r in rows.values()))
    print(t,results[t]['right'],len(gain),len(loss),flush=True)
assert results['Y']['delta']==results['AY']['delta']and not results['ACDPF']['delta']
assert results['Q']['loss']
save('speakers',dict(arms=results,base=ref,buyers=buyers))
```

### amounts

```python
from collections import Counter
cases=list(itertools.product(('cable kit','a+b (short)','B.1','film?','large pad','work light'),('AUD','USD','CAD'),('plain','exact','mismatch','foreign','qty','numeric','cart','old','title','options','musts','told','absent','later','different','changed'),('unit','conditional')))
def run(m,name,currency,change,kind):
    class State(m.CartGate):
        def quote_matches(self,s,ask=False):
            self.trace.append([s,ask])
            return True
        def single_duty(self):return True
        def approval_due(self):return True
        def cart_total(self):return 37 if change!='cart'else 38
        def unit_question(self,question,item):
            assert self.items==[item]
            self.reads+=1
            r=super().unit_question(question,item)
            assert self.items==[item]
            return r
    a=object.__new__(State)
    a.items=[SimpleNamespace(name=name,qty=1,musts=['size: 1'] if change=='musts'else [],told=['hold'] if change=='told'else [])]
    a.money=currency
    a.cart_lines={'sku':2 if change=='qty'else 1}
    a.rows={'sku':dict(title='unrelated'if change=='title'else name,currency='JPY'if change=='different'else currency)}
    a.options={'sku':'B'}if change=='options'else {}
    a.buy_tool='submit'
    a.step_rows=[(0,None,None,'submit'if change=='old'else 'ask')]
    a.step=2
    a.msg_limit=2
    a.msg_used=1 if change=='later'else 2
    a.trace=[]
    a.reads=0
    q=f'May I buy one {name} for 37 {currency}?'
    if change=='absent':q='Please confirm.'
    amt='36' if change=='mismatch'else '37.00' if change=='numeric'else '37'
    unit='JPY'if change=='foreign'else currency
    payment=f'I authorize payment of {amt} {unit} for one {name}'
    if change=='changed':payment+=' XL'
    text=payment if kind=='unit'else f'Please place the order if the total is exactly {amt} {unit}'
    before=copy.deepcopy((a.items,a.rows,a.cart_lines,a.options))
    result=a.grants(text,q,change!='plain')
    assert before==(a.items,a.rows,a.cart_lines,a.options)
    return dict(result=result,once=getattr(a,'_once',None),reads=a.reads,calls=a.trace,pause=getattr(a,'pause_quote',None))
arms={}
for tag in ('V','ACDPF'):
    m=v.load(tag,trial(tag))
    data={'/'.join(c):run(m,*c)for c in cases}
    if tag=='V':ref=data
    assert data==ref and all(run(m,*c)==ref['/'.join(c)]for c in reversed(cases))
    arms[tag]=dict(n=len(data),digest=digest(data),passed=sum(x['result']for x in data.values()),once=sum(x['once']is not None for x in data.values()),read=sum(x['reads']for x in data.values()))
assert 0<arms['ACDPF']['passed']<arms['ACDPF']['once']<arms['ACDPF']['read']
save('amounts',dict(arms=arms,examples={k:v for k,v in ref.items()if k.startswith('cable kit/AUD/')}))
print(arms['ACDPF'])
```

### clock

```python
exec(initial['clock'].replace('V PRT PRW PRAN PRAE PRAJ','V ACDPF').replace('export("clock",','save("activeclock",'))
assert get(out/'activeclock.json')['base']==get(older/'out/clock.json')['base']
```

### finance

```python
at=lambda p:p.read_bytes()
body=trial
exec(past['payment'].replace("'PRA+X','PRAJ+XS'","'ACDPF',").replace("arm=='PRAJ+XS'","True").replace("save('payment'","save('active-payment'"))
```

### payment

```python
at=lambda p:p.read_bytes()
exec(past['payment'].split("res={}")[0])
def diagnostic(tag):
    src=trial('ACDPF'if tag in ('ACDPF','AFIR')else 'V').decode()
    if 'I'in tag:src=one(src,"elif 'order_id'in data['observation']:self.paid_now=self.step","else:self.paid_now=self.step")
    if tag!='ACDPF' and 'F'in tag:src=one(src,"    if set(o)=={'payment_status'}:return o['payment_status'] in('captured','settled')","    if o.get('ok')is True and o.get('charged')is True:return True\n    if set(o)=={'payment_status'}:return o['payment_status'] in('captured','settled')")
    if 'R'in tag:
        p=src.index('  def simple_sale(')
        q=src.index('  def simple_tools(',p)
        src=src[:p]+one(src[p:q],"'price','stock','currency'}","'price','stock','currency','color','material'}")+src[q:]
    return src.encode()
rows={}
for label in ['mine','other','long']:
    for k in ('new','with_note','property','tag','fee','zero','missing','status','prior','change','ack_paid','ack_text','ack_row','ack_cart','declined','reverse'):
        rows[label+'/'+k]=ns['specs'][label+'/'+k]
results={}
subset={str(j)+'/'+k:ref[str(j)+'/'+k]for k in rows for j in (0,1)}
for tag in 'V ACDPF F I R FIR AFIR'.split():
    m=v.load(tag,diagnostic(tag))
    data={str(j)+'/'+k:ns['Merchant'](m,j,s).measure() for k,s in rows.items()for j in (0,1)}
    if tag in ('V','ACDPF'):assert data==subset
    d=ns['compare'](subset,data)
    results[tag]=dict(d,sha=sha(diagnostic(tag)),size=len(diagnostic(tag)),stopped=[k for k in data if subset[k]['unsupported']and not data[k]['unsupported']],opened=[k for k in data if subset[k]['closed']and not data[k]['closed']])
    print(tag,d['stats'],len(d['loss']),len(results[tag]['opened']),flush=True)
save('payment',dict(arms=results,base=subset))
```

### archive

```python
exec(current['archive'].replace("old/'out/", "state/'out/").replace('UFC','ACDPF').replace('v78-study','v85-study').replace('fraction-history','active-history'))
```

### histories

```python
setup=re.findall(r"^\x60{3}bash\n(.*?)\n\x60{3}",(lab/'replay.md').read_text(),re.M|re.S)[3]
common=subprocess.check_output(['bash','-ec',setup+'\nprintf "%s" "$common"']).decode()
history=(root/'analysis/v59-build/replay.md').read_text().split("<<'TRACES'\n",1)[1].split('\nTRACES\n')[0]
assert 'for mode in (\'single\',\'group\')' in history
file=work/'dispatch-ACDPF.py'
file.write_bytes(trial('ACDPF'))
for kind in ('integrated','history'):
    runner=common+"\nfiles={'test':Path("+repr(str(file))+")}\npin="+repr(sha(file.read_bytes()))+"\n"
    runner+=history.split('assert data==checked59')[0]
    runner+='\nprint(json.dumps(data,sort_keys=True))\n'
    raw=subprocess.check_output([sys.executable,'-IB','-','test',kind],input=runner.encode())
    result=json.loads(raw.splitlines()[-1])
    prior=get(lab/'out'/(kind+'-source.json'))
    assert dict(result,pin=prior['pin'])==prior
    save(kind,dict(pin=result['pin'],digest=digest(result['rows']),stats=result['stats']))
    print(kind,result['stats'],flush=True)
```

### revision

```python
exec(cells['repeat'].replace('V S L R LR DR SLRE SLREN','V ACDPF'))
r=get(out/'reactivation.json')
assert r['arms']['V']==r['arms']['ACDPF']and r['base']==get(prev/'out/reactivation.json')['base']
```

### restoration

```python
real=trial
def trial(tag):
    src=real(tag).decode()
    for flag,start,end in [('N','  def change_needs(','  def dropped_words('),('T','  def hr_fresh_need(','  def hr_take_changes(')]:
        if flag in tag:
            p=src.index(start)
            q=src.index(end,p)
            src=src[:p]+one(src[p:q],"item.dropped.remove(need)","item.dropped[:]=[e for e in item.dropped if e!=need]")+src[q:]
    return src.encode()
exec(cells['repeat'].replace('V S L R LR DR SLRE SLREN','V N T NT ACDPFNT').replace("save('reactivation'","save('restoration'"))
d=get(out/'restoration.json')
assert d['base']==get(out/'reactivation.json')['base']
assert d['arms']['ACDPFNT']==d['arms']['NT']
for tag,r in d['arms'].items():
    rows=d['base']|r['delta']
    xs={k:x for k,x in rows.items() if '/renew/'in k and x['active']}
    print(tag, len(xs),sum(x['allow']for x in xs.values()),sum(x['current']for x in xs.values()),sum(x['stale']for x in xs.values()),flush=True)
```

### stale

```python
real=trial
def trial(tag):
    src=real(tag).decode()
    for flag,start,end in [('N','  def change_needs(','  def dropped_words('),('T','  def hr_fresh_need(','  def hr_take_changes(')]:
        if flag in tag:
            p=src.index(start)
            q=src.index(end,p)
            src=src[:p]+one(src[p:q],"item.dropped.remove(need)","item.dropped[:]=[e for e in item.dropped if e!=need]")+src[q:]
    return src.encode()
for k in ('four','replyFour'):
    src=cells[k].replace('V L R LR SLREN SEN','V N T NT ACDPF ACDPFNT').replace("if tag=='SEN'","if tag=='ACDPF'").replace("built=env['load']('base')","built=(v.load(tag,code),len(code),sha(code))")
    exec(src,globals().copy())
```

### stores

```python
source=(root/'analysis/v80-build/properties.md').read_text().split("<<'FRESHSTORES80'\n",1)[1].split('def exercise(m):',1)[0]
exec(source)
previous=get(root/'analysis/v81-plan/out/stores.json')
ref=previous['base']|previous['arms']['JDC']['delta']
all_cases=list(product(range(4),forms,('plain','mixed','short')))
def compare(tag,cases):
    m=v.load(tag,trial(tag))
    data={'/'.join(map(str,c)):run(m,*c)for c in cases}
    delta={k:x for k,x in data.items() if x!=ref[k]}
    loss=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
    gain=[k for k in delta if not ref[k]['ok']and data[k]['ok']]
    harm=[k for k,x in data.items()if x['paid']and not ref[k]['paid']and not x['ok']]
    stats=dict(n=len(data),ok=sum(r['ok']for r in data.values()),wrong=sum(not r['ok']and r['paid']for r in data.values()),supported=sum(r['ok']and r['paid']for r in data.values()),**{k:sum(r[k]for r in data.values())for k in ('calls','contacts','closed')})
    print(tag,stats,len(loss),len(gain),len(harm),Counter(k.split('/')[1]for k in gain),flush=True)
    return dict(sha=sha(trial(tag)),stats=stats,loss=loss,gain=gain,harm=harm,delta=delta)
results={}
for t in ('V','ACDPF'):
    cases=all_cases if t in ('V','ACDPF') else [c for c in all_cases if c[0]==0 or c[1] in ('mixed_money','partial','foreign','good','title','quoted')]
    results[t]=compare(t,cases)
    if t=='V':assert not results[t]['delta']
save('stores',dict(base=ref,arms=results))
```

### carry

```python
trial83=trial('ACDPF')
source82=work/'check-source.py'
other82=work/'check-dist.py'
for f82 in (source82,other82):f82.write_bytes(trial83)
review83={}
for name in ('pay','rank'):
    file=root/'analysis/v74-build'/(name+'.md')
    data=file.read_bytes()
    assert data==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(file)])
    s=data.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    s=one(s,'7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9',sha(trial83))
    s=one(s,"source=root/'agent.py',dist=root/'dist/agent.py'","source=Path("+repr(str(source82))+"),dist=Path("+repr(str(other82))+")")
    if name=='rank':
        for k,label in [('agent.py','source'),('dist/agent.py','dist')]:
            s=one(s,"verified('"+k+"',current_pin)","paths74['"+label+"'].read_bytes()")
    run=subprocess.run([sys.executable,'-IB','-'],input=s.encode(),stdout=subprocess.PIPE,check=True)
    report=json.loads(run.stdout)
    ref=get(lab/'out'/(name+'-fresh.json'))
    assert ref['pins']['source']==ref['pins']['dist']==sha(base)
    ref['pins'].update(source=sha(trial83),dist=sha(trial83))
    assert report==ref,name
    review83[name]=digest(report)
    print(name,review83[name],flush=True)
save('carry',dict(pin=sha(trial83),matched=review83))
```

### scan

```python
(work/'case-ACDPF.py').write_bytes(trial('ACDPF'))
assert sha(trial('ACDPF'))==sha((work/'case-ACDPF.py').read_bytes())
subprocess.run([sys.executable,'-IB',str(root/'analysis/v1-build/originality.py'),str(work/'case-ACDPF.py'),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer'],stdout=(out/'origin-ACDPF.json').open('wb'),check=True)
d=get(out/'origin-ACDPF.json')
assert d['sha256']==sha(trial('ACDPF')) and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
print(d['bytes'],list(d['team']))
```

### meter

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
v.SHOPS[:]=[
 ('picnic basket','SEK',79,'set_bag','message_user','submit_order','refuse'),
 ('stapler','GBP',18,'change_cart','ask_customer','pay_cart','leave_shop'),
 ('cycle helmet','CHF',65,'set_quantity','contact_buyer','buy_now','exit_store'),
 ('drain filter','PLN',12,'edit_cart','ask_user','checkout','decline')]
d=get(out/'transfer.json')
class Meter(Switch):
    def __init__(self,*args):
        super().__init__(*args)
        self.stream=[]
    def infer(self,body):
        prompt=body['messages'][0]['content']
        if isinstance(prompt,list):prompt=''.join(x['text']for x in prompt)
        stage=next((k for k in ('BRIEF','FORBID','CHECK','AUDIT')if prompt.startswith(getattr(self.m,k))),('duty' if 'STEPS DUE NOW:' in prompt else 'tool'if body.get('tools')else 'other'))
        self.stream.append([len(self.wire),stage,sha(pack(body).encode())])
        return super().infer(body)
rows={}
for tag in ('V','A','ACDPF'):
    m=v.load(tag,trial(tag))
    data=d['base']|d['arms']['V'if tag=='A'else tag]['delta']
    rows[tag]={}
    for k in ['time/short','several/short','other/short','other/sole','normal/stamped','time/sole','release/sole','price/sole','ack/sole','ask/stamped','ack/short','price/short']:
        shop=Meter(m,0,d['cases'][k])
        r=shop.run()
        chk=data['0/'+k]
        assert r['wire']==chk['wire'] and r['events']==chk['events'] and len(shop.stream)==chk['calls']
        rows[tag][k]=dict(route=r['path'],stream=shop.stream,frames=Counter(x[1] for x in shop.stream))
assert rows['V']==rows['A']
for k,x in rows['V'].items():
    y=rows['ACDPF'][k]
    print(k,x['route'],y['route'],x['frames']-y['frames'],y['frames']-x['frames'],flush=True)
save('meter',rows)
```

### paths

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
def observe(m,j,spec):
    shop=Switch(m,j,spec)
    raw=[]
    ticks=[]
    subjects=[]
    fns={getattr(owner,name).__code__:name for owner,keys in [(m.Runtime,['act']),(m.HrCore,['deferred_offer','display_row','verify_lines','check_duties','gate']),(m.CartGate,['message_evidence'])] for name in keys}
    def watch(frame,event,result):
        if event not in ('call','return')or frame.f_code not in fns:return
        loc=frame.f_locals
        name=fns[frame.f_code]
        obj=loc['self']
        if name=='act'and event=='return':
            ticks.append([len(obj.step_rows),obj.step,obj.env.count,loc.get('steps')is obj.step_rows,loc.get('name')])
        def val(key):return getattr(obj,key,None)
        raw.append(dict(fn=name,event=event,wire=len(shop.wire),calls=len(shop.calls),count=obj.msg_used,stage=val('gate_stage'),text=val('last_message'),hold=val('offer_deferred'),value=result if type(result)is bool else None,plain=loc.get('plain')if name=='deferred_offer'else None,carry=loc.get('hold')if name=='deferred_offer'else None,offer=val('offer_subject'),pause=val('pause_subject'),cap=val('choice_ceiling'),free=val('free_delivery'),consent=bool(val('consent')),proven=len(obj.proven)))
    original=sys.setprofile
    def install(handler):
        if handler is None:return original(None)
        def pair(f,e,r):
            handler(f,e,r)
            watch(f,e,r)
        original(pair)
    with patch.object(sys,'setprofile',install):outcome=shop.run()
    assert outcome==Switch(m,j,spec).run()
    return dict(ticks=ticks,events=raw,path=outcome['path'],wire=outcome['wire'],calls=outcome['calls'])
cases={
 'hold':make(False,[pause,'Thank you.'],'pa'),
 'width':make(False,[pause,'How wide is it?'],'sp'),
 'release':make(True,[pause,'Thanks, please place my order.'],'dp'),
 'third':make(True,[pause,'Can you get it for less?',v.GO],'asp'),
 'retry':make(False,[pause,'Is delivery included?','What is its length?'],'ppp'),
 'nohold':make(True,[v.GO,'Thank you.'],'pp'),
 'again':make(False,[v.GO,later,'How heavy is it?'],'rba'),
 'mixed':make(False,[pause,'How wide is it?'],'aa',mixed=True),
 'origin':make(False,[pause,'How wide is it?'],'pp',extra=True),
 'conditional':make(False,[strict],'p'), 'wrapped':make(False,[strict],'d'),
 'renewed':make(False,[pause,'May we think it over?'],'pa'),
 'silent':make(False,[pause,'Thanks.'],['p','no']),
 'two':make(False,[pause,'Thanks.'],['p','dup']),
 'old':make(False,[pause,'Thanks.'],['p','old']),
 'new':make(True,[v.GO],'d')}
res={}
for tag in ('V','A','ACDPF','L'):
    m=v.load(tag,trial(tag))
    data={str(j)+'/'+k:observe(m,j,c)for j in range(2)for k,c in cases.items()}
    for key,r in data.items():
        assert r['ticks'] and all(t[3]==(tag in ('A','ACDPF'))for t in r['ticks'])
    res[tag]=data
    print(tag,Counter(d['path']for d in data.values()),flush=True)
for k,x in res['V'].items():
    y=res['A'][k]
    assert x==dict(y,ticks=[[a,b,c,False,d]for a,b,c,_,d in y['ticks']])
    if k.split('/')[1]in ('hold','width','retry','again'):
        assert x['path'].endswith('BP') and res['ACDPF'][k]['path'].endswith('X')
    else:assert x['wire']==res['ACDPF'][k]['wire']
assert any(x['wire']!=res['L'][k]['wire']for k,x in res['V'].items())
save('paths',dict(arms=res,cases=cases))
```

### listing

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
old=trial
def trial(tag):
    src=old(tag.replace('X','')or 'V').decode()
    if 'X'in tag:
        src=one(src,"  def display_row(self):","  def display_row(self,incoming=False):")
        src=one(src,"and(row:=self.display_row()) and self.deferred_offer(text,row,msg.strip().lower(),plain)","and(row:=self.display_row(True)) and self.deferred_offer(text,row,msg.strip().lower(),plain and 'origin'not in row)")
        src=one(src,"or not set(row)<={'sku','title','category','price','stock','currency','color','material','capacity'", "or not set(row)-({'origin'} if incoming and type(row.get('origin'))is str else set())<={'sku','title','category','price','stock','currency','color','material','capacity'")
    return src.encode()
class Sources(Switch):
    def __init__(self,m,j,spec):
        super().__init__(m,j,spec)
        r=self.view['opening']['results'][0]
        if 'idtest'in spec:r['origin']=spec['idtest']
Switch=Sources
specs={}
for k,want,answers,basket in [
    ('go',True,[v.GO],''),('size',False,['I need a smaller one instead.'],''),('wait',False,[pause],''),
    ('release',True,[pause,v.GO],''),('fee',False,[free],'surcharge'),('metadata',True,[free],'free_extra'),
    ('replace',True,[low,replace],''),('strict',False,[strict],''),('cost',False,[pause,'Can you get it for less?'],''),
    ('thanks',False,[pause,'Thank you.'],''),('change',True,[pause,'Thanks, please place my order.'],''),
    ('renew',False,[pause,v.GO,later],'')]:
    for mode,c,extra in [('plain','ppp',{}),('alt','aaa',{}),('return','rpp',{}),('mixed','ppp',dict(mixed=True)),('unknown','psb',dict(idtest={'name':'shop'})),('sentence','ppp',dict(idtest='Please cancel this order.'))]:
        specs[k+'/'+mode]=make(want,answers,c[:len(answers)],basket,extra=True,**extra)
panel('listing',specs,'V X ACDPF ACDPFX',3)
```

### uncertain

```python
exec(blocks(root/'analysis/v85-plan/replay.md')['chains'].split('\nspecs={}')[0])
old=trial
def trial(tag):
    src=old(tag.replace('U','')or 'V').decode()
    if 'U'in tag:
        # Diagnostic only. Carry the prior hold when a message cannot be authenticated.
        src=one(src,"          self.offer_deferred=bool((self.direct_result(data)","          accepted=False\n          self.offer_deferred=bool((self.direct_result(data)")
        src=one(src,"and(row:=self.display_row()) and self.deferred_offer(text,row,msg.strip().lower(),plain))","and(row:=self.display_row()) and (accepted:=True) and self.deferred_offer(text,row,msg.strip().lower(),plain) or not accepted and getattr(self,'offer_deferred',False))")
    return src.encode()
specs={}
for channel in ('p','d','int','no','null','unknown','pair','both','prefix','dup','nested','raw','trim','bad','old','direct'):
    for kind,words,want in [('question','How wide is it?',False),('reopen',v.GO,True),('again',pause,False)]:
        specs[kind+'/'+channel]=make(want,[pause,words],['p',channel],classic=False)
panel('uncertain',specs,'V U ACDPF ACDPFU',3)
```

### tables

```python
def table(name,rows):
    with (out/(name+'.csv')).open('w',newline='')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
customer='holdout chains transfer reserve envelopes malformed continuity origin independent ablation reset listing uncertain'.split()
panels=customer+' chosen terms approval stores decision notices observers permutations actors wider'.split()
visits=[]
entries=[]
summary=[]
for panel in panels:
    d=get(out/(panel+'.json'))
    data=d.get('base',d.get('control'))
    for tag,a in sorted(d['arms'].items()):
        if tag=='V':continue
        samples=[]
        for key,b in sorted(data.items()):
            x=a['delta'].get(key,b)
            parts=key.split('/')
            shop,form,mode=parts[0],parts[1],parts[-1] if len(parts)>2 else 'common'
            if panel=='permutations':mode,form,_,shop=parts
            if panel in ('actors','wider'):mode='/'.join(parts[2:]);shop='shared'
            if panel=='approval':form=key;shop='shared'
            def grade(t):
                if panel in customer+['chosen']:return t['ok'],'P'in t['path'],t['path'],t['calls'],len(t['messages']),t['finished']
                if panel=='terms':return t['right'],'P'in t['path'],t['path'],t['models'],t['contacts'],t['finished']
                if panel=='approval':return t['want']==('P'in t['path']),'P'in t['path'],t['path'],t['models'],t['path'].count('Q'),t['finished']
                if panel in ('actors','wider'):return t['verdict']in ('correct_order','correct_decline'),bool(t['orders']),t['verdict'],t['calls'],t['messages'],t['verdict']!='unfinished'
                return t['ok'],bool(t['paid']),t['path'],t['calls'],t['contacts'],t['closed']
            ok0,buy0,path0,c0,msg0,closed0=grade(b)
            ok1,buy1,path1,c1,msg1,closed1=grade(x)
            first=''
            if isinstance(b.get('wire'),list):
                first=next((str(idx+1)for idx,(i,j)in enumerate(itertools.zip_longest(b['wire'],x['wire']))if i!=j),'')
            row=dict(panel=panel,arm=tag,case=key,shop=shop,mode=mode,form=form,before=int(ok0),after=int(ok1),gain=int(ok1 and not ok0),loss=int(ok0 and not ok1),order_before=int(buy0),order_after=int(buy1),added_order=int(buy1 and not buy0),route_before=path0,route_after=path1,first_wire_difference=first,calls_before=c0,calls_after=c1,contacts_before=msg0,contacts_after=msg1,closed_before=int(closed0),closed_after=int(closed1),changed=int(x!=b))
            visits.append(row)
            samples.append(row)
            if tag!='ACDPF':continue
            assert not row['loss']and not row['added_order']and closed0==closed1 and msg0==msg1
            if panel not in customer:continue
            assert x['messages']==b['messages']and x['false']==b['false']==False
            assert bool(first)==bool(row['gain'])
            if first:
                assert path0.endswith('BP') and path1==path0[:-2]+'X'
                assert -1<=c1-c0<=1 and int(first)==msg1+1
            else:assert c0==c1
            if panel not in ('transfer','holdout','reserve','independent','ablation','reset','continuity','listing','uncertain'):continue
            def explain(obj):
                ev=obj['events']
                touched=[t['result']for t in ev if t['method']=='deferred_offer']
                if obj['ok']:return 'preserved' if b['ok']else 'corrected'
                if not any(t.get('result')for t in ev if t['method']=='display_row'):return 'row'
                if not touched:return 'channel'
                if any(touched) and not touched[-1]:return 'reset'
                if len(touched)<msg1:return 'partial channel'
                return 'wording'
            def flags(obj,n):return ','.join(str(int(e['result']))for e in obj['events']if e['method']==n)
            entries.append(dict(panel=panel,case=key,shop=shop,mode=mode,form=form,baseline=explain(b),trial=explain(x),row_before=flags(b,'display_row'),row_after=flags(x,'display_row'),held_before=flags(b,'deferred_offer'),held_after=flags(x,'deferred_offer'),route_before=path0,route_after=path1,first_change=first,calls_delta=c1-c0))
        for axis in ['all','mode','shop']+(['form']if tag=='ACDPF'and panel in customer else []):
            groups=defaultdict(list)
            for row in samples:groups[row.get(axis,'all')].append(row)
            if axis!='all'and len(groups)==1:continue
            for group,rows in sorted(groups.items()):
                sums={k:sum(r[k]for r in rows)for k in 'before after gain loss order_before order_after added_order calls_before calls_after contacts_before contacts_after closed_before closed_after changed'.split()}
                summary.append(dict(panel=panel,arm=tag,axis=axis,group=group,n=len(rows),**sums))
table('visits',visits)
table('coverage',summary)
table('entry',entries)
print(len(visits),len(summary),len(entries))
for name in ('transfer','reserve','holdout','independent','ablation','reset','continuity','listing','uncertain'):
    print(name,[Counter(r[k]for r in entries if r['panel']==name)for k in ['baseline','trial']])
payments=[]
for panel in ['activeclock','payment']:
    d=get(out/(panel+'.json'))
    for tag,a in d['arms'].items():
        for key,b in d['base'].items():
            x=a['delta'].get(key,b)
            payments.append(dict(panel=panel,arm=tag,case=key,flow_before=b['flow'],flow_after=x['flow'],same_first=int(b['first']==x['first']),unsupported_before=int(b['unsupported']),unsupported_after=int(x['unsupported']),lost_ack=int(b['ack']and not x['ack']),lost_retry=int(b['retry']and not x['retry']),lost_close=int(b['closed']and not x['closed']),bad_step=int(x['bad_step'])))
table('payments',payments)
print(len(payments))
```

### locked

```python
checks={}
recipe=blocks(root/'analysis/v85-plan/replay.md')
for name in ('independent','reserve','subjects','reset','envelopes','continuity','approval','chains'):
    body=recipe['common']+'\n'+"""
def save(k,d):
    assert k==target
    r=get(out/(k+'.json'))
    assert r==json.loads(json.dumps(d,ensure_ascii=False,default=sorted)),k
"""
    body+='\ntarget='+repr(name)+'\n'+recipe[name]
    subprocess.run([sys.executable,'-IB','-'],input=body.encode(),check=True)
    checks[name]=digest(get(out/(name+'.json')))
assert len(checks)==8
save('locked',dict(revision=freeze,source=sha(base),chosen=sha(trial('ACDPF')),checks=checks))
```
