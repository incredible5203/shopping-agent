# fork_4 v38 decision replay

At the recorded revision run the first two Bash blocks in one shell from private/oro to verify stored evidence. Use a disposable checkout, fresh scratch path and Python assertions for regeneration. Preserve the earlier studies, simulation fixtures and historical read-only evaluation inputs. Each label expands the ordered replacements in [trials.json](trials.json) against immutable v37. K uses token-aware whitespace removal. The scripts call only local fixtures. Check every exit code and investigate differences before any unchanged rerun. Retain the adverse results. This replay does not install, freeze or submit a version.
## Definitions

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v38-plan
mkdir -p "$plan/out"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='020dc4a2a7209a999ab64622217e58276df402bd'
v.PIN='4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46'
v.LAB=Path('/tmp/oro-f4-v1/v38-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v38-plan'
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
def bundled(k):return k.startswith(('chosen-matrix-','final-matrix-','legacy-'))
def save(k,data):
    dest=bundle_parts
    (dest/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def block(tag,d='v30-plan'):
    raw=(p.parent/d/'replay.md').read_text()
    return raw.split("<<'"+tag+"'\n",1)[1].split('\n'+tag+'\n',1)[0]
def body(n):
    raw=(p.parent/'v30-plan/replay.md').read_text()
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",raw,re.S)[n]
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v37.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent.py','dist/agent.py','agent_v37.py'))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def compact38(text):
    checked=Path('/tmp/oro-f4-v1/v38-plan/K.py')
    if text==base() and checked.exists() and (work/'out/capacity.json').exists():
        data=checked.read_bytes()
        if hashlib.sha256(data).hexdigest()==review('capacity')['versions']['K']['sha256']:return data.decode()
    return space38(text)
def space38(text):
    lines=text.splitlines(keepends=True)
    for token in reversed(list(v.c.tokens(text))):
        op=token.string
        if token.type!=v.c.t.OP or op not in ('+','-','*','/','//','%'):continue
        row,col=token.start
        line=lines[row-1]
        end=col+len(op)
        if col and line[col-1:end+1]==' '+op+' ' and line[:col-1].strip() and line[end+1:].strip():
            lines[row-1]=line[:col-1]+op+line[end+1:]
    return ''.join(lines)
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            if a=="K":s=compact38(s);continue
            for old,new in edits[a]:
                s=v.swap(s,old,new)
    return s
v.variant=variant
def chosen(name):return out('chosen-'+name)
@cache
def records32():return out('families','v32-plan')
def result(key):return records32()[key] if bundled(key) else out(key,'v32-plan')
def profile(label):return v.c.info(variant(label))
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,default=sorted).encode()).hexdigest()

