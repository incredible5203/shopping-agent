# fork_4 v39 study replay

Use the first two Bash blocks in one shell from private/oro at this study revision for offline verification. Regeneration requires a separate checkout with a new lab, the earlier studies, archived v2 model receipts and checked-in historical fixture evidence. Keep assertions enabled. Keep the paid directory read-only. No API credentials, model requests, registration, practice runs or new charges. All labels in [trials.json](trials.json) describe disposable source experiments. Stop on any error or missing input and examine differences.
## Pins and helpers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v39-plan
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
v.BASE='e9bb4b20ba829dc92f5f0e0a348f241609206658'
v.PIN='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
v.LAB=Path('/tmp/oro-f4-v1/v39-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v39-plan'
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
    raw=v.c.git(v.BASE,'agent_v38.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent.py','dist/agent.py','agent_v38.py'))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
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
def physical38(k):return out(k,'v38-build')
def current39(k):return out(k,'v39-plan')
prior_arm='PO'
historical_slot='CVLGEJRTH'
COMMON
)
run39() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify committed evidence

```bash
run39 <<'VERIFY'
selected='Z'
profile=cache(profile)
def substitute39(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute39(x,tag) for x in r]
    if type(r)==dict:
        data={substitute39(k,tag):substitute39(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        '4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46':v.PIN,v.PIN:new['sha256'],'v37':'v38'}.get(r,r)
def compare39deck(tag):
    data=current39('replay-'+tag)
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
    ref=physical38('controls-source')
    ctrl=data['controls']
    assert len(ctrl)==10
    for k,d in ctrl.items():
        expected=substitute39(ref[k],tag)
        if k=='audit:index':
            assert not d['introduced_state'] and not d['added']
            assert d['before']['sha256']==v.PIN and d['after']['sha256']==pin
            assert set(d['changed'])=={'CartCheck.check_key'}
        elif k=='audit:timing':
            assert d['sha256']==pin and d['digests']==expected['digests'] and not d['needs_review']
        elif k=='check:limits':
            assert d['sha256']==pin and d['result']['results']==expected['result']['results'] and not d['result']['needs_review']
        else:assert d==expected,(k,tag)
    orig=current39('origin-Z')
    assert orig['sha256']==pin and orig['static_checks_pass'] and orig['team']['unique_unexplained_matches']==0
    gate=current39('scan-'+tag)
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['disposable'] and gate['compared']>=455
    assert gate['source_bytes']==gate['artifact_bytes']==profile(tag)['bytes']<900000
    return dict(compared=gate['compared'],families=146,overlapping=18328,inherited=34,controls=10,medians=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'])

def verify39():
    assert profile('base')==current39('capacity')['base'] and profile('base')['sha256']==physical38('verified')['identity']['sha256']
    for name in ('agent.py','dist/agent.py','agent_v38.py','agent_v38.json','dist/gate-v38.json','analysis/v38-build/out/verified.json'):
        assert v.c.git(v.BASE,name)==(v.c.FORK/name).read_bytes()
    archive=json.loads((v.c.FORK/'agent_v38.json').read_bytes())
    assert archive['artifact']['sha256']==v.PIN and archive['gates']['ok'] and archive['gates']['compared']==455
    assert all(profile(t)==value for t,value in current39('capacity').items())
    assert current39('room')['whitespace']['bytes']==896426
    trial=compare39deck('Z')
    ident=current39('identity')
    assert all(r['cases']==6174 for r in ident.values())
    assert ident['base']['aliases']==61 and ident['Z']['aliases']==ident['Z']['permuted']==0
    assert ident['D']['permuted']==4845 and ident['H']['sensitivity']['step']['review_changed'] and not ident['N']['sensitivity']['revision']['review_changed']
    raw=current39('actions');assert len(raw['rows'])==raw['stats']['all']['n']==696
    checks=Counter()
    for k,row in raw['rows'].items():
        j,old,truth,proposal,mode,confirmed=k.split('/')
        x,y=row['base'],row['Z']
        assert x['prefix']==y['prefix'] and x['requests'][0]==y['requests'][0]
        if int(j)>=4 or mode=='version':assert x==y
        changed=x['order']!=y['order']
        if changed:checks[('saved' if y['order'] else 'lost') if truth=='1' else ('bad' if y['order'] else 'prevent')]+=1
    assert checks==dict(bad=16,lost=20,saved=34,prevent=30)
    assert all(raw['stats']['all'][k]==n for k,n in checks.items())
    t=current39('receipts-v38');older=current39('receipts-v2')
    assert t['pin']==v.PIN and current39('receipts-Z')['pin']==profile('Z')['sha256']
    assert len(t['episodes'])==74 and t['counts']['exact']==65 and older['counts']['exact']==70
    for k,item in t['episodes'].items():
        assert item['input']==older['episodes'][k]['input']
        assert all(e['aligned'] and e['receipt']<item['result']['models'] for e in item['events'])
    ns=globals().copy();exec(block('CALIBRATE','v39-plan').split('data=calibrate()')[0],ns)
    assert ns['calibrate']()==current39('arbitration')
    votes=current39('arbitration')['counts']['check/all']
    assert [votes[k] for k in ('events','n','episodes','model_only','screen_only','agree_wrong')]==[81,70,51,4,5,9]
    ranking=current39('rank');hist=given('historical')
    assert ranking['source']==digest(hist) and len(ranking['episodes'])==540 and not any(t['pipe'] for t in ranking['episodes'].values())
    assert ranking['counts']['all/strict/first']['not_cheapest']==5 and ranking['counts']['all/strict/last']['correct_order']==427
    suffix=current39('suffix');drive=current39('drive');tight=current39('tight')
    assert suffix['rows'].keys()==hist.keys()
    assert len(drive['rows'])==124 and len(tight['rows'])==38
    assert suffix['stats']['skip/all']['approval_missing']==71
    for k,r in suffix['rows'].items():
        if isinstance(r['trials'].get('wide'),dict):
            assert k in drive['rows'] and r['end']=='decline' and r['trials']['wide']['decision']=='correct_order'
            for mode in ('single','group'):
                d=drive['rows'][k][mode]
                assert d['matched'] and d['order'] and d['verdict']=='correct_order' and (not r['approval'] or d['approved'])
        if isinstance(r['trials'].get('safe'),dict):
            assert k in tight['rows'] and r['state']=='decline_empty' and not r['cart']
    assert tight['stats']['all']==dict(n=38,clear=27,tight=4,extra=158,tight_extra=10,contacts_full=38)
    p0=current39('pressure');p1=current39('guard');bad=current39('transport')
    assert p0['rows'].keys()==p1['rows'].keys() and len(p0['rows'])==473
    assert len(bad['rows'])==38 and bad['stats']['clean']['order']==19
    for k,x in bad['rows'].items():
        step,total,entries,stamp,replayed=x['counts']
        assert step==entries==stamp and replayed is False and total-step==int(x['transport']=='group') and x['order']==(total==step)
    for k,x in p1['rows'].items():
        mode=k.split('/')[-1];ref=p0['rows'][k]
        assert x['order']==(mode=='clean') and ref['order']==(mode in ('clean','cached_view','option'))
        if mode=='clean':assert x['wire']==ref['wire'] and x['verdict']=='correct_order'
        else:assert x['changed']
    full=current39('certify');again=current39('interleaved')
    assert full['rows'].keys()==tight['rows'].keys()==again['rows'].keys() and again['runs']==3 and again['isolated']==8
    for k,d in full['rows'].items():
        for margin,response in d.items():
            if response['state']=='verified':
                assert response['room']>=response['need']
                assert all(x['matched'] and x['order'] and x['verdict']=='correct_order' and x['steps']<=55-int(margin) for x in response['modes'].values())
            else:assert response['state']=='reserve'
        combined=again['rows'][k].copy()
        guard=combined.pop('guarded',None)
        assert combined==d['2']
        if guard:assert guard['single']==guard['group'] and guard['single']['order'] and guard['single']['verdict']=='correct_order'
    assert [full['stats'][m+'/all']['verified'] for m in '025']==[37,37,36]
    assert [full['stats']['2/w'+i]['verified'] for i in '123']==[5,19,13]
    tr=current39('transfer')['cases'];assert len(tr)==702 and all(x['predicted']==x['label'] for x in tr.values())
    return dict(control=profile('base'),freeze=v.BASE,rejected_key_trial=trial,adverse=checks,arbitration=votes,empty=full['stats']['2/all'],
        decision='conditional empty-cart recovery with independent evidence, protected reserve and fresh basket verification',
        installed=False,paid=False,submitted=False,release='hold',
        hashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [work/'trials.json',*sorted((work/'out').glob('*.json'))] if f.stem!='verified'})
if sys.argv[1:]!=['--seal']:
    assert norm35(verify39())==current39('verified')
    print('verified',v.BASE,v.PIN)
VERIFY
```

## Disposable source variants and independent whitespace reserve

```bash
run39 <<'PROFILE'
import ast
def structural(s):
    t=ast.parse(s)
    cls=next(k for k in t.body if isinstance(k,ast.ClassDef) and k.name=='CartCheck')
    method=next(f for f in cls.body if isinstance(f,ast.FunctionDef) and f.name=='check_key')
    method.body=[]
    return ast.dump(t)
for tag in ['base',*edits]:
    assert structural(base())==structural(variant(tag))
    assert v.write(tag).read_bytes()==variant(tag).encode()
    print(tag,profile(tag),flush=True)
keep('capacity',{t:profile(t) for t in ['base',*edits]})
PROFILE
run39 <<'ROOM'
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
import ast
s=space38(base())
assert v.c.equivalent(base(),s)
assert ast.dump(ast.parse(base()))==ast.dump(ast.parse(s))
assert [t.string for t in v.c.tokens(base())]==[t.string for t in v.c.tokens(s)]
assert s.count('\n')==base().count('\n')
print(v.c.info(s))
keep('room',dict(control=profile('base'),whitespace=v.c.info(s),unchanged=['tokens','AST','lines','compiled behavior per common comparator']))
ROOM
```

## Identity, exact action pairs and adverse model votes

```bash
run39 <<'IDENTITY'
exec(block('INITIAL','v34-race58').split('def route(')[0])
pool=['A','B','C','0','A|B','B|C','A|B|C','A|','|B','|','|C','A#3','Å','한글','三','a\\b','a"b','D']
manifest={}
for tag in ['base',*edits]:
    a,q,w,goods,qty=prepare(tag,'USD',[19,23],[1,1],'none',2)
    groups=defaultdict(set);n=0;different=0
    for width in range(1,4):
        for ids in itertools.product(pool,repeat=width):
            key=q.check_key(list(ids))
            groups[key].add(tuple(sorted(ids)))
            n+=1
            different+=key!=q.check_key(sorted(ids))
    collisions=[sorted(k) for k in groups.values() if len(k)>1]
    q.cart_lines={'A':1,'B':1}
    q.rows={i:dict(g,id=i) for i,g in zip(('A','B'),goods)}
    q.money='USD'
    rows={}
    for mode in ('noop','count','fee','option','stock','revision','currency','budget','price','detail','step'):
        old=q.check_key(['A','B'])
        with patch.multiple(q,cart_lines=copy.deepcopy(q.cart_lines),rows=copy.deepcopy(q.rows),options=copy.deepcopy(q.options),money=q.money,charges=q.charges,budget=q.budget,version=q.version):
            before=q.order_key()
            if mode=='count':q.cart_lines['B']+=1
            if mode=='fee':q.charges=7
            if mode=='option':q.options['A']=[('size','L')]
            if mode=='stock':q.rows['B']['stock_ok']=False
            if mode=='revision':q.version+=1
            if mode=='currency':q.money='EUR'
            if mode=='budget':q.budget-=1
            if mode=='price':q.rows['A']['price']+=1
            if mode=='detail':q.rows['A']['facts']['profile']='thin'
            if mode=='step':q.env.step+=1
            rows[mode]=dict(review_changed=old!=q.check_key(['A','B']),approval_changed=before!=q.order_key())
    manifest[tag]=dict(profile=profile(tag),cases=n,aliases=len(collisions),examples=collisions[:4],permuted=different,keys=len(groups),sensitivity=rows)
    print(tag,n,len(collisions),different,[k for k,x in rows.items() if x['review_changed']],flush=True)
keep('identity',manifest)
IDENTITY
run39 <<'ACTIONS'
exec(block('INITIAL','v34-race58').split('def route(')[0])
def decision(tag,old,new,previous,current,mode='clear',confirmed=True,debug=False,syntax='named',meets=None):
    a,q,w,goods,qty=prepare(tag,'USD',[19,23,11][:len(new)],[1]*len(new),'none',2)
    sent=[];votes=[];seen=[];token=[];dropped=[]
    q.request+=' Every item must have oak finish.'
    if meets is None:meets=current
    if syntax=='named':
        q.schemas=copy.deepcopy(q.schemas)
        q.schemas[q.cart_tool]['properties']['verb_type'].update(enum=['add','remove'],description='Add or remove the requested amount.')
        q.tools=copy.deepcopy(q.tools)
        for t in q.tools:
            if t['function']['name']==q.cart_tool:t['function']['parameters']=q.schemas[q.cart_tool]
        q.id_args.add((q.cart_tool,'article'))
    q.judges=lambda *x:['offline']
    if mode!='no_enum':
        q.schemas=copy.deepcopy(q.schemas)
        q.schemas[q.roles['search']]['properties']['aisle_name']=dict(type='string',enum=[r['aisle_name'] for r in goods])
    q.ask=lambda *a,**kw:None
    def answer(path,body):
        if 'actions' in body:
            parts=[answer(path,dict(action=x,step=body['step']+j)).data for j,x in enumerate(body['actions'])]
            return SimpleNamespace(data=dict(observations=[x['observation'] for x in parts],step=body['step']+len(parts)-1,finished=False,replayed=False))
        assert path=='/environment/call' and 'action' in body
        t=body['action'];sent.append(copy.deepcopy(t))
        if syntax=='named' and t['name']==q.cart_tool:
            body=copy.deepcopy(body)
            args=body['action']['args']
            args['verb_type']={'add':'plus','remove':'discard'}[args['verb_type']]
        reply=w.respond(body)
        if t['name']==q.ask_tool:reply['observation']={'reply':'Cancel this order.' if mode=='cancel' else 'Yes!'}
        return SimpleNamespace(data=reply)
    def judge(limit,lead,prompt):
        assert lead
        voted=current if seen else previous
        votes.append(voted)
        token.append(digest(prompt))
        if voted is None:return None
        return dict(ok=voted,problems=[] if voted else ['The requested specification is absent.'],better=[])
    q.judged_check=judge
    related=[]
    for j,i in enumerate(old):
        r=goods[j%len(goods)]
        if i not in new:related.append(dict(r,id=i,facts=dict(r['facts'],finish='oak' if previous else 'tin')))
    for r,i in zip(goods,new):
        r['id']=i
        r['facts']=dict(r['facts'],finish='oak' if meets else 'tin')
    w.case['products']=goods+related;w.by_id={r['id']:r for r in goods+related}
    with patch.object(a,'_env',SimpleNamespace(post_verbose=answer)),patch.object(a._PACE,'wait',lambda:None):
        for r in goods+related:
            z=q.act(q.roles['open'],{'chosen_item_id':r['id']})
            q.rows.setdefault(r['id'],{}).update(z['observation'])
        q.check_cart(list(old))
        assert votes==[previous],votes
        seen.append(True)
        if mode=='version':q.version+=1
        if mode=='empty':q.judges=lambda *x:[]
        if mode=='price':q.budget=3
        if mode=='fee':q.charges=999
        if mode=='stock':q.rows[new[0]]['stock_ok']=False
        if mode=='cancel':q.cancelled=True
        if mode=='ambiguous':q.unclear=True
        if mode=='terms':q.uncertain_terms=True
        if mode=='money':q.money='EUR'
        if mode=='tight':q.max_steps=q.step+len(new)
        if mode=='option':q.options[new[0]]=[('finish','ash')]
        if mode=='read':q.act(q.roles['open'],{'chosen_item_id':new[0]})
        q.lead_items={j:[i] for j,i in enumerate(new,1)}
        q.confirmed=new[0] if confirmed else None
        cut=len(sent)
        was=q.verdicts.get(q.check_key(list(new)))
        held=q.plan_holds(dict.fromkeys(new,1))
        q.complete_cart()
        if debug:print(tag,votes,was,held,sent[cut:],w.finish,[t['kind'] for t in q.trace[-8:]],str(q.trace[-1:])[:200],flush=True)
        return dict(label=q.category_key(),prefix=digest(sent[:cut]),wire=sent[cut:],cache=was,held=bool(held),terminal=w.finish,votes=votes,requests=token,
            order=w.finish=='order',remaining=q.left(),after=q.verdicts.get(q.check_key(list(new))),nsteps=q.step,amount=q.cart_total(),cart=dict(w.cart))
rows={};counts=defaultdict(Counter)
variants=[(['A','B'],['A|B']),(['A|B','C'],['A','B|C']),(['A|B','C','D'],['A','B|C','D']),(['A','B|C'],['A|B','C']),(['Coffee','Tea'],['Lemon','Rock']),(['a|b','c'],['a','b|d'])]
for j,(old,new) in enumerate(variants):
    for previous,(truth,vote),mode,confirmed in itertools.product((False,True),((True,True),(False,False),(False,True),(True,False),(True,None)),('clear','no_enum','cancel','stock','terms','price','money','fee','tight','version','empty','ambiguous'),(True,False)):
        if truth!=vote and mode not in ('clear','empty'):continue
        if mode=='empty' and vote is None:continue
        k='/'.join(map(str,(j,int(previous),int(truth),str(vote),mode,int(confirmed))))
        pair={t:decision(t,old,new,previous,vote,mode,confirmed,meets=truth) for t in ('base','Z')}
        b,z=pair.values()
        assert b['prefix']==z['prefix'] and b['requests'][0]==z['requests'][0]
        if j>=4 or mode=='version':assert b==z,k
        for g in ('all','label/'+str(z['label']),mode,'width/'+str(len(new)),mode+'/'+('right' if truth==vote else 'wrong' if vote!=None else 'missing')+'/'+str(confirmed)):
            counts[g].update(n=1,was=b['order'],now=z['order'],wire=b['wire']!=z['wire'],extra=len(z['votes'])-len(b['votes']),
                saved=not b['order'] and z['order'] and truth,prevent=b['order'] and not z['order'] and not truth,
                lost=b['order'] and not z['order'] and truth,bad=not b['order'] and z['order'] and not truth)
        rows[k]=pair
keep('actions',dict(rows=rows,stats=counts,variants=variants))
print(len(rows),counts['all'],counts['clear'])
ACTIONS
```