import study29 as s
def prior32(name):return out(name,'v32-build')
def saved(key):return out(key,'v33-plan')
def keep(key,data):(work/'out'/(key+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def source32(key):
    if key.startswith('build-'):return prior32('fresh-'+key[6:])['source']['digest']
    return result('verified')['records'][key]['selected']

def physical33(name):return out(name,'v33-build')
def report(key):return out(key,'v34-plan')
def write_json(key,data):keep(key,data)
@cache
def currentref():return saved('verified')
def previous_digest(key):
    if key.startswith(('planned-','novel-')):
        return physical33(key.replace('novel-','fresh-',1))['source']['digest']
    return currentref()['records'][key]['selected']
from collections import defaultdict
import lzma,copy,csv,itertools,subprocess
from types import SimpleNamespace
def physical34(k):return out(k,'v34-build')
def given(k):return out(k,'v35-plan')
def past(k):return out(k,'v34-race58')
def norm35(x):return json.loads(json.dumps(x,default=sorted))
def load35(arm):
    import dispatch27 as d
    return d.h.load(v.write(arm))
race=Path('winners/research/race58-2026-12-19')
sim=Path('notes/race52-57-simulation-Codex')
sys.path.insert(0,str(p.parent/'v27-plan'))

def audit(k):return out(k,'v35-build')
def results(k):return out(k,'v36-plan')
def dump(k,x):keep(k,x)

def proof(k):return out(k,'v36-build')
def study(k):return out(k,'v37-plan')
def frozen(k):return out(k,'v37-build')
def review(k):return out(k,'v38-plan')
prior_arm='CVLGEJRTHABU'
historical_slot='CVLGEJRTH'
COMMON
)
run38() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the checked-in evidence

```bash
run38 <<'VERIFY'
selected='PO'
reviewed='KPOAJ'
profile=cache(profile)
def substitute38(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute38(x,tag) for x in r]
    if type(r)==dict:
        data={substitute38(k,tag):substitute38(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        'debbb44331b9c4aa0e0a606f1240e9175db417bdc5ee453951774944afbf88c5':v.PIN,v.PIN:new['sha256'],'v36':'v37'}.get(r,r)
def compare38deck(tag):
    data=review('replay-'+tag)
    panels=data['panels']
    assert len(panels)==146 and sum(r['n'] for r in panels.values())==18328
    pin=profile(tag)['sha256']
    expected_panels=given('retained')
    for k,item in panels.items():
        prev=expected_panels[k]
        assert item['digest']==item['expected']==prev['digest'] and item['n']==prev['n'] and item['sha256']==pin,k
    s=block('RETAINED','v35-plan')
    ns=dict(globals(),arm=tag,pin=pin)
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert set(data['inherited'])==set(prior) and len(prior)==34
    for job,x in prior.items():
        ns['compare_retained'](job,x,data['inherited'][job])
    ref=frozen('controls-source')
    ctrl=data['controls']
    assert len(ctrl)==10
    for k,d in ctrl.items():
        expected=substitute38(ref[k],tag)
        if k=='audit:index':
            assert not d['introduced_state'] and not d['added']
            assert d['before']['sha256']==v.PIN and d['after']['sha256']==pin
            assert set(d['changed'])==set(review('dispatch')['changed'][tag])
        elif k=='audit:timing':
            assert d['sha256']==pin and d['digests']==expected['digests'] and not d['needs_review']
        elif k=='check:limits':
            assert d['sha256']==pin and d['result']['results']==expected['result']['results'] and not d['result']['needs_review']
        else:assert d==expected,(k,tag)
    orig=review('origin-PO' if tag==selected else 'origin')
    assert orig['sha256']==pin and orig['static_checks_pass'] and orig['team']['unique_unexplained_matches']==0
    gate=review('scan-'+tag)
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['disposable'] and gate['compared']>=453
    assert gate['source_bytes']==gate['artifact_bytes']==profile(tag)['bytes']<900000
    for case in ('independent','persistent','faults'):
        proof=review(case+'-'+tag)
        assert proof['profile']==profile(tag)
        data0=frozen(case+'-source')['cases']
        if case=='faults':assert proof['signature']==digest(data0)
        else:
            assert proof['signature']==digest({k:{'base':x[prior_arm],tag:x[prior_arm]} for k,x in data0.items()})
    return dict(compared=gate['compared'],families=146,overlapping=18328,inherited=34,controls=10,medians=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'])
def compare38(series,left,right):
    assert set(left)==set(right)
    counts=defaultdict(Counter)
    changes={}
    for k,x in left.items():
        y=right[k]
        assert x['prefix']==y['prefix']
        if series=='cross':
            s,prop,width,layout,field,delta,state,spelling,tail=k.split('/')
            valid=state=='good'
            labels=['total',s,s+'/'+layout,s+'/'+layout+'/'+field,s+'/delta='+delta,s+'/state='+state,s+'/spelling='+spelling,s+'/width='+width,s+'/'+layout+'/'+state]
        elif k.startswith('meta/'):
            labels=['total','metadata']
            valid=False
        else:
            _,state,width,layout,field,delta=k.split('/')
            labels=['total',state,state+'/'+layout,state+'/'+layout+'/'+field+'/'+delta]
            valid=state=='correct'
        if x!=y:changes[k]=y
        for group in labels:
            counts[group].update(n=1,control=x['order'],order=y['order'],valid=y['order'] and valid,blocked=x['order'] and not y['order'],lost=valid and x['order'] and not y['order'],changed=x['wire']!=y['wire'],
                new=y['order'] and not x['order'],end_loss=bool(x['terminal'] and not y['terminal']),veto=bool(y['rejected']),
                steps=y['steps']-x['steps'],messages=y['messages']-x['messages'],prompts=len(y['prompts'])-len(x['prompts']))
    return dict(counts=counts,changes=changes,signature=digest(right))
def verify38():
    assert v.c.git(v.BASE,'agent.py')==v.c.git(v.BASE,'dist/agent.py')==base().encode()
    assert frozen('verified')['identity']['sha256']==v.PIN
    gate=json.loads((v.c.FORK/'dist/gate-v37.json').read_bytes())
    assert gate['ok'] and gate['artifact_sha256']==v.PIN and gate['compared']==453
    assert review('coverage')['source']==digest(given('historical')) and len(given('historical'))==540
    assert len([k for k in review('coverage')['groups'] if k.startswith('world/')])==18
    assert sum(review('coverage')['mix']['three'].values())==816
    assert review('coverage')['moves']['all']=={'lost':16,'win':11,'other':2}
    capacity=review('capacity')
    assert capacity['reference']==v.BASE and all(profile(k)==row for k,row in capacity['versions'].items())
    assert profile(selected)==dict(bytes=899856,usable=143,sha256='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143')
    assert profile(reviewed)['sha256']=='a115fae5bee4ab3f7fb020f50b92a365fdaad9b0e9c8791f74424906c4d7887d'
    graph=review('dispatch')
    assert graph['count']==1228 and graph['changed'][selected]==['CartGate.same_variant']
    assert all(r['mro']==graph['data']['base']['mro'] for r in graph['data'].values())
    grid=review('grid-KPOFSIAJV')
    assert len(grid['changes'])==342
    for k,item in grid['stats'].items():
        assert grid['pins'][k]==profile(k) and item['n']==342 and item['valid']==(28 if k=='KX' else 58)
        assert not item['new'] and not item['lost_end']
        assert item['wrong']==(0 if 'I' in k and 'F' in k else 2 if 'F' in k else 12),k
    assert not any(selected in row for row in grid['changes'].values())
    cases=frozen('cross-source')['pairs'][prior_arm]
    assert len(cases)==660 and digest(cases)==review('cross-base')['signature']
    assert len(review('edge-base')['rows'])==338
    trials='base K P A I F PO PA POA KX KFS KPF KFI KFA KPFI KPAI KPFIA KPFSIA KPOAJ KPOAJT KPOFSIAJV'.split()
    for series in ('cross','edge'):
        ref=cases if series=='cross' else review('edge-base')['rows']
        for k in trials:
            r=review(series+'-'+k)
            assert profile(k)==r['profile']
            d={**ref,**r['changes']}
            assert digest(d)==r['signature'] and set(d)==set(ref)
            expected=compare38(series,ref,d)
            assert norm35(expected['counts'])==r['counts'] and expected['changes']==r['changes']
    assert review('cross-KX')['counts']['total']['lost']==30
    for tag in ('K','base'):
        assert review('edge-'+tag)['changes']==review('cross-'+tag)['changes']=={}
    cross=review('cross-PO');e=review('edge-PO')
    assert cross['counts']['total']==dict(n=660,control=528,order=492,valid=222,blocked=36,lost=0,changed=36,new=0,end_loss=0,veto=108,steps=30,messages=-30,prompts=-54)
    assert e['counts']['total']['blocked']==2 and e['counts']['total']['valid']==20
    assert all(k.startswith('check/clean/') and '/nested/reply/-2' in k for k in e['changes'])
    for k,item in cross['changes'].items():
        series,prop,width,layout,field,delta,state,spelling,tail=k.split('/')
        assert layout=='nested' and field=='reply' and int(delta)!=0 and state in ('copy','mixed','fractions','end','deny','short')
        assert item['terminal']=='decline' and not item['order'] and item['total']==cases[k]['total']
        assert cases[k]['order']==(state not in ('deny','short'))
        if not cases[k]['order']:assert cases[k]['wire']==item['wire'] and not item['ready']
        assert item['cart']==cases[k]['cart'] and item['wire'][-1]==dict(name='decline',args={})
    assert review('edge-F')['counts']['metadata']['blocked']==25 and review('edge-KFS')['counts']['metadata']['blocked']==8
    assert review('edge-P')['counts']['option']['blocked']==2 and e['counts']['option']['blocked']==0
    prices=review('prices')
    assert sum(x['n'] for x in prices['counts'].values())==13104 and len(prices['deltas'])==18
    assert all(t['PO']==k.endswith('/empty/same') for k,t in prices['deltas'].items())
    for tag in ('base',reviewed):
        assert sum(t['order'] for t in review('multi-'+tag)['counts'].values())==0
    for tag,lost,copies in [('base',0,46),('PO',0,32),(reviewed,8,0),('KPOAJY',0,0)]:
        row=review('chain-'+tag)
        assert row['profile']==profile(tag)
        assert row['counts']['good']['order']==60 and row['counts']['configured']['lost']==lost and row['counts']['copy']['order']==copies
        rpt=review('repeat-'+tag)
        assert rpt['profile']==profile(tag) and rpt['counts']['all']['n']==144
        assert rpt['counts']['all']['new']==(18 if tag.startswith('K') else 0)
        assert rpt['counts']['prior']['new']==(6 if tag.startswith('K') else 0)
    assert not review('repeat-PO')['rows']
    schedules=review('orders')['schedules']
    assert len(schedules)==3
    for t in schedules.values():
        assert len(t['sequence'])==660 and set(t['sequence'])==set(cases) and t['observations']==digest({k:digest(x) for k,x in {**cases,**cross['changes']}.items()})
    for k in ('tails-lower','tails-higher'):
        t=review(k)
        assert len(t['rows'])==192 and t['groups']['reply/wrong']['open_after_veto']==21
        for key,row in t['rows'].items():
            old,trial=row['base'],row['PO']
            assert old['prefix']==trial['prefix']
            if '/plain/' in key:assert old==trial
            else:assert not trial['order']
            if old['terminal'] and not trial['terminal']:assert old['order'] and key.startswith('reply/wrong/') and trial['end_due']
    gr=review('groups')
    assert len(gr['rows'])==192
    for pair in gr['rows'].values():
        t=pair['PO']
        assert not t['order'] and not t['consent_after']
        assert not t['terminal'] or t['terminal']=='decline' and t['proof'] and not t['end_due']
    assert all(not x['PO']['grouped'] or k.split('/')[0] in ('clean','delivered') for k,x in gr['rows'].items() if x['PO']['terminal'])
    metrics={tag:compare38deck(tag) for tag in (selected,reviewed)}
    paths=[str(v.c.FORK/f) for f in ('agent.py','dist/agent.py','agent_v37.py','agent_v37.json','dist/gate-v37.json','analysis/v37-build','analysis/v37-plan')]
    subprocess.run(['git','diff','--exit-code',v.BASE,'--',*paths],check=True)
    evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [work/'trials.json',*sorted((work/'out').glob('*.json'))] if f.stem!='verified'}
    return dict(control=profile('base'),commit=v.BASE,selected=selected,candidate=profile(selected),retained=metrics,evidence=evidence,installed=False,paid=False,submitted=False,release='hold')
if sys.argv[1:]!=['--seal']:
    assert verify38()==review('verified')
    print('verified',selected,profile(selected))
VERIFY
```

## Historical coverage, capacity, and dispatch

```bash
run38 <<'HISTORY'
h=given('historical')
r=study('coverage')
assert len(h)==540 and digest(h)==r['source']
assert '"max_steps": 55' in (sim/'shop.py').read_text() and all(0<=t['steps']<=55 for t in h.values())
facts=defaultdict(Counter)
by=defaultdict(Counter)
for key,t in h.items():
    state=t['state'];lines=t['lines']
    group=t['group']
    all_seen=all(line['seen_best'] for line in lines)
    all_read=all(line['read_best'] for line in lines)
    explicit=all(line['observed_best_fact'] for line in lines)
    touched=all(line['touched_best'] for line in lines)
    held=all(line['in_cart'] for line in lines)
    labels=['all',group,'width/'+str(t['width']),'race/'+str(t['race']),'world/'+t['family'],
            'duty/'+str((group,bool(t['approval']),t['hidden'] is not None)),'shape/'+str((group,t['shape'])),
            'multiple/'+str((group,t['multiple'])),'field/'+str(sorted(str(line['field']) for line in lines)),
            'time/'+str((group,55-t['steps']<=2)),'messages/'+str((group,t['messages']))]
    for label in labels:
        by[label].update([state])
        facts[label+'/'+state].update(n=1,seen=all_seen,read=all_read,explicit=explicit,touched=touched,
            ready_lines=held,available=all(line['any_fit'] for line in lines),early_read=all_read and not touched,
            never_edited=not t['written'],short=55-t['steps']<=2,approved_path=bool(t['approval']),no_space=t['messages']>=3,
            hidden=t['hidden'] is not None,questions=len(t['questions']),messages=t['messages'])
assert dict(by['all'])=={k:v for k,v in r['cells']['all'].items() if k not in ('n','passed')}
assert all(by['world/'+k]==v for k,v in r['worlds'].items())
transition=defaultdict(Counter)
for key,row in r['paired'].items():
    front=row['front'];suffix=row['suffix']
    for label in ('all','price/'+front['price'],'visible/'+str((front['price'],front['match'])),'width/'+str((front['width'],front['match'])),'time/'+str((front['match'],front['room']<=5)),'direction/'+front['move']):
        transition[label].update([suffix['outcome']])
assert len(r['paired'])==29
keep('coverage',dict(source=digest(h),groups=by,features=facts,moves=transition,mix=r['mix']))
for label in ('all','single','mixed','two','three'):
    print(label,dict(by[label]))
for label,row in list(facts.items()):
    if label.startswith('all/'):print(label,*[row[k] for k in ('n','seen','read','explicit','touched','ready_lines','never_edited','short','no_space')])
print(transition['all'])
HISTORY
run38 <<'CAPACITY'
assert v.c.git(v.BASE,'agent.py')==v.c.git(v.BASE,'dist/agent.py')==base().encode()
assert frozen('verified')['identity']['sha256']==v.PIN
assert space38(base())==variant('K') and v.c.equivalent(base(),variant('K'))
assert list(x.string for x in v.c.tokens(base()))==list(x.string for x in v.c.tokens(variant('K')))
versions={}
for name in 'base K P A I F FS PO PA POA POAJ KX KP KA KI KF KFS KPF KPA KFA KFI KPFIA KPFSIA KPFSI KPFSA KPFI KPAI KFSI KFSIA KPOA KPOAJ KPOAJT KPOFSIAJV'.split():
    obj=versions[name]=profile(name)
    if obj['usable']>=0:v.write(name)
    print(name,obj['bytes'],flush=True)
keep('capacity',dict(reference=v.BASE,versions=versions,verified=['tokens','AST','bytecode']))
CAPACITY
run38 PO KPOAJ KPOAJY <<'GRAPH'
import inspect,ast
files={}
for label in ['base',*sys.argv[1:]]:
    a=load35(label);raw=variant(label)
    tree=ast.parse(raw)
    nodes={}
    for node in tree.body:
        if isinstance(node,ast.ClassDef):
            for m in node.body:
                if isinstance(m,ast.FunctionDef):
                    nodes[node.name+'.'+m.name]=dict(line=m.lineno,body=digest(ast.dump(m)),
                        calls=sorted({n.func.attr for n in ast.walk(m) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='self'}))
    focus='act message_evidence withdrawn amend switched_variant same_variant current_supply_reply grouped_reply order_key gate gate_due check_duties basket_price basket_effect basket_owners basket_ok finish whole_cart check_cart line_owners after_cart run_calls hr_swap_ok hr_do_swap send_allowed'.split()
    graph={key:dict(methods=[x for x in nodes if x.endswith('.'+key)],active=getattr(a.Heron,key).__qualname__,callers=[x for x in nodes if key in nodes[x]['calls']]) for key in focus}
    files[label]=dict(mro=[x.__name__ for x in a.Heron.mro()],graph=graph,methods={k:r for k,r in nodes.items() if k.split('.')[-1] in focus},signatures={k:r['body'] for k,r in nodes.items()})
original=files['base']
o=original.pop('signatures')
changed={}
for label in sys.argv[1:]:
    new=files[label]
    assert original['mro']==new['mro']
    n=new.pop('signatures')
    assert set(o)==set(n)
    changed[label]=[k for k in o if o[k]!=n[k]]
keep('dispatch',dict(data=files,changed=changed,count=len(o)))
print(len(o),changed)
GRAPH
```

## Layouts and direction of price changes

```bash
run38 base K P A I F PO PA KX KFI KPFIA KPFSIA KPOAJ KPOAJT KPOFSIAJV <<'GRID'
labels=sys.argv[1:]
assert labels and labels[0]=='base'
src=block('SCHEMA','v35-plan').replace("arms='base W G WG D DW DG DWG'.split()","arms=labels")
delta=study('final-grid')['changes']
src=src.replace("assert norm35(b)==ref['base'] and norm35(obs['D'])==(ref['delta'] or ref['base']),tag","assert norm35(b)==delta[tag].get(historical_slot,ref['delta'] or ref['base']),tag")
exec(src.replace("keep('schema'","keep('grid-'+labels[-1]"))
GRID
run38 <<'TYPES'
from types import SimpleNamespace
prices={'integer':23,'lower':19,'higher':29,'fraction':18.75,'zero':0,'negative':-7,'text':'19','money':{'price':19},'bool':True,'none':None,'absent':None,'infinite':float('inf'),'nan':float('nan')}
rows={};counts=defaultdict(Counter)
agents={k:load35(k) for k in ('base','P','PO')}
for prior,now,price_key,owners,configuration,drift in itertools.product(('integer','fraction','zero','text','money','bool','absent'),prices,('price','usd'),((1,),(1,2),(),(2,)),('empty','line','second'),('same','brand','facts','stock','currency','extra')):
    row=dict(id='old',name='Curtain rails',category='Curtain rails',aisle_name='Curtain rails',price=prices[prior],brand='Tree',stock_ok=True,about_text='Home',facts={'material':'brass'})
    if prior=='absent':row.pop('price')
    current=dict(row,id='new',price=prices[now])
    if now=='absent':current.pop('price')
    if drift!='same':current[dict(facts='facts',brand='brand',stock='stock_ok',currency='currency',extra='features')[drift]]=dict(facts={'material':'pine'},brand='Sun',stock=False,currency='EUR',extra=['new'])[drift]
    record={1:('pine',{k:v for k,v in row.items() if k!='id'})}
    options={'new':None}
    if configuration!='empty':options['new' if configuration=='line' else 'second']=[('variant','pine')]
    q=SimpleNamespace(price_key=price_key,rejected_variant=record,options=options)
    before=repr((q,current))
    outcomes={k:z.Heron.same_variant(q,current,list(owners)) for k,z in agents.items()}
    assert repr((q,current))==before
    legit_diff=prior in ('integer','fraction') and now in ('integer','lower','higher','fraction') and prices[prior]!=prices[now]
    reachable=price_key=='price' and legit_diff and drift=='same' and owners==(1,)
    assert outcomes['P']==(outcomes['base'] or reachable)
    assert outcomes['PO']==(outcomes['base'] or reachable and configuration=='empty')
    counts[configuration].update(n=1,control=outcomes['base'],raw=outcomes['P'],selected=outcomes['PO'])
    if len(set(outcomes.values()))>1:rows['/'.join((prior,now,price_key,str(owners),configuration,drift))]=outcomes
keep('prices',dict(versions={k:profile(k) for k in agents},counts=counts,deltas=rows))
print(counts)
TYPES
```

## Configured options and metadata

```bash
inputs=$(cat <<'OPTIONS'
s=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
s=s.replace("                if condition=='stale':","""                if field!='reply':value={field:value}
                if condition=='stale':""")
s=s.replace("    w.case['products']=products;","""    first,clone,other=products[:3]
    if case=='correct':
        if layout=='nested':clone['facts'][attribute]=updated_value
        else:clone[attribute]=updated_value
    if case=='currency':clone['currency']='USD'
    if case=='foreign':other['category']='unrelated'
    if case=='two':
        competitor=dict(first,id='Side',facts=dict(first['facts'],profile=updated_value))
        products.append(competitor)
    if case=='brand':clone['brand']='River'
    if case=='label':clone['about_text']='Upgraded'
    if case=='dual':
        for product in products:product['facts']['Texture']=product.get(attribute,original_value)
    if case=='number':first['facts']['units']=2
    if case=='unknown':clone.pop('price',None)
    if case=='sameword':first['name']=clone['name']=other['name']=updated_value
    if delta:clone['price']+=delta
    w.case['products']=products;""")
s=s.replace("        obj=w.respond(body)","""        obj=w.respond(body)
        if t['name']==q.roles['cart_view'] and case in ('option','unsure','none'):
            for line in obj['observation']['lines_lines']:
                if line['id'].startswith('New'):
                    line['variant']=dict(option=updated_value,unsure='bulk',none=original_value)[case]""")
s=s.replace("        return dict(stop=stop,","        return dict(options=q.options,rejected=list(getattr(q,'rejected_variant',{})),stop=stop,")
exec(s)
def edge38(tag):
    rows={}
    global inventory,attribute,original_value,updated_value,field,delta,case
    inventory=['Blankets','Sanders','Packing tape'];original_value='plain';updated_value='knitted'
    for qty,layout,field,delta,case in itertools.product(((1,),(1,3)),('nested','catalog','infer'),('reply','answer'),(0,-2),('clean','correct','option','unsure','none','two','currency','foreign','brand','label','dual','number','sameword')):
        attribute='texture'
        k='/'.join(map(str,('check',case,len(qty),layout,field,delta)))
        rows[k]=norm35(exchange(tag,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout=layout))
    for attribute in ('seller','badge','delivery','stock_status','shelf','availability','status','option','rating','product_id','warranty','code','condition','model','region','promotion','shipping','policy','campaign','dispatch','distribution','destination','codeword','sizeGuide','label','segment'):
        field='reply';case='clean';delta=0
        k='meta/'+attribute
        rows[k]=norm35(exchange(tag,qty=(1,),revisions=(1,),cart=(1,),attribute=attribute,condition='wrong',layout='catalog'))
    return rows
OPTIONS
)
```

## Paired sweeps across changed specifications and configured baskets

```bash
measure=$(cat <<'MEASURE'
def compare38(series,left,right):
    assert set(left)==set(right)
    counts=defaultdict(Counter)
    changes={}
    for k,x in left.items():
        y=right[k]
        assert x['prefix']==y['prefix']
        if series=='cross':
            s,prop,width,layout,field,delta,state,spelling,tail=k.split('/')
            valid=state=='good'
            labels=['total',s,s+'/'+layout,s+'/'+layout+'/'+field,s+'/delta='+delta,s+'/state='+state,s+'/spelling='+spelling,s+'/width='+width,s+'/'+layout+'/'+state]
        elif k.startswith('meta/'):
            labels=['total','metadata']
            valid=False
        else:
            _,state,width,layout,field,delta=k.split('/')
            labels=['total',state,state+'/'+layout,state+'/'+layout+'/'+field+'/'+delta]
            valid=state=='correct'
        if x!=y:changes[k]=y
        for group in labels:
            counts[group].update(n=1,control=x['order'],order=y['order'],valid=y['order'] and valid,blocked=x['order'] and not y['order'],lost=valid and x['order'] and not y['order'],changed=x['wire']!=y['wire'],
                new=y['order'] and not x['order'],end_loss=bool(x['terminal'] and not y['terminal']),veto=bool(y['rejected']),
                steps=y['steps']-x['steps'],messages=y['messages']-x['messages'],prompts=len(y['prompts'])-len(x['prompts']))
    return dict(counts=counts,changes=changes,signature=digest(right))
def panel38(which,label):
    if which=='cross':
        src=block('CROSS','v37-build')
        exec(src[src.index("s=block('ALTERNATE'"):src.index('pairs={k:observe38')],globals())
        ref=frozen('cross-source')['pairs'][prior_arm]
        assert ref==frozen('cross-distribution')['pairs'][prior_arm]
        data=observe38(label)
        if label=='base':assert data==ref
    else:
        exec(block('OPTIONS','v38-plan'),globals())
        data=edge38(label)
        ref=data if label=='base' else review('edge-base')['rows']
    obs=compare38(which,ref,data)
    if label=='base' and which=='edge':obs['rows']=data
    obs['profile']=profile(label)
    print(which,label,dict(obs['counts']['total']),flush=True)
    keep(which+'-'+label,obs)
panel38(*sys.argv[1:])
MEASURE
)
trials='base K P A I F PO PA POA KX KFS KPF KFI KFA KPFI KPAI KPFIA KPFSIA KPOAJ KPOAJT KPOFSIAJV'
do_panel38() {
   run38 "$1" "$2" <<<"$measure"
}
export common measure
export -f run38 do_panel38
do_panel38 edge base
for kind in edge cross;do
    for label in $trials;do printf '%s %s\n' "$kind" "$label"; done
done | xargs -P 7 -n 2 bash -c 'do_panel38 "$1" "$2"' _
```

## Repeated approval probes, valid second questions and repeated requests

The first block preserves an uninformative schedule. The next confirms every intended message actually went out. The last uses a different product set and a direct repeat after an alternate answer.

```bash
run38 base KPOAJ <<'ORDINARY'
s=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
s=s.replace("                if condition=='stale':","""                field=fields[len(answers)]
                value={field:value}
                if condition=='stale':""")
s=s.replace("    w.case['products']=products;","""    for r in products:
        if not r['id'].startswith('New'):continue
        n=int(r['id'][-1])+1
        if n!=focus or direction=='good':r['facts'][attribute]=updated_value
        if n==focus:r['price']+=delta
    w.case['products']=products;""")
s=s.replace("        obj=w.respond(body)","""        obj=w.respond(body)
        if t['name']==q.roles['cart_view'] and direction=='configured':
            for line in obj['observation']['lines_lines']:
                if line['id']=='NewOak'+str(focus-1):line['variant']=updated_value""")
s=s.replace("        return dict(stop=stop,","        return dict(options=q.options,rejected={k:len(v) for k,v in q.rejected_variant.items()},stop=stop,")
exec(s)
inventory=['Coasters','Marker stands','Bottle tops']
attribute='texture';original_value='ridged';updated_value='smooth'
def combined(tag):
    rows={}
    global fields,focus,direction,delta
    for qty,direction,delta,labels in itertools.product(((2,1),(3,1,1)),('good','configured','copy'),(0,-3),('rrr','aaa','saa','raa','ara','aar')):
        fields=[dict(r='reply',a='answer',s='response')[c] for c in labels[:len(qty)]]
        for focus in range(1,len(qty)+1):
            k='/'.join(map(str,(len(qty),direction,delta,labels,focus)))
            rows[k]=norm35(exchange(tag,qty=qty,revisions=tuple(range(1,len(qty)+1)),cart=qty,attribute=attribute,condition='wrong',layout='nested'))
    return rows
for tag in sys.argv[1:]:
    rows=combined(tag)
    ref=rows if tag=='base' else review('multi-base')['rows']
    counts=defaultdict(Counter)
    changes={}
    for k,x in ref.items():
        y=rows[k]
        assert x['prefix']==y['prefix']
        if x!=y:changes[k]=y
        counts[k.split('/')[1]].update(n=1,control=x['order'],order=y['order'],lost=x['order'] and not y['order'],new=y['order'] and not x['order'],end_loss=bool(x['terminal'] and not y['terminal']))
    print(tag,{k:list(x.values()) for k,x in counts.items()},flush=True)
    keep('multi-'+tag,dict(counts=counts,rows=rows if tag=='base' else changes,profile=profile(tag)))
ORDINARY
run38 base KPOAJ PO KPOAJY <<'CHAIN'
s=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
s=s.replace("                if condition=='stale':","""                field=fields[len(answers)]
                value={field:value}
                if condition=='stale':""")
s=s.replace("    w.case['products']=products;","""    for r in products:
        if not r['id'].startswith('New'):continue
        n=int(r['id'][-1])+1
        if n!=focus or direction=='good':r['facts'][attribute]=updated_value
        if n==focus:r['price']+=delta
    w.case['products']=products;""")
s=s.replace("        obj=w.respond(body)","""        obj=w.respond(body)
        if t['name']==q.roles['cart_view'] and direction=='configured':
            for line in obj['observation']['lines_lines']:
                if line['id']=='NewOak'+str(focus-1):line['variant']=updated_value""")
s=s.replace("        return dict(stop=stop,","        return dict(options=q.options,rejected={k:len(v) for k,v in q.rejected_variant.items()},stop=stop,")
s=s.replace("            q.gate_stage='order'", "            q.gate_stage='order' if not snapshots else 'choose'")
s=s.replace("            q.act(q.ask_tool,q.message_args('May I place this order?'))", """            assert q.act(q.ask_tool,q.message_args(('Which option for '+goods[i-1]['name']+'?') if snapshots else 'May I place this order?'))
            assert len(answers)==len(snapshots)+1""")
exec(s)
inventory=['Coasters','Marker stands','Bottle tops']
attribute='texture';original_value='ridged';updated_value='smooth'
def combined(tag):
    rows={}
    global fields,focus,direction,delta
    for qty,direction,delta,labels in itertools.product(((2,1),(3,1,1)),('good','configured','copy'),(0,-3),('rrr','aaa','saa','raa','ara','aar')):
        fields=[dict(r='reply',a='answer',s='response')[c] for c in labels[:len(qty)]]
        for focus in range(1,len(qty)+1):
            k='/'.join(map(str,(len(qty),direction,delta,labels,focus)))
            rows[k]=norm35(exchange(tag,qty=qty,revisions=tuple(range(1,len(qty)+1)),cart=qty,attribute=attribute,condition='wrong',layout='nested'))
    return rows
for tag in sys.argv[1:]:
    rows=combined(tag)
    ref=rows if tag=='base' else review('chain-base')['rows']
    counts=defaultdict(Counter)
    changes={}
    for k,x in ref.items():
        y=rows[k]
        assert x['prefix']==y['prefix']
        if x!=y:changes[k]=y
        counts[k.split('/')[1]].update(n=1,control=x['order'],order=y['order'],lost=x['order'] and not y['order'],new=y['order'] and not x['order'],end_loss=bool(x['terminal'] and not y['terminal']))
    print(tag,{k:list(x.values()) for k,x in counts.items()},flush=True)
    keep('chain-'+tag,dict(counts=counts,rows=rows if tag=='base' else changes,profile=profile(tag)))
CHAIN
run38 base PO KPOAJ KPOAJY <<'REPEAT'
exec(block('LIVE','v37-plan').split('exec(s)\nscored={}')[0])
s=s.replace("                if condition=='stale':","""                if not answers:value={first_field:value}
                if condition=='stale':""")
s=s.replace("        obj=w.respond(body)","""        obj=w.respond(body)
        if t['name']==q.roles['cart_view'] and option!='none':
            for line in obj['observation']['lines_lines']:
                if line['id'].startswith('New'):
                    line['variant']=dict(prior=original_value,fresh=updated_value,unknown='case')[option]""")
s=s.replace('return dict(rejected=',"return dict(active={n:len(r) for n,r in q.rejected_variant.items()},options=q.options,rejected=")
exec(s)
inventory=['Duffel bags','Tripod legs','Tent ropes']
attribute='fabric';original_value='cotton';updated_value='linen'
for tag in sys.argv[1:]:
    rows={}
    for qty,stage,correction,first_field,option in itertools.product(((2,),(2,1),(3,2,1)),('before','moved'),('repeat','restore'),('reply','answer','response'),('none','prior','fresh','unknown')):
        k='/'.join(map(str,(len(qty),stage,correction,first_field,option)))
        rows[k]=norm35(exchange(tag,qty=qty,revisions=(1,1),cart=qty,attribute=attribute,condition='wrong',layout='nested'))
    ref=rows if tag=='base' else review('repeat-base')['rows']
    counts=defaultdict(Counter)
    changes={}
    for k,x in ref.items():
        y=rows[k]
        assert x['prefix']==y['prefix']
        if x!=y:changes[k]=y
        for group in ('all','/'.join(k.split('/')[1:3]),k.split('/')[-1]):
            counts[group].update(n=1,control=x['order'],order=y['order'],lost=x['order'] and not y['order'],new=y['order'] and not x['order'],end_loss=bool(x['terminal'] and not y['terminal']))
    print(tag,dict(counts['all']),dict(counts['prior']),flush=True)
    keep('repeat-'+tag,dict(counts=counts,rows=rows if tag=='base' else changes,profile=profile(tag)))
REPEAT
```

## Isolated and interleaved product orders

```bash
run38 <<'ORDERS'
import random
src=block('CROSS','v37-build')
exec(src[src.index("s=block('ALTERNATE'"):src.index('pairs={k:observe38')])
seq=list(scenarios())
assert len(seq)==660
blocks=[seq[0:162]+seq[324:420]+seq[516:588],seq[162:324]+seq[420:516]+seq[588:660]]
assert all(len(b)==330 and len({t[1][1] for t in b})==1 for b in blocks)
interleaved=[t for pair in zip(*blocks) for t in pair]
shuffled=seq.copy();random.Random(38021).shuffle(shuffled)
rows={}
ref=frozen('cross-source')['pairs'][prior_arm]
chosen=review('cross-PO')['changes']
for order,sequence in [('isolated',blocks[0]+blocks[1]),('interleaved',interleaved),('shuffled',shuffled)]:
    agent.cache_clear()
    observed={}
    for i,(series,(inventory,attribute,original_value,updated_value),qty,layout,field,delta,state,spelling,tail) in enumerate(sequence):
        if order=='isolated' and i==330:agent.cache_clear()
        key='/'.join(map(str,(series,attribute,len(qty),layout,field,delta,state,spelling,tail)))
        r=norm35(exchange('PO',qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout=layout,tail=tail))
        assert r==chosen.get(key,ref[key]),(key,order)
        observed[key]=digest(r)
    assert len(observed)==660
    rows[order]=dict(sequence=list(observed),observations=digest(observed))
    print(order,len(observed),flush=True)
keep('orders',dict(versions=[profile('base'),profile('PO')],schedules=rows))
ORDERS
```

## Final duties, transport, original correction probes and persistent stock

```bash
run38 <<'TAILS'
src=block('TAILS','v37-plan')
src=src.replace('exec(source)',"""source=source.replace("    w.case['products']=products;","""+repr("""    if condition=='plain':products.append(dict(products[1],id='Alt'+products[0]['id']))
    products[1]['price']+=offset
    w.case['products']=products;""")+")\nexec(source)")
src=src.replace("['Lunch boxes','Fleece blankets','Strainers']","['Tool rolls','Window seals','Hiking boots']").replace("attribute='material';original_value='glass';updated_value='steel'","attribute='weave';original_value='diagonal';updated_value='flat weave'")
src=src.replace("CVLGEJRTH","PO").replace("dump('tails',","dump('tails-lower' if offset<0 else 'tails-higher',")
for offset in (-4,4):exec(src,dict(globals()))
TAILS
run38 <<'GROUPS'
group_body=block('GROUPS','v37-plan')
exec(group_body.split("\nsteps='clean delivered")[0].replace('exec(s)',"""s=s.replace("    w.case['products']=products;","    products[1]['price']-=2\\n    w.case['products']=products;")
exec(s)"""))
inventory=['Rope lights','Leaf rakes','Pressure gauges']
attribute='shade';original_value='amber';updated_value='white'
steps=group_body.split("steps='",1)[1].split("'.split()",1)[0].split()
rows={};counts=defaultdict(Counter)
for mode,qty,tail in itertools.product(steps,((2,1),(3,1,1)),(1,2,6,9)):
    k='/'.join([mode,str(qty),str(tail)])
    pair=rows[k]={code:norm35(exchange(code,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested',tail=tail)) for code in ('base','PO')}
    x,y=pair.values()
    assert x['prefix']==y['prefix'] and not y['order'] and not y['consent_after']
    assert not y['terminal'] or y['terminal']=='decline' and not y['end_due'] and y['proof']
    counts[mode].update(n=1,control=x['order'],closed=bool(y['terminal']),contact=sum(m['name']=='contact_customer' for m in y['wire']),valid=y['proof'])
dump('groups',dict(rows=rows,counts=counts))
print({k:v['closed'] for k,v in counts.items() if v['closed']})
GROUPS
run38 KPOAJ <<'FRESH'
chosen=sys.argv[1]
frozen_arm=prior_arm
for which in ('independent','persistent','faults'):
    payload=block(dict(independent='NEW',persistent='STOCK',faults='FAULTS')[which],'v37-build')
    payload=payload[payload.index("s=block('LIVE'"):payload.index("print(stats)" if which!='faults' else "print({k:list(x.values())")]
    ns=dict(globals(),arm=chosen)
    exec(payload,ns)
    previous=frozen(which+'-source')['cases']
    data=ns['table']
    assert data.keys()==previous.keys()
    for k,row in data.items():
        new=row if which=='faults' else row[chosen]
        ref=previous[k] if which=='faults' else previous[k][frozen_arm]
        assert new==ref,(which,k)
    keep(which+'-'+chosen,dict(n=len(data),signature=digest(data),counts=ns['stats'],profile=profile(chosen)))
    print(which,len(data))
FRESH
run38 PO <<'FRESHPO'
chosen=sys.argv[1]
frozen_arm=prior_arm
for which in ('independent','persistent','faults'):
    payload=block(dict(independent='NEW',persistent='STOCK',faults='FAULTS')[which],'v37-build')
    payload=payload[payload.index("s=block('LIVE'"):payload.index("print(stats)" if which!='faults' else "print({k:list(x.values())")]
    ns=dict(globals(),arm=chosen)
    exec(payload,ns)
    previous=frozen(which+'-source')['cases']
    data=ns['table']
    assert data.keys()==previous.keys()
    for k,row in data.items():
        new=row if which=='faults' else row[chosen]
        ref=previous[k] if which=='faults' else previous[k][frozen_arm]
        assert new==ref,(which,k)
    keep(which+'-'+chosen,dict(n=len(data),signature=digest(data),counts=ns['stats'],profile=profile(chosen)))
    print(which,len(data))
FRESHPO
```

## Originality and shared gate

The recorded run preloaded the independent peer inputs once and rechecked the file hashes for each trial. The cold commands below recompute them. Peer counts and timings may differ.

```bash
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v38-plan/KPOAJ.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin.json"
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v38-plan/PO.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-PO.json"
for label in KPOAJ PO;do
    run38 "$label" <<'SCAN'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
result=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert result['ok'] and result['artifact_sha256']==profile(arm)['sha256']
keep('scan-'+arm,result)
print(arm,result['compared'])
SCAN
done
```

## Retained controls for KPOAJ

Use the same shell in this order. The PO block changes the scratch directory for all remaining tests.

```bash
alljobs=$(run38 <<'JOBS'
ref=report('verified')
for k in sorted(list(ref['records'])+list(ref['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()]):print(k.replace('-',':',1))
JOBS
)
reader=$(cat <<'READER'
exec(block('READER','v35-plan'))
READER
)
run_panel38() {
    run38 "$1" "$label" <<<"$reader"
}
export -f run38 run_panel38
export common reader
label=KPOAJ
export label
printf '%s\n' "$alljobs" | xargs -P 8 -n 1 bash -c 'run_panel38 "$1"' _


jobs38=$(run38 <<'OLDER'
for job in report('chosen-legacy'):print(job)
OLDER
)
retained38=$(cat <<'INHERITED'
exec(block('RETAINED','v35-plan'))
INHERITED
)
run_legacy38() { run38 "$1" KPOAJ <<<"$retained38"; }
export -f run38 run_legacy38
export common retained38
printf '%s\n' "$jobs38" | xargs -P 5 -n1 bash -c 'run_legacy38 "$1"' _

control38=$(cat <<'CONTROLS'
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v37')").replace("extra='revised_fields","extra='rejected_variant revised_fields").replace("methods='amend","methods='grouped_reply same_variant switched_variant amend"))
CONTROLS
)
run_control38() { run38 "$1" KPOAJ <<<"$control38"; }
export -f run38 run_control38
export common control38
printf '%s\n' audit:{index,cost,coverage,carts,paths,accepted} check:{trace,history} | xargs -P 3 -n1 bash -c 'run_control38 "$1"' _
run_control38 audit:timing
run_control38 check:limits
run38 KPOAJ <<'BUNDLE'
tag=sys.argv[1]
src=block('COLLECTT','v37-plan')
exec(src[:src.index("collect('")].replace("(v.LAB/'final')","v.LAB"))
collect(tag)
BUNDLE
```

## Retained controls for PO

Use the same shell in this order. The PO block changes the scratch directory for all remaining tests.

```bash
common="$common
v.LAB=v.LAB/'selected'
v.LAB.mkdir(exist_ok=True)
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)"
alljobs=$(run38 <<'JOBS'
ref=report('verified')
for k in sorted(list(ref['records'])+list(ref['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()]):print(k.replace('-',':',1))
JOBS
)
reader=$(cat <<'READER'
exec(block('READER','v35-plan'))
READER
)
run_panel38() {
    run38 "$1" "$label" <<<"$reader"
}
export -f run38 run_panel38
export common reader
label=PO
export label
printf '%s\n' "$alljobs" | xargs -P 8 -n 1 bash -c 'run_panel38 "$1"' _


jobs38=$(run38 <<'OLDER'
for job in report('chosen-legacy'):print(job)
OLDER
)
retained38=$(cat <<'INHERITED'
exec(block('RETAINED','v35-plan'))
INHERITED
)
run_legacy38() { run38 "$1" PO <<<"$retained38"; }
export -f run38 run_legacy38
export common retained38
printf '%s\n' "$jobs38" | xargs -P 5 -n1 bash -c 'run_legacy38 "$1"' _

control38=$(cat <<'CONTROLS'
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v37')").replace("extra='revised_fields","extra='rejected_variant revised_fields").replace("methods='amend","methods='grouped_reply same_variant switched_variant amend"))
CONTROLS
)
run_control38() { run38 "$1" PO <<<"$control38"; }
export -f run38 run_control38
export common control38
printf '%s\n' audit:{index,cost,coverage,carts,paths,accepted} check:{trace,history} | xargs -P 3 -n1 bash -c 'run_control38 "$1"' _
run_control38 audit:timing
run_control38 check:limits
run38 PO <<'BUNDLE'
tag=sys.argv[1]
src=block('COLLECTT','v37-plan')
exec(src[:src.index("collect('")].replace("(v.LAB/'final')","v.LAB"))
collect(tag)
BUNDLE
```

## Regenerate the manifest

```bash
run38 <<'SEAL'
sys.argv[1:]=['--seal']
exec(block('VERIFY','v38-plan'))
m=verify38()
keep('verified',m)
print(m['selected'],m['candidate'],m['retained'])
SEAL
```