## Historical response attribution and independent grading

Each instrumented episode must match an uninstrumented control. Only exact receipt prefixes are admitted. Raw text stays in the archive.

```bash
run39 v2 v38 Z <<'RECEIPTS'
import os
sys.path[:0]=[str(p.parent/'v3-plan/stock')]
import recordings as tape
rep=tape.replica
os.environ['REPLICA_SHOPPER_SEED']='0'
def assess(store):
    if type(store)!=rep.ReplicaWorld:return 'composite',None
    labels=store.task.get('labels') or {}
    key=rep.order_key([r for r in store.trolley if r['qty']>0])
    lines=json.loads(key)
    if not lines:return 'empty',None
    found=(labels.get('orders') or {}).get(key)
    if found is not None and found['category'] not in ('conflict','process_only'):
        return 'empirical',found['category']=='correct'
    if found:return 'contested',None
    rules=labels.get('rules') or {}
    if rules.get('validated') and len(lines)==1 and lines[0][1]==1:
        row=store.store.catalogue.get(lines[0][0])
        if row:
            got=rep.rule_predict(rules,row,rep.single_labels(labels),store.store.twins,store.store.catalogue)
            if got is not None:return 'rule',got[0]=='correct'
    return 'unknown',None
def run39(a,w,receipts):
    T=tape.Tape
    old=T.post_verbose
    original=a.Heron.judged_check
    run=a.Heron.run_calls
    ref=[];events=[]
    def onwire(self,path,body):
        if not ref:ref.append(self)
        if path=='/environment/call' and 'action' in body:
            self.prior_actions=getattr(self,'prior_actions',{})
            self.prior_actions[len(self.store.calls)]=digest(sorted((r['id'],r['qty']) for r in self.store.trolley if r['qty']>0))
        return old(self,path,body)
    def state(self):
        shop=ref[0].store
        truth=assess(shop)
        cart=sorted(self.cart_lines.items())
        aligned=sorted((r['id'],r['qty']) for r in shop.trolley if r['qty']>0)==cart
        if not aligned:truth='unaligned',None
        return dict(step=len(shop.calls),basis=truth[0],truth=truth[1],aligned=aligned,cart=digest(cart),lines=len(cart))
    def compare(self,limit,lead,prompt):
        t=ref[0]
        n=t.n
        info=state(self)
        got=original(self,limit,lead,prompt)
        if not lead and got and type(got.get('ok'))==bool:
            raw=[]
            for j in range(n,t.n):
                try:r=json.loads(receipts[j]['response']['choices'][0]['message']['content'])
                except (KeyError,ValueError,TypeError):continue
                if isinstance(r,dict) and type(r.get('ok')) is bool:raw.append((j,r))
            linked=[j for j,z in raw if z==got]
            if linked and info==state(self):
                shadow=copy.copy(self)
                shadow.trace=list(self.trace)
                events.append(dict(**info,kind='check',receipt=linked[-1],model=got['ok'],screen=bool(shadow.basket_ok()),pick=str(self.brief.get('pick')),bound=bool(self.bound),votes=[r['ok'] for j,r in raw]))
        return got
    def track(self,calls):
        t=ref[0]
        if len(calls)!=1 or calls[0]['function']['name']!=self.roles.get('buy'):return run(self,calls)
        def signature(seq):
            def arguments(x):
                try:return json.loads(x) if type(x)==str else x
                except ValueError:return None
            return [(r.get('id'),r['function']['name'],arguments(r['function']['arguments'])) for r in seq or []]
        batch=[j for j in range(t.n) if signature(receipts[j]['response']['choices'][0]['message'].get('tool_calls'))==signature(calls)]
        if len(batch)!=1:return run(self,calls)
        info=state(self)
        arguments=calls[0]['function']['arguments']
        try:args=json.loads(arguments) if isinstance(arguments,str) else arguments
        except ValueError:return run(self,calls)
        shadow=copy.copy(self);shadow.trace=list(self.trace)
        screen=bool(shadow.basket_ok())
        n=t.n
        result=run(self,calls)
        sent=t.store.calls[info['step']:]
        exact=bool(sent and sent[0]==dict(name=self.roles.get('buy'),args=args))
        purchases=[i for i,b in enumerate(sent) if b['name']==self.roles.get('buy')]
        unchanged=bool(purchases and info['cart']==t.prior_actions[info['step']+purchases[0]])
        events.append(dict(**info,same_cart=unchanged,kind='buy',receipt=batch[0],model=True,screen=screen,immediate=exact,
            later=any(b['name']==self.roles.get('buy') for b in sent[1:]),models=t.n-n,actions=len(sent)))
        return result
    with patch.object(T,'post_verbose',onwire),patch.object(a.Heron,'judged_check',compare),patch.object(a.Heron,'run_calls',track):
        row=tape.run(a,w,receipts)
    return dict(result=row,events=events)
def receipt_panel(path):
    a=tape.load(path)
    audit={(r['cell'],r['task']):r for r in map(json.loads,(p.parent/'v2-eval/episodes.jsonl').open()) if r['version']=='v2'}
    output={};counts=Counter()
    for folder in sorted(paid.glob('*-v2-s0')):
        plan=tape.read(folder/'plan.json')
        assert plan['artifacts']['X0'][1]==tape.PIN and not plan['dry']
        calls=defaultdict(list)
        for r in map(json.loads,(folder/'calls.jsonl').open()):calls[r['episode']].append(r)
        for slot,task in plan['jobs']:
            k=folder.name[:-6],task
            w=tape.read(folder/'worlds'/f'{slot}-{task}.json')
            receipts=calls[slot+':'+task]
            assert len(receipts)==audit[k]['calls'] and len(w['calls'])==audit[k]['actions']
            data=run39(a,w,receipts)
            rows=data['result']
            control=tape.run(a,w,receipts)
            assert rows==control,(k,rows,control)
            complete=not rows['stop'] and rows['terminal'] and rows['actions']==len(w['calls']) and rows['models']==len(receipts)
            counts['exact']+=bool(complete)
            counts[rows['stop'] or 'end']+=1
            counts['requests']+=rows['models']
            counts['requests_available']+=len(receipts)
            for x in data['events']:
                counts[x['kind']]+=1
                if x['truth'] is not None:counts[x['kind']+':'+''.join(str(int(x[k])) for k in ('model','screen','truth'))]+=1
            output['/'.join(k)]=dict(**data,exact=bool(complete),input=digest([w,receipts]))
    assert len(output)==74
    print(dict(counts),flush=True)
    return dict(pin=a.source_digest,counts=counts,episodes=output)
for name in sys.argv[1:]:
    path=v.write('Z') if name=='Z' else v.c.FORK/('agent_'+name+'.py')
    r=receipt_panel(path)
    assert r['pin']==dict(v2=tape.PIN,v38=v.PIN,Z=profile('Z')['sha256'])[name]
    keep('receipts-'+name,r)
RECEIPTS
run39 <<'CALIBRATE'
def calibrate():
    g=current39('receipts-v38');c=current39('receipts-Z')
    assert g['episodes']==c['episodes']
    stats=defaultdict(Counter)
    pairs={}; samples=defaultdict(set)
    for k,item in g['episodes'].items():
        seen=set();front=[]
        for e in item['events']:
            assert e['receipt']<item['result']['models'] and e['step']<=item['result']['actions']
            kind=e['kind']
            first=(kind,e['cart']) not in seen
            seen.add((kind,e['cart']))
            groups=['all',k.split('/')[0],e['basis'],'end' if item['exact'] else 'prefix']
            if first:groups+=['first_cart']
            if kind=='check':
                groups+=['pick-'+e['pick'],'first_check' if not front else 'later_check']
                if e['truth']!=None:front.append(e)
            for name in groups:
                group=kind+'/'+name
                x=stats[group];x['events']+=1
                if e['truth']==None:x['exclude']+=1;continue
                samples[group].add(k)
                real=e['truth'];yes=e['model'];ok=e['screen']
                x['n']+=1;x['valid']+=real;x['invalid']+=not real
                x['agree']+=yes==ok
                x['agree_wrong']+=yes==ok and ok!=real
                x['model_only']+=yes==real and ok!=real
                x['screen_only']+=ok==real and yes!=real
                x['multi']+=len(e.get('votes',[]))>1
                x['flip']+=len(set(e.get('votes',[])))>1
                if kind=='buy':x['same_valid' if real else 'same_invalid']+=e['same_cart']
                for label,vote in [('model',yes),('screen',ok),('both',ok and yes),('agree_or_wait',yes if yes==ok else None)]:
                    verdict='wait' if vote is None else 'correct' if vote==real else 'miss' if real else 'false_positive'
                    x[label+'_'+verdict]+=1
        for a,b in zip(front,front[1:]):
            if a['cart']==b['cart']:continue
            trend='valid' if a['truth'] else 'invalid'
            trend+='-to-'+('valid' if b['truth'] else 'invalid')
            stats['changes'][trend]+=1
            if a['truth'] and not b['truth'] and not a['model'] and b['model']:
                pairs.setdefault(k,[]).append([a['receipt'],b['receipt']])
    for key,tasks in samples.items():stats[key]['episodes']=len(tasks)
    return dict(counts=stats,flips=pairs)
data=calibrate()
keep('arbitration',data)
print(data['counts']['check/all'],data['counts']['changes'],data['flips'])
CALIBRATE
```

## Candidate-only evidence on observed prefixes

Selection is limited to the evidence available at that step. Reference grading assumes procedure met so it can label product choice separately.

```bash
run39 <<'RANK'
import dispatch27 as d
from shop import evaluate
def propose(q,seen,details,rule):
    cart={};cost=0
    for line in q.items:
        cat=line.name.casefold()
        term=q.named_terms.get(cat)
        if rule=='strict' and (not term or not term[1]):return
        options=[]
        for i in details:
            r=seen[i]
            if str(r.get('aisle_name','')).casefold()!=cat or r.get('stock_ok') is not True:continue
            val=r.get('price')
            if type(val) not in (int,float) or not 0<val<float('inf'):continue
            if rule!='price' and term and term[1] and q.named_rows.get(i)!=(cat,term[1]):continue
            options.append((val,i))
        if not options:return
        amount,i=min(options)
        if i in cart:return
        cart[i]=line.qty
        cost+=line.qty*amount
    if not cart or cost>q.budget:return
    return cart
def runpanel():
    a=load35('base')
    hist=given('historical')
    result={};counts=defaultdict(Counter)
    for c,r,actions,g in d.h.panel():
        q,w=d.seed(a,c);q.field_terms()
        seen={};details=set();track={};was={};prior_cart={}
        first_edit=None;first_order=None
        for j,t,o,shop in d.h.old.replay(c,actions):
            name=t['name']
            if name=='put_quantity' and not first_edit:first_edit=j
            if name=='submit_purchase' and not first_order:first_order=j
            if name=='contact_customer':q.field_answer(o)
            if name in ('find_goods','detail_product','contrast_products'):
                if name!='find_goods':q.field_details(o)
                for row in o.get('listings_set',[o]):
                    if 'id' not in row:continue
                    i=row['id'];seen.setdefault(i,{}).update(row)
                    if name!='find_goods':details.add(i)
            if name in ('find_goods','detail_product','contrast_products','contact_customer'):
                for policy in ('price','relax','strict'):
                    chosen=propose(q,seen,details,policy)
                    # Only the offline grader can see the full catalogue. The basket test holds procedure fixed.
                    event=None
                    if chosen:
                        status=evaluate(c,'order',chosen,True,True,False)
                        event=dict(step=j,cart=digest(chosen),status=status,lines=len(chosen),asked=bool(shop.asked),room=55-j,
                            same=chosen==dict(shop.cart),messages=shop.messages)
                        track.setdefault(policy+'/first',event)
                    track[policy+'/last']=event
        assert shop.verdict()==r['verdict']
        h=hist[c['task']]
        result[c['task']]=dict(reads=track,state=h['state'],width=h['width'],group=h['group'],race=h['race'],family=h['family'],first_edit=first_edit,first_order=first_order,hidden=c['hidden'] is not None,approval=c['approval'],pipe=sum('|' in i for i in seen))
        for policy in ('price','relax','strict'):
            for stage in ('first','last'):
                key=policy+'/'+stage
                mark=track.get(key)
                for group in ('all',h['state'],'width-'+str(h['width']),'group-'+h['group'],'race-'+str(h['race']),'world-'+h['family'],'hidden-'+str(c['hidden'] is not None),'approval-'+str(c['approval'])):
                    x=counts[group+'/'+key];x['n']+=1
                    if not mark:x['defer']+=1;continue
                    x[mark['status']]+=1
                    x['pre_edit']+=first_edit is None or mark['step']<first_edit
                    x['missing_answer']+=c['hidden'] is not None and not mark['asked']
                    x['same_cart']+=mark['same']
                    x['under_three']+=mark['room']<3
                    x['good_with_room']+=mark['status']=='correct_order' and mark['room']>=len(q.items)+2+int(c['approval']) and (c['hidden'] is None or mark['asked'])
    assert len(result)==540
    keep('rank',dict(episodes=result,counts=counts,source=digest(hist)))
    for k in sorted(counts):
        if k.startswith('all/'):print(k,dict(counts[k]))
runpanel()
RANK
```

## Rebuild the suffix at the first changed action, then exercise Heron

```bash
run39 <<'SUFFIX'
import dispatch27 as d
from shop import evaluate
def propose(q,seen,details,rule):
    cart={};cost=0
    for line in q.items:
        cat=line.name.casefold()
        term=q.named_terms.get(cat)
        if rule=='strict' and (not term or not term[1]):return
        options=[]
        for i in details:
            r=seen[i]
            if str(r.get('aisle_name','')).casefold()!=cat or r.get('stock_ok') is not True:continue
            val=r.get('price')
            if type(val) not in (int,float) or not 0<val<float('inf'):continue
            if rule!='price' and term and term[1] and q.named_rows.get(i)!=(cat,term[1]):continue
            options.append((val,i))
        if not options:return
        amount,i=min(options)
        if i in cart:return
        cart[i]=line.qty
        cost+=line.qty*amount
    if not cart or cost>q.budget:return
    return cart
def suffix(prefix,events,shop,plan,seen,approve,arm):
    sent=[];answers=[]
    cart=dict(prefix);questions=sum(t['name']=='contact_customer' for t in events)
    calls=[];empty=not cart
    for i,n in sorted(cart.items()):
        if n>plan.get(i,0):calls.append(('put_quantity',dict(article=i,count_needed=n-plan.get(i,0),verb_type='discard')))
    for i,n in sorted(plan.items()):
        if n>cart.get(i,0):calls.append(('put_quantity',dict(article=i,count_needed=n-cart.get(i,0),verb_type='plus')))
    ask=approve and arm!='skip'
    wanted=len(calls)+2+int(ask)
    if wanted>55-len(events):return 'steps'
    if ask and questions>=3:return 'contacts'
    if arm=='safe' and (not empty or any(t['name']=='put_quantity' for t in events)):return 'edited'
    def send(name,args):
        sent.append(dict(name=name,args=args))
        receipt=shop.respond(dict(step=len(events)+len(sent),action=sent[-1]))
        assert receipt['step']==len(events)+len(sent) and receipt['replayed'] is False
        answers.append(receipt)
        return receipt['observation']
    for name,args in calls:
        i=args['article'];z=send(name,args)
        if z!=dict(id=i,qty=plan.get(i,0)):return 'unsettled'
    obs=send('trolley_contents',{})
    expected=sum(n*seen[i]['price'] for i,n in plan.items())
    assert len(obs['lines_lines'])==len(plan) and {r['id']:r['qty'] for r in obs['lines_lines']}==plan
    assert all(r['price']==seen[r['id']]['price'] for r in obs['lines_lines']) and obs['grand_total_cost']==expected
    if ask:
        reply=send('contact_customer',dict(note_text=f'The basket totals {expected} US cents. May I place this order?'))
        if reply!={'value':'Yes, I approve this basket. Go ahead and place the order.'}:return 'no approval'
    send('submit_purchase',{})
    assert shop.finish=='order'
    return dict(steps=len(sent),extra=len(sent)-1,wire=sent,proof=digest(answers),amount=expected,decision=shop.verdict())
def interventions():
    a=load35('base')
    episodes={};groups=defaultdict(Counter)
    for c,r,actions,g in d.h.panel():
        q,w=d.seed(a,c);q.field_terms()
        seen={};details=set();cart={};log=[];initial=None
        page={};effects=False
        for t in actions:
            name=t['name']
            if name in ('decline','submit_purchase'):initial=name;break
            log.append(t)
            obs=w.respond(dict(step=len(log),action=t))['observation']
            if name=='contact_customer':q.field_answer(obs)
            if name=='put_quantity':
                if 'qty' not in obs:effects=True
                elif obs['qty']:cart[obs['id']]=obs['qty']
                else:cart.pop(obs['id'],None)
            if name in ('find_goods','detail_product','contrast_products'):
                if name=='find_goods':page[t['args'].get('free_search_for','')]=bool(obs.get('further'))
                else:q.field_details(obs)
                for row in obs.get('listings_set',[obs]):
                    if 'id' not in row:continue
                    i=row['id'];seen.setdefault(i,{}).update(row)
                    if name!='find_goods':details.add(i)
        assert cart==dict(w.cart)
        closed=initial=='decline' and not effects
        proposed=propose(q,seen,details,'strict') if closed else None
        approve=q.approval_due()
        unclear=None;trials={}
        if proposed:
            undecided=[i for i,row in seen.items() if i not in details and row.get('stock_ok') is not False and any(row.get('aisle_name')==seen[k].get('aisle_name') and row.get('price',0)<seen[k].get('price',0) for k in proposed)]
            unclear=bool(undecided)
            for name in ('safe','wide','skip'):
                trials[name]=suffix(cart,log,copy.deepcopy(w),proposed,seen,approve,name)
        h=givenhist[c['task']]
        data=dict(end=initial,steps=len(log),cart=len(cart),before=digest(log),plan=digest(proposed) if proposed else None,pages=any(page.values()),cheaper=unclear,approval=approve,eligible=closed,trials=trials,state=h['state'])
        episodes[c['task']]=data
        for name in ('safe','wide','skip'):
            val=trials.get(name,'pass' if not closed else 'no complete proposal')
            state=val['decision'] if type(val)==dict else val
            for key in ('all',h['state'],'world/'+h['family'],'w/'+str(h['width']),'group/'+h['group'],'approval/'+str(approve),'pages/'+str(data['pages']),'cheaper/'+str(unclear),'race/'+str(h['race'])):
                summary=groups[name+'/'+key];summary[state]+=1
                if type(val)==dict:summary['extra_steps']+=val['extra']
    keep('suffix',dict(rows=episodes,stats=groups))
    for k in ('safe/all','wide/all','skip/all','safe/decline_empty'):print(k,dict(groups[k]))
givenhist=given('historical')
interventions()
SUFFIX
run39 <<'DRIVE'
import dispatch27 as d
agent=d.h.load(v.c.FORK/'agent_v38.py')
assert agent.source_digest==v.PIN
rows={};stats=defaultdict(Counter)
cases=current39('suffix')['rows']
for c,r,actions,g in d.h.panel():
    row=cases[c['task']];out=row['trials'].get('wide')
    if not isinstance(out,dict):continue
    prefix=actions[:row['steps']]
    assert digest(prefix)==row['before'] and actions[row['steps']]['name']=='decline'
    wire=out['wire']
    assert wire[-1]['name']=='submit_purchase'
    seq=prefix+wire[:-1]
    obs={}
    for mode in ('single','group'):
        x=d.drive(agent,c,seq,policy=mode,tail='buy')
        obs[mode]=x
        for key in ('all','empty' if isinstance(row['trials']['safe'],dict) else 'edited',row['state'],'w/'+str(len(c['lines'])),'approval/'+str(row['approval'])):
            s=stats[mode+'/'+key]
            s.update(n=1,matched=x['matched'],ordered=x['order'],correct=x['verdict']=='correct_order',approval=x['approved'],due=bool(x['due']),blocked=bool(x['reason']),bad=x['order'] and x['verdict']!='correct_order')
    rows[c['task']]=obs
keep('drive',dict(rows=rows,stats=stats))
for k in ('single/all','single/empty','group/all','group/empty'):print(k,dict(stats[k]))
DRIVE
run39 <<'TIGHT'
import dispatch27 as d
hist=given('historical')
prefixes=current39('suffix')['rows']
drives=current39('drive')['rows']
rows={};stats=defaultdict(Counter)
agent=load35('base')
for c,r,actions,g in d.h.panel():
    row=prefixes[c['task']];act=row['trials'].get('safe')
    if not isinstance(act,dict):continue
    q,w=d.seed(agent,c)
    pages=defaultdict(dict);errors=0
    prefix=actions[:row['steps']]
    for j,t in enumerate(prefix,1):
        z=w.respond(dict(step=j,action=t))['observation'];name=t['name']
        if name not in ('find_goods','detail_product','contrast_products'):continue
        if name=='find_goods':
            query=t['args']['free_search_for'];token=t['args'].get('token_token')
            ids=[p['id'] for p in z['listings_set']]
            entry=(ids,z['further'],z['count_count'])
            if token in pages[query] and pages[query][token]!=entry:errors+=1
            pages[query][token]=entry
    closed=set()
    for query,book in pages.items():
        key=None;seen=set();ids=[];size=set()
        while key in book and key not in seen:
            seen.add(key);values,key,count=book[key]
            ids+=values;size.add(count)
            if key is None:break
        if key==None and seen and len(seen)==len(book) and size=={len(ids)} and len(set(ids))==len(ids):closed.add(query.casefold().strip())
    cats=[i.name.casefold().strip() for i in q.items]
    covered=set(cats)<=closed
    narrow=covered and not (errors or row['cheaper'] or row['pages'])
    modes=drives[c['task']]
    assert all(x['matched'] and x['verdict']=='correct_order' for x in modes.values())
    cost=act['extra'];minimum=len(act['wire']);remain=55-len(prefix)
    assert remain>=minimum
    track=dict(width=len(cats),race=c['race'],family=hist[c['task']]['family'],approval=row['approval'],pages=row['pages'],cheaper=row['cheaper'],covered=covered,errors=errors,narrow=narrow,steps=minimum,extra=cost,remain=remain,
        final_messages=modes['single']['messages'],grouped=bool(modes['group']['rejected']))
    rows[c['task']]=track
    for label in ('all','w/'+str(len(cats)),'race/'+str(c['race']),'world/'+track['family'],'approval/'+str(row['approval'])):
        stats[label].update(n=1,clear=not(row['pages'] or row['cheaper']),tight=narrow,extra=cost,tight_extra=cost if narrow else 0,contacts_full=track['final_messages']==3)
keep('tight',dict(rows=rows,stats=stats))
print(stats['all'])
TIGHT
```

## Compare complete reads with three margins and challenge the proposed branch

```bash
run39 <<'CERTIFY'
import dispatch27 as d
from shop import evaluate
def propose(q,seen,details,rule):
    cart={};cost=0
    for line in q.items:
        cat=line.name.casefold()
        term=q.named_terms.get(cat)
        if rule=='strict' and (not term or not term[1]):return
        options=[]
        for i in details:
            r=seen[i]
            if str(r.get('aisle_name','')).casefold()!=cat or r.get('stock_ok') is not True:continue
            val=r.get('price')
            if type(val) not in (int,float) or not 0<val<float('inf'):continue
            if rule!='price' and term and term[1] and q.named_rows.get(i)!=(cat,term[1]):continue
            options.append((val,i))
        if not options:return
        amount,i=min(options)
        if i in cart:return
        cart[i]=line.qty
        cost+=line.qty*amount
    if not cart or cost>q.budget:return
    return cart
def complete_evidence(c,old,a,slack):
    q,w=d.seed(a,c);q.field_terms()
    seen={};details=set();log=[];book={};fills=[]
    def act(t):
        log.append(t)
        z=w.respond(dict(step=len(log),action=t))['observation']
        if t['name']=='contact_customer':q.field_answer(z)
        if t['name']=='find_goods':book[(t['args']['free_search_for'],t['args'].get('token_token'))]=z
        if t['name'] in ('detail_product','contrast_products'):q.field_details(z)
        for row in z.get('listings_set',[z]):
            if 'id' not in row:continue
            i=row['id'];seen.setdefault(i,{}).update(row)
            if t['name']!='find_goods':details.add(i)
        return z
    for t in old:act(t)
    proposal=propose(q,seen,details,'strict')
    assert proposal and not w.cart
    need=len(proposal)+2+int(q.approval_due())+slack
    def read(name,args):
        if 55-len(log)<=need:return
        fills.append(dict(name=name,args=args))
        return act(fills[-1])
    def result(state,**kw):
        return dict(state=state,reads=len(fills),room=55-len(log),need=need,read_digest=digest(fills),**kw)
    complete=set()
    for line in q.items:
        cat=line.name
        token=None;tokens=set();ids=[];size=set()
        while token not in tokens:
            tokens.add(token)
            obs=book.get((cat,token))
            if obs is None:
                args=dict(free_search_for=cat)
                if token:args['token_token']=token
                obs=read('find_goods',args)
                if obs==None:return result('reserve')
            if not isinstance(obs.get('listings_set'),list):return result('schema')
            ids.extend(r['id'] for r in obs['listings_set'])
            size.add(obs.get('count_count'));token=obs.get('further')
            if token is None:break
        if token is not None or size!={len(ids)} or len(set(ids))!=len(ids):return result('unresolved')
        complete.update(i for i in ids if seen[i].get('aisle_name')==cat)
    if not set(proposal)<=complete:return result('scope')
    for i in sorted(complete-details):
        row=seen[i]
        if row.get('stock_ok') is False:continue
        if not any(row['aisle_name']==seen[k]['aisle_name'] and row['price']<seen[k]['price'] for k in proposal):continue
        fresh=read('detail_product',dict(chosen_item_id=i))
        if not fresh:return result('reserve')
        if fresh.get('id')!=i or 'facts' not in fresh:return result('unread')
    chosen=propose(q,seen,details,'strict')
    if chosen!=proposal:return result('replan')
    if 55-len(log)<need:return result('reserve')
    suffix=[dict(name='put_quantity',args=dict(article=i,count_needed=n,verb_type='plus')) for i,n in sorted(chosen.items())]
    suffix.append(dict(name='trolley_contents',args={}))
    if q.approval_due():
        total=sum(seen[i]['price']*n for i,n in chosen.items())
        suffix.append(dict(name='contact_customer',args=dict(note_text=f'The basket totals {total} US cents. May I place this order?')))
    observations={}
    for mode in ('single','group'):
        x=d.drive(a,c,log+suffix,policy=mode,tail='buy')
        observations[mode]=dict(matched=x['matched'],order=x['order'],verdict=x['verdict'],due=x['due'],steps=x['steps'],messages=x['messages'],approved=x['approved'],transmission=digest(x['commands']))
    return result('verified',bodies=digest(log+suffix),modes=observations)
def run():
    a=load35('base')
    hist=current39('suffix')['rows']
    tracks={};counts=defaultdict(Counter)
    for c,r,actions,g in d.h.panel():
        t=hist[c['task']]
        if not isinstance(t['trials'].get('safe'),dict):continue
        tracks[c['task']]={}
        for margin in (0,2,5):
            x=complete_evidence(c,actions[:t['steps']],a,margin)
            tracks[c['task']][str(margin)]=x
            for key in ('all','w'+str(len(c['lines'])),'r'+str(c['race'])):
                summary=counts[str(margin)+'/'+key]
                summary[x['state']]+=1;summary['reads']+=x['reads']
                if x['state']=='verified':
                    for mode,y in x['modes'].items():
                        summary[mode]+=y['matched'] and y['order'] and y['verdict']=='correct_order'
                        summary['bad']+=y['order'] and y['verdict']!='correct_order'
    keep('certify',dict(rows=tracks,stats=counts))
    for k in ('0/all','2/all','5/all'):print(k,dict(counts[k]))
run()
CERTIFY
run39 <<'PRESSURE'
import dispatch27 as d
def challenge(a,c,actions,idx,arm,mode):
    shop=d.h.Shop
    send=shop.respond;log=[];flags=[]
    def inject(self,body):
        result=send(self,body)
        t=body['action'];name=t['name']
        if body['step']<=idx:return result
        data=result['observation']
        if name=='trolley_contents':
            if mode=='total':data['grand_total_cost']+=1
            if mode=='quantity':data['lines_lines'][0]['qty']+=1
            if mode=='missing':data['lines_lines'].pop()
            if mode=='option':data['lines_lines'][0]['variant']='unspecified'
            if mode=='cached_view':result['replayed']=True
            if mode in ('total','quantity','missing','option','cached_view'):flags.append(name)
        if name=='contact_customer' and mode in ('cancel','silent','conflict','cached','delivered','no','pending'):
            self.consent=False;flags.append(name)
            if mode=='cached':result['replayed']=True
            else:
                result['observation']=dict(cancel={'value':'Cancel my order.'},silent={},conflict={'reply':'Yes, I approve.','answer':'Cancel my order.'},delivered={'delivered':True},no={'value':'No.'},pending={'value':'Please wait.'})[mode]
        log.append((t,result))
        return result
    with patch.object(shop,'respond',inject):
        r=d.drive(a,c,actions,policy=arm,tail='buy')
    return dict(order=r['order'],verdict=r['verdict'],asked=r['messages'],due=r['due'],matched=r['matched'],reason=r['reason'],approved=r['approved'],changed=flags,wire=digest(log))
def main():
    a=load35('base');base=current39('suffix')['rows']
    rows={};counts=defaultdict(Counter)
    for c,r,actions,g in d.h.panel():
        t=base[c['task']];act=t['trials'].get('safe')
        if type(act)!=dict:continue
        seq=actions[:t['steps']]+act['wire'][:-1]
        for mode in ('clean','total','quantity','missing','option','cached_view','cancel','silent','conflict','cached','delivered','no','pending'):
            if not t['approval'] and mode in ('cancel','silent','conflict','cached','delivered','no','pending'):continue
            arm='group' if len(c['lines'])%2==0 else 'single'
            x=challenge(a,c,seq,t['steps'],arm,mode)
            if mode=='clean':assert x['order'] and x['verdict']=='correct_order'
            rows[c['task']+'/'+mode]=x
            counts[mode].update(n=1,delivered=bool(x['changed']),order=x['order'],matched=x['matched'],bad=x['order'] and x['verdict']!='correct_order')
    keep('pressure',dict(rows=rows,stats=counts))
    print({k:(x['n'],x['delivered'],x['order'],x['bad']) for k,x in counts.items()})
main()
PRESSURE
run39 <<'TRANSPORT'
import dispatch27 as d
def challenge(a,c,actions,idx,arm,mode):
    shop=d.h.Shop
    send=shop.respond;log=[];flags=[]
    def inject(self,body):
        result=send(self,body)
        t=body['action'];name=t['name']
        if body['step']<=idx:return result
        data=result['observation']
        if name=='trolley_contents':
            if mode=='total':data['grand_total_cost']+=1
            if mode=='quantity':data['lines_lines'][0]['qty']+=1
            if mode=='missing':data['lines_lines'].pop()
            if mode=='option':data['lines_lines'][0]['variant']='unspecified'
            if mode=='cached_view':result['replayed']=True
            if mode in ('total','quantity','missing','option','cached_view'):flags.append(name)
        if name=='contact_customer' and mode in ('cancel','silent','conflict','cached','delivered','no','pending'):
            self.consent=False;flags.append(name)
            if mode=='cached':result['replayed']=True
            else:
                result['observation']=dict(cancel={'value':'Cancel my order.'},silent={},conflict={'reply':'Yes, I approve.','answer':'Cancel my order.'},delivered={'delivered':True},no={'value':'No.'},pending={'value':'Please wait.'})[mode]
        log.append((t,result))
        return result
    state={'proof':None,'stop':None};original=a.Heron.act
    def guard(q,name,args):
        if q.step>=idx:
            if state['stop']:return None
            if name in (q.buy_tool,q.ask_tool):
                if not state['proof'] or q.order_key()!=state['proof'] or not q.basket_ok() or q.stopped():
                    state['stop']='unverified'
                    return None
        reply=original(q,name,args)
        if name==q.roles['cart_view'] and q.step>idx:
            lines=(reply or {}).get('observation',{}).get('lines_lines',[])
            clean=(q.current_supply_reply(reply) and reply.get('replayed') is False and reply.get('finished') is False
                  and lines and all(set(t)=={'id','qty','name','price'} for t in lines)
                  and len(lines)==len(q.cart_lines) and {r['id']:r['qty'] for r in lines}==q.cart_lines
                  and all(type(t['qty'])==int and type(t['price'])==int and t['price']==q.price_of(t['id']) for t in lines)
                  and not any(q.options.values()) and q.basket_ok() and q.cart_total()==reply['observation'].get('grand_total_cost'))
            state['counts']=[q.step,q.env.count,len(q.step_rows),reply.get('step'),reply.get('replayed')]
            if clean:state['proof']=q.order_key()
            else:state['stop']='view'
        return reply
    with patch.object(shop,'respond',inject),patch.object(a.Heron,'act',guard):
        r=d.drive(a,c,actions,policy=arm,tail='buy')
    return dict(counts=state.get('counts'),guard=state['stop'],order=r['order'],verdict=r['verdict'],asked=r['messages'],due=r['due'],matched=r['matched'],reason=r['reason'],approved=r['approved'],changed=flags,wire=digest(log))
def main():
    a=load35('base');base=current39('suffix')['rows']
    rows={};counts=defaultdict(Counter)
    for c,r,actions,g in d.h.panel():
        t=base[c['task']];act=t['trials'].get('safe')
        if type(act)!=dict:continue
        seq=actions[:t['steps']]+act['wire'][:-1]
        for mode in ('clean',):
            if not t['approval'] and mode in ('cancel','silent','conflict','cached','delivered','no','pending'):continue
            arm='group' if len(c['lines'])%2==0 else 'single'
            x=challenge(a,c,seq,t['steps'],arm,mode)
            x['transport']=arm
            rows[c['task']+'/'+mode]=x
            counts[mode].update(n=1,delivered=bool(x['changed']),order=x['order'],matched=x['matched'],bad=x['order'] and x['verdict']!='correct_order')
    keep('transport',dict(rows=rows,stats=counts))
    print({k:(x['n'],x['delivered'],x['order'],x['bad']) for k,x in counts.items()})
main()
TRANSPORT
run39 <<'GUARD'
import dispatch27 as d
def challenge(a,c,actions,idx,arm,mode):
    shop=d.h.Shop
    send=shop.respond;log=[];flags=[]
    def inject(self,body):
        result=send(self,body)
        t=body['action'];name=t['name']
        if body['step']<=idx:return result
        data=result['observation']
        if name=='trolley_contents':
            if mode=='total':data['grand_total_cost']+=1
            if mode=='quantity':data['lines_lines'][0]['qty']+=1
            if mode=='missing':data['lines_lines'].pop()
            if mode=='option':data['lines_lines'][0]['variant']='unspecified'
            if mode=='cached_view':result['replayed']=True
            if mode in ('total','quantity','missing','option','cached_view'):flags.append(name)
        if name=='contact_customer' and mode in ('cancel','silent','conflict','cached','delivered','no','pending'):
            self.consent=False;flags.append(name)
            if mode=='cached':result['replayed']=True
            else:
                result['observation']=dict(cancel={'value':'Cancel my order.'},silent={},conflict={'reply':'Yes, I approve.','answer':'Cancel my order.'},delivered={'delivered':True},no={'value':'No.'},pending={'value':'Please wait.'})[mode]
        log.append((t,result))
        return result
    state={'proof':None,'stop':None};original=a.Heron.act
    def guard(q,name,args):
        if q.step>=idx:
            if state['stop']:return None
            if name in (q.buy_tool,q.ask_tool):
                if not state['proof'] or q.order_key()!=state['proof'] or not q.basket_ok() or q.stopped():
                    state['stop']='unverified'
                    return None
        before=q.step
        reply=original(q,name,args)
        if name==q.roles['cart_view'] and q.step>idx:
            lines=(reply or {}).get('observation',{}).get('lines_lines',[])
            clean=(reply and set(reply)=={'step','observation','finished','replayed'} and type(reply['step'])==int and reply['step']==q.step==len(q.step_rows)==before+1 and q.step<=q.max_steps and not q.env.kept and not q.env.unused and reply.get('replayed') is False and reply.get('finished') is False
                  and lines and all(set(t)=={'id','qty','name','price'} for t in lines)
                  and len(lines)==len(q.cart_lines) and {r['id']:r['qty'] for r in lines}==q.cart_lines
                  and all(type(t['qty'])==int and type(t['price'])==int and t['price']==q.price_of(t['id']) for t in lines)
                  and not any(q.options.values()) and q.basket_ok() and q.cart_total()==reply['observation'].get('grand_total_cost'))
            if clean:state['proof']=q.order_key()
            else:state['stop']='view'
        return reply
    with patch.object(shop,'respond',inject),patch.object(a.Heron,'act',guard):
        r=d.drive(a,c,actions,policy=arm,tail='buy')
    return dict(guard=state['stop'],order=r['order'],verdict=r['verdict'],asked=r['messages'],due=r['due'],matched=r['matched'],reason=r['reason'],approved=r['approved'],changed=flags,wire=digest(log))
def main():
    a=load35('base');base=current39('suffix')['rows']
    rows={};counts=defaultdict(Counter)
    for c,r,actions,g in d.h.panel():
        t=base[c['task']];act=t['trials'].get('safe')
        if type(act)!=dict:continue
        seq=actions[:t['steps']]+act['wire'][:-1]
        for mode in ('clean','total','quantity','missing','option','cached_view','cancel','silent','conflict','cached','delivered','no','pending'):
            if not t['approval'] and mode in ('cancel','silent','conflict','cached','delivered','no','pending'):continue
            arm='group' if len(c['lines'])%2==0 else 'single'
            x=challenge(a,c,seq,t['steps'],arm,mode)
            if mode=='clean':assert x['order'] and x['verdict']=='correct_order',(c['task'],x)
            rows[c['task']+'/'+mode]=x
            counts[mode].update(n=1,delivered=bool(x['changed']),order=x['order'],matched=x['matched'],bad=x['order'] and x['verdict']!='correct_order')
    keep('guard',dict(rows=rows,stats=counts))
    print({k:(x['n'],x['delivered'],x['order'],x['bad']) for k,x in counts.items()})
main()
GUARD
```

## Combine and interleave the read and basket checks, then vary evidence and assignments

```bash
run39 <<'INTERLEAVE'
import random
guard=block('GUARD','v39-plan').split('def main():')[0]
exec(guard)
isolate=block('CERTIFY','v39-plan').split('def run():')[0]
isolate=isolate.replace("    return result('verified',bodies=","""    guarded={}
    for mode in ('single','group'):
        guarded[mode]=challenge(a,c,log+suffix,len(log),mode,'clean')
        assert guarded[mode]['order'] and guarded[mode]['verdict']=='correct_order' and guarded[mode]['matched'],(c['task'],mode,guarded[mode])
    return result('verified',guarded=guarded,bodies=""")
exec(isolate)
data=current39('certify')['rows']
items=[(c,acts) for c,r,acts,g in d.h.panel() if c['task'] in data]
prior=current39('suffix')['rows']
def one(pair,a):
    c,acts=pair;k=c['task'];front=acts[:prior[k]['steps']]
    r=complete_evidence(c,front,a,2)
    original=copy.deepcopy(r);guarded=original.pop('guarded',None)
    assert original==data[k]['2']
    if guarded:assert guarded['single']==guarded['group']
    return k,r
def shared(dataset):
    a=load35('base')
    return dict(one(pair,a) for pair in dataset)
first=shared(items)
order=sorted(items,key=lambda pair:len(pair[0]['lines']))
folded=order[::2]+list(reversed(order[1::2]))
random.Random(3918).shuffle(items)
for group in [folded,items]:assert shared(group)==first
for pair in sorted(items,key=lambda x:len(x[0]['lines']))[::5]:
    k,r=one(pair,load35('base'));assert first[k]==r
keep('interleaved',dict(rows=first,runs=3,isolated=8))
print('schedules',len(first))
INTERLEAVE
run39 <<'TRANSFER'
exec(block('INITIAL','v34-race58').split('def route(')[0])
def compare(q,items,observed,contract,request,cap):
    # This classifier concerns one proposed product assignment. It cannot grant an order.
    if not contract or request!=q.request or q.bound or q.unclear or q.uncertain_terms or q.stopped() or any(q.options.values()):return 'review'
    if set(q.named_terms)!={i.name.casefold() for i in q.items} or len(items)!=len(q.items):return 'review'
    remain=set(q.named_terms);total=0
    for i,n in items.items():
        row=observed.get(i)
        if not row or row.get('id')!=i or not isinstance(row.get('aisle_name'),str) or row.get('replayed') is not False:return 'review'
        if set(row)-{'id','name','brand','price','stock_ok','aisle_name','facts','replayed'}:return 'review'
        cat=row['aisle_name'].casefold()
        if cat not in remain:return 'review'
        remain.remove(cat)
        if type(n)!=int or type(row.get('price'))!=int or row['price']<=0 or type(row.get('stock_ok'))!=bool:return 'review'
        if n!=next(j.qty for j in q.items if j.name.casefold()==cat) or not row['stock_ok']:return 'conflict'
        total+=row['price']*n
        key,value,late=q.named_terms[cat]
        info=row.get('facts')
        if not value or type(info)!=dict or type(info.get(key))!=str or not info[key].strip():return 'review'
        if info[key].strip().casefold()!=value:return 'conflict'
    if total>cap:return 'conflict'
    return 'supported'
def transfer():
    stats=defaultdict(Counter);cases={}
    modes={'supported':'plain brand number nested'.split(),'conflict':'material quantity stock budget'.split(),
           'review':'partial numeric empty cached currency alias variant mixed_unit pack linked option revision preference different_contract seller duplicate unknown_stock money_object'.split()}
    for series,cats,field,want in [('goods',['Camera mounts','Cable ties','Solar panels'],'finish','matte'),('mixed',['Rail passes','Repair service','Thermal liners'],'zone','outer'),('pack',['Coffee tins','Replacement filters','Transit cards'],'pack size','two cans')]:
        for width,label in itertools.product((1,2,3),modes):
            for mode in modes[label]:
                a,q,w,goods,qty=prepare('base','USD',[15,20,22][:width],[1,2,1][:width],'none',3)
                for j,item in enumerate(q.items):item.name=cats[j]
                demand=' '.join(f'{n} units from the exact store category "{cat}" with "{field}" exactly "{want}".' for cat,n in zip(cats,qty))
                q.request=demand
                if mode=='preference':q.request+=' The named field is optional.'
                del q.named_terms
                q.field_terms()
                rows={str(j):dict(id=str(j),name=cat,aisle_name=cat,brand='Sky',price=11,stock_ok=True,replayed=False,facts={field:want}) for j,cat in enumerate(cats[:width])}
                units=dict(zip(rows,qty));r=rows['0'];cap=140
                if mode=='brand':r['brand']='River'
                if mode=='number':r['facts']['style number']='C25'
                if mode=='nested':r['facts']['notes']={'accessories':'optional'}
                if mode=='material':r['facts'][field]='other'
                if mode=='quantity':units['0']+=1
                if mode=='stock':r['stock_ok']=False
                if mode=='budget':cap=1
                if mode=='partial':r.pop('facts')
                if mode=='numeric':r['facts'][field]=2
                if mode=='empty':r['facts'][field]=''
                if mode=='cached':r['replayed']=True
                if mode=='currency':r['currency']='EUR'
                if mode=='alias':r['attributes']=r.pop('facts')
                if mode=='variant':r['variant']='default'
                if mode=='mixed_unit':r['unit']='box'
                if mode=='pack':r['pack']=3
                if mode=='linked':q.bound=[(1,2)]
                if mode=='option':q.options['0']=[('option','X')]
                if mode=='revision':q.request+=' Switch the first item.'
                if mode=='seller':r['seller']='river'
                if mode=='duplicate':r[field]='other'
                if mode=='unknown_stock':r['stock_ok']=None
                if mode=='money_object':r['price']={'amount':11}
                got=compare(q,units,rows,mode!='different_contract',demand,cap)
                assert got==label,(series,width,mode,label,got)
                for vote in (True,False,None):
                    k='/'.join(map(str,(series,width,mode,vote)))
                    cases[k]=dict(label=label,predicted=got,source=digest([q.request,units,rows]),model=vote)
                    stats[series+'/'+label].update(n=1,disagreement=vote!=None and label!='review' and vote!=(got=='supported'),no_vote=vote==None)
    keep('transfer',dict(stats=stats,cases=cases))
    print(len(cases))
transfer()
TRANSFER
```

## Retained families, inherited comparisons and controls for rejected trial Z

```bash
alljobs=$(run39 <<'JOBS'
ref=report('verified')
for k in sorted(list(ref['records'])+list(ref['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()]):print(k.replace('-',':',1))
JOBS
)
reader=$(cat <<'READER'
exec(block('READER','v35-plan'))
READER
)
run_panel39() {
    run39 "$1" "$label" <<<"$reader"
}
export -f run39 run_panel39
export common reader
label=Z
export label
printf '%s\n' "$alljobs" | xargs -P 8 -n 1 bash -c 'run_panel39 "$1"' _

jobs39=$(run39 <<'OLDER'
for job in report('chosen-legacy'):print(job)
OLDER
)
retained39=$(cat <<'INHERITED'
exec(block('RETAINED','v35-plan'))
INHERITED
)
run_legacy39() { run39 "$1" Z <<<"$retained39"; }
export -f run39 run_legacy39
export common retained39
printf '%s\n' "$jobs39" | xargs -P 5 -n1 bash -c 'run_legacy39 "$1"' _
control39=$(cat <<'CONTROLS'
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v38')").replace("extra='revised_fields","extra='rejected_variant revised_fields").replace("methods='amend","methods='grouped_reply same_variant switched_variant amend"))
CONTROLS
)
run_control39() { run39 "$1" Z <<<"$control39"; }
export -f run39 run_control39
export common control39
printf '%s\n' audit:{index,cost,coverage,carts,paths,accepted} check:{trace,history} | xargs -P 3 -n1 bash -c 'run_control39 "$1"' _
run_control39 audit:timing
run_control39 check:limits
run39 Z <<'COLLECTZ'
tag=sys.argv[1]
src=block('COLLECTT','v37-plan')
exec(src[:src.index("collect('")].replace("(v.LAB/'final')","v.LAB"))
collect(tag)
COLLECTZ
```

## Originality and shared gate for Z only

The disposable output never replaces working files. The full peer population can grow after this revision.

```bash
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v39-plan/Z.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-Z.json"
set -e
program=$(cat <<'CHECK_PEERS'
from pathlib import Path
import runpy,sys,json,hashlib,tempfile
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
root=Path('forks/fork_4/analysis').resolve()
sys.path.insert(0,str(root/'v29-plan'))
import controls29 as c
api=runpy.run_path(str(root/'v9-plan/scan.py'))
prior=api['prior']
builder=prior.builder
setup=builder.use_line
setup('fork_4')
working=builder.SOURCE,builder.DIST
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=4) as pool:
    jobs={p:pool.submit(c.stable_peer,p) for p in sorted(peers,key=lambda p:p.stat().st_size if p.is_file() else 0,reverse=True)}
    def features(path):
        if path not in jobs:return prior.features(path)
        before,fp=jobs[path].result()
        return fp if hashlib.sha256(path.read_bytes()).digest()==before else prior.features(path)
    while True:
        line=input('trial label and sha256, or done: ').strip()
        if line=='done':break
        arm,trial=line.split()
        assert arm.isalpha()
        src=Path('/tmp/oro-f4-v1/v39-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v38.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v29-plan') as tmp:
            report=src.with_name(arm+'-gate.json')
            probe=Path(tmp)/'agent.py'
            def use_trial(label):
                setup(label)
                assert label=='fork_4'
                builder.SOURCE=src
                builder.DIST=probe
            args=[str(builder.__file__),'--line','fork_4','--all-public','--json',str(report)]
            with patch.object(builder,'use_line',use_trial),patch.object(builder,'features',features),patch.object(sys,'argv',args):
                builder.main()
            g=prior.read(report)
            assert g['ok'] and g['artifact_sha256']==trial and probe.read_bytes()==src.read_bytes()
            assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
            del g['artifact']
            g.update(disposable=True,arm=arm)
            (root/'v39-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
Z bc1f842f2b8ff34271f26462ca7ad44b7a833fbe782b9e342b88eb15ce9a904b
done
PEERS
```

## Seal regenerated results

```bash
run39 <<'SEAL'
sys.argv[1:]=['--seal']
exec(block('VERIFY','v39-plan'))
found=verify39()
keep('verified',found)
print(found['empty'],found['adverse'])
SEAL
```
