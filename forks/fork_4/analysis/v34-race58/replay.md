# Offline reproduction for the Race 58 review

Run the first two Bash blocks together from private/oro at this study revision for the stored-data audit. This also verifies the [original v34 evidence](../v34-plan/replay.md) before comparing the proposed additions. For full regeneration use the first block and blocks three onward in a disposable checkout with the same local development history, simulation inputs and peer inventory. The commands write to this analysis folder and a temporary directory. They load only local fork builds and controlled fixtures. No live model, private API, paid service or submission is used.

The raw units and response words are evidence for diagnosis. Real actions are never continued past a changed request. The controlled stores use fixed policies and are evaluated separately. The temporary directory named `selected` and `selected-scan.json` are the second experiment's work paths. The actual implementation decision remains QI.

## Definitions

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v34-race58
baseplan=forks/fork_4/analysis/v34-plan
race=winners/research/race58-2026-12-19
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
v.BASE='9664beb403a54d5897ce8f5b18b60aff5e3f5794'
v.PIN='bb8755ebbc554e2e62f0c48e377e67da2c4bbc7be5d9da720470f08e1e6a6a3a'
v.LAB=Path('/tmp/oro-f4-v1/v34-race58')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v34-plan'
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
    raw=v.c.git(v.BASE,'agent_v33.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent.py','dist/agent.py','agent_v33.py'))
    return raw.decode()
v.base=base
lab=work.parent/'v34-race58'
edits=json.loads((work/'trials.json').read_text())|json.loads((lab/'trials.json').read_text())
race=Path('winners/research/race58-2026-12-19')
def emit(k,data):(lab/'out'/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def given(k):return json.loads((lab/'out'/(k+'.json')).read_bytes())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            for old,new in edits[a]:s=v.swap(s,old,new)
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
COMMON
)
verify=$(cat <<'VERIFY'
import subprocess
spec=cache(profile)
frozen=currentref()
prior=report('verified')
assert v.BASE=='9664beb403a54d5897ce8f5b18b60aff5e3f5794'
assert prior['candidate']==spec('QI') and prior['base']==spec('base')
assert spec('QI')['sha256']=='a24724bcd7ef687d05240435938098128dc3e8c3022d6b56b049f6e3763e6143'
assert spec('QIS')['sha256']=='01c12f4fd08eab10032cd80ae7e569a2ca35aa49b8bd4389ceb2b2234922b3f8'
assert spec('QIV')['sha256']=='83a1f7137086ad8720a9a6b44140388195183c52b67dd12ffa71d59d6dcbbbfd'
race_commit='e18a8f0bb3b115d7615de8522d105ad30ac99bca'
plan_commit='1be645a69b07c43670431fa145f9669e25707765'
for commit,paths in [(race_commit,[str(race)]),(plan_commit,['forks/fork_4/analysis/v34-plan']),
    (v.BASE,['forks/fork_4/'+x for x in ('agent.py','dist/agent.py','agent_v33.py','agent_v33.json','dist/gate-v33.json','analysis/v33-build')])]:
    subprocess.run(['git','diff','--exit-code',commit,'--',*paths],check=True)
raw=json.loads((race/'summary.json').read_text())
for file,sha in raw['source']['sha256'].items():assert hashlib.sha256((race/file).read_bytes()).hexdigest()==sha
assert raw['source']['field_items']==25560 and raw['source']['versions']==142 and raw['source']['responses']==792
market=given('market');e=given('episodes');c=market['cohorts']
assert len(e)==180 and len(market['paired'])==90 and sum(x['passes'] for x in market['paired'].values())==12
assert c['all']['verdicts']==dict(passed=12,process_requirement_missed=36,not_the_best_option=7,request_not_met=2)
assert [c['all'][k] for k in ('declines','unfinished','matched_declines','matched_validator','declined_seen','declined_no_write')]==[122,1,12,4,78,44]
assert c['top']['n']==12 and c['top']['matched_declines']==9 and c['top']['verdicts']=={'passed':2}
assert c['multi']['verdicts']['process_requirement_missed']==33 and c['multi']['placed']==39
assert c['solved']['n']==76 and c['solved']['declines']==38
assert c['compound']['tasks']==19 and c['compound']['declines']==28 and c['compound']['matched_declines']==8
assert {k:v['n'] for k,v in c['compound_by_status'].items()}==dict(one_read=8,stable_reread=10,later_edit=4,later_different=3,no_confirming_prior=3)
assert c['compound_by_status']['stable_reread']['matched_declines']==4
assert sum(r['n'] for r in market['older'].values())==1080 and sum(r['n'] for r in market['paid_by_race'].values())==540
assert sum(bool(r['split']) for r in e.values() if r['distinct']>1 and r['verdict']=='process_requirement_missed' and r['finish']=='placed_order')==2
assert c['no_retry']['n']==14 and c['no_retry']['verdicts']['passed']==2
paired=market['paired']['t-dd0824575a']
a,b=[e[i] for i in paired['ids']]
assert paired['same_final'] and a['quotes'][0]['amount']==b['quotes'][0]['amount']==518
assert a['quotes'][0]['reply']==b['quotes'][0]['reply'] and {a['verdict'],b['verdict']}=={'request_not_met','not_the_best_option'}
q=given('questions')
assert len(q)==64 and all(t['base']==t['QI']==t['QIS'] for t in q.values())
assert [sum(bool(t['base'][k]) for t in q.values()) for k in ('queued','sent')]==[32,16]
assert sum(t['force']['short'] and not t['base']['short'] for t in q.values())==6
roundtrip=given('roundtrip')
assert roundtrip['v11']['notice']==roundtrip['base']['notice']==roundtrip['QI']['notice']
assert sum(not t['quote_matches'] for t in roundtrip['base']['notice'])==10
assert roundtrip['B']['rows']['usd-cents/8']['major'] and not roundtrip['QI']['rows']['usd-cents/8']['major']
assert all(not x['higher'] and not x['foreign'] for a in roundtrip.values() for x in a['rows'].values())
def reconstruct(section,arm):
    z=given(section)['arms']
    return z['base']['rows']|z[arm]['rows']
counts={}
for f in sorted((lab/'out').glob('*.json')):
    if not f.stem.startswith(('panel-','pilot-','verified-')):continue
    data=given(f.stem);table=data['arms'];before=table['base']['rows']
    assert set(before)==set(data['inputs']) and table['QI']['digest']==table['base']['digest']
    counts[f.stem]=dict(n=len(before))
    for label,t in table.items():
        rows=before|t['rows']
        assert t['profile']==spec(label) and digest(rows)==t['digest'] and before.keys()==rows.keys()
        z=Counter()
        for i,x in rows.items():
            for key in ('told','due','order','consent','stop','done','gate','calls','messages','steps'):
                z[key]+=x[key]
            z['new_order']+=bool(x['order'] and not before[i]['order'])
            z['lost']+=bool(not x['order'] and before[i]['order'])
            z['new_told']+=bool(x['told'] and not before[i]['told'])
            z['changed_text']+=x['sent']!=before[i]['sent']
            z['soft']+=bool(x['soft'])
        assert z==t['totals'],(f.stem,label)
        counts[f.stem][label]=dict(z,verdicts=dict(Counter(y['verdict'] for y in rows.values() if y['order'])))
assert sum(x['n'] for k,x in counts.items() if k.startswith('verified-'))==639
assert counts['verified-approval']['QIS']['verdicts']=={'correct_order':4,'approval_missing':6}
assert counts['verified-evidence']['QIS']['order']==19
assert counts['verified-contacts']['QIS']['order']==16 and counts['verified-temporal']['QIS']['order']==0
assert all(not x['order'] for x in reconstruct('verified-temporal','QIS').values())
assert [counts['verified-units'][k]['order'] for k in ('QI','QIV','QIS')]==[15,15,39]
boundary=given('evidence-boundary')
for n in range(1,4):
    assert len({boundary['data'][str(n)+'/'+flag]['snapshot'] for flag in ('required','none','unseen')})==1
for key,r in boundary['data'].items():
    row=reconstruct('verified-pressure','QIS')[key]
    assert row['actions']==r['outgoing'] and row['verdict']==r['verdict']
assert boundary['counts']['current']==dict(correct_order=14,approval_missing=3,not_cheapest=6,question_missing=3)
assert boundary['counts']['one_duty']==dict(correct_order=12,not_cheapest=3,question_missing=3)
assert counts['verified-pressure']['QIS']['verdicts']==boundary['counts']['current']
assert counts['verified-pressure']['QI']['order']==0
receipts=given('receipts')
assert len(receipts['results'])==258 and not any('v11' in x for x in receipts['results'].values())
for tool,n in [('addItem',46),('stash_selection',149),('bagList',63)]:
    z=receipts['counts'][tool]
    assert z['nonempty']==z['arithmetic']==n
    for arm in ('v11','base','QI'):
        assert z[arm+'/given']==z[arm+'/absent']==n
        assert not any(z[arm+'/'+tag] for tag in ('plus','partial','unbound'))
for item in receipts['results'].values():
    tab=item['rows']
    assert tab['given']['payable']==tab['given']['total']==item['amount'] and tab['given']['known'] and tab['given']['same']
    assert tab['absent']['known'] and tab['absent']['payable'] is None
    assert not any(tab[tag]['known'] for tag in ('plus','partial','unbound'))
legacy_code=block('VERIFY','v34-plan')
exec(legacy_code[legacy_code.index('def verify_legacy'):legacy_code.index("verify_legacy('DI','trial')")].replace("legacy=report(k+'-legacy')","legacy=given(k+'-legacy')"))
test=legacy_code[legacy_code.index('def control(label,kind):'):legacy_code.index("checks=control(arm,'chosen')")]
test=test.replace("def run(k):return report(kind+'-'+k)","bundle=given(kind+'-controls')\n    def run(k):return bundle[k]")
test=test.replace("gate=report('scan' if label=='DI' else 'chosen-scan')","gate=given('scan' if label=='QIV' else 'selected-scan')")
assert "bundle=given" in test and "gate=given" in test
exec(test)
checks={}
for trial in ['QIV','QIS']:
    records=given(trial+'-rows')
    assert set(records)==set(prior['records'])|set(prior['independent']) and len(records)==139
    for k,item in records.items():
        ref=prior['records'][k]['selected'] if k in prior['records'] else report(k)['QI']['digest']
        assert item['expected']==item['digest']==ref and all(item[r]==v for r,v in spec(trial).items())
    assert sum(x['n'] for x in records.values())==17455
    verify_legacy(trial,trial)
    checks[trial]=dict(rows=len(records),candidate=spec(trial),**control(trial,trial))
evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((lab/'out').glob('*.json')) if f.name!='verified.json'}
print(json.dumps(dict(freeze=v.BASE,base=spec('base'),study=plan_commit,race_source=race_commit,evidence=evidence,
    inputs=raw['source']['sha256'],trials=hashlib.sha256((lab/'trials.json').read_bytes()).hexdigest(),cohorts=c,checks=checks,
    selection='QI',candidate=spec('QI'),panels=counts,deferred=['V','S','A','B','T'],installed=False,paid=False,submitted=False,release='hold'),indent=2,sort_keys=True))
VERIFY
)
run_study() {
    local code
    code=$(cat)
    python3 -IB -c "$common
$code" "$@"
}
```

## Check stored data

```bash
awk '/^```bash/{n++; f=1; next} /^```$/{f=0; next} f && n<=2' "$baseplan/replay.md" | bash
run_study <<<"$verify" | cmp - "$plan/out/verified.json"
```

## Recompute market evidence

```bash
python3 -IB "$race/analyze.py"
python3 -IB "$race/fork4_probe.py" >/dev/null
imports=$(cat <<'IMPORTS'
import json,csv,lzma,re,itertools,copy
from collections import Counter,defaultdict
from types import SimpleNamespace
def table(file):return list(csv.DictReader(file.read_text().splitlines()))
def bodies(file):
    with lzma.open(file,'rt') as f:
        for line in f: yield json.loads(line)
def sumlines(ob):
    return sorted([[t['catalog_pid'],t['qty_total'],t['unit_price']] for t in ob['selection_items']])
def count(values):return dict(Counter(values))
def unit(x):
    m=re.fullmatch(r'The order total is ([0-9]+(?:\.[0-9]+)?) (.+)\.',x or '',re.I)
    return (float(m[1]),m[2]) if m else (None,None)
def groups(xs,key):
    result=defaultdict(list)
    for x in xs:result[key(x)].append(x)
    return result
split=r"one (?:question|at a time|thing at a time)|separately|split (?:them|those|these)|too many (?:at|in)|space them out|one by one|first bit|stack them|one (?:thing|bit|part|query|point|matter) (?:first|at|per)|one .{0,16} at a time"
def signal(x):return bool(re.search(split,x or '',re.I))
IMPORTS
)
market=$(cat <<'MARKET'
data=table(race/'episodes.csv')
episodes={r['url'].split('/')[-2]:r for r in data}
tasks={r['task']:r for r in table(race/'tasks.csv')}
assert len(data)==len(episodes)==792 and len(tasks)==90 and sum(int(t['field_passes']) for t in tasks.values())==3106
assert len([t for t in tasks.values() if int(t['field_passes'])])==38
own={};conversations={};exposure=defaultdict(list);variants=defaultdict(list)
for b in bodies(race/'feedback.jsonl.xz'):
    eid=b['episode_result_id'];r=episodes[eid];world=r['world'][2:6]
    assert b['query'] is None and b['task_id']==r['task']
    talks=[];bag=[];writes=[];memos=[];markers=[]
    for j,g in enumerate(b['interaction'],1):
        for c in g['calls']:
            o=c['observation']
            if isinstance(o,dict):
                if any(o.get(k) for k in ('nadohe','najina','pekovu')):markers.append(j)
                o=next((o[k] for k in ('nigeva','gedo','novu') if k in o),o)
            if c['tool_name']=='bagList' and isinstance(o,dict) and 'cart_amount_due' in o:
                lines=sumlines(o);amount=o['cart_amount_due']
                bag.append(dict(step=j,total=amount,lines=lines,consistent=amount==sum(n*p for _,n,p in lines)))
            if c['tool_name'] in ('holdItem','addItem','stash_selection'):writes.append(j)
        if g['message']:
            n,u=unit(g['message'])
            talks.append(dict(step=j,question=g['message'],reply=g['shopper_message'],amount=n,unit=u,split=signal(g['shopper_message'])))
    if r['agent'] in ('fork4','train','SPAIN'):
        variants[r['agent']].append((world,r['result'],r['verdict'],len(json.loads(r['cart'])),any(z['split'] for z in talks),r['task']))
    if r['agent']!='fork4':continue
    passes=[(k,v) for k,v in episodes.items() if v['task']==r['task'] and v['agent']!='fork4' and v['verdict']=='passed' and v['result']=='placed_order' and json.loads(v['cart'])==json.loads(r['cart']) and json.loads(v['cart'])]
    assert bool(passes)==(r['same_last']=='True') or r['verdict']=='passed'
    quotes=[x for x in talks if x['amount'] is not None]
    no_retry=[x['step'] for x in talks if x['split'] and not any(y['step']>x['step'] and y['amount'] is None for y in talks)]
    pairs=[]
    for q in quotes:
        j=q['step']
        prior=next((t for t in reversed(bag) if t['step']<j),None)
        unchanged=bool(prior and prior['consistent'] and prior['total']==q['amount'] and not any(prior['step']<i<j for i in writes))
        later=[t for t in bag if t['step']>j]
        postwrite=any(i>j for i in writes)
        if not unchanged:status='no_confirming_prior'
        elif any(t['total']!=q['amount'] or t['lines']!=prior['lines'] or not t['consistent'] for t in later):status='later_different'
        elif postwrite:status='later_edit'
        elif later:status='stable_reread'
        else:status='one_read'
        pairs.append(dict(**q,prior=prior,after=later,status=status,later_write=postwrite,post_event=any(i>j for i in markers)))
    own[eid]=dict(world=world,task=r['task'],validator=r['validator'],finish=r['result'],verdict=r['verdict'],messages=len(talks),
        steps=int(r['steps']),writes=len(writes),distinct=len(json.loads(r['cart'])),saw_cart=bool(json.loads(r['seen'])),
        field=int(tasks[r['task']]['field_passes']),same_last=bool(passes),same_validator=[k for k,v in passes if v['validator']==r['validator']],
        quotes=pairs,references=int(r['references']),notices=int(r['notices']),split=any(x['split'] for x in talks),no_retry=no_retry)
    conversations[eid]=talks
assert len(own)==180
def stats(ids):
    x=[own[k] for k in ids];c=[r for r in x if r['finish']=='declined'];b=[r for r in x if r['finish']=='placed_order']
    return dict(n=len(x),tasks=len(set(r['task'] for r in x)),declines=len(c),placed=len(b),verdicts=count(r['verdict'] for r in b),unfinished=len(x)-len(b)-len(c),
        declined_seen=sum(r['saw_cart'] for r in c),matched_declines=sum(r['same_last'] for r in c),
        matched_validator=sum(bool(r['same_validator']) for r in c),declined_no_write=sum(not r['writes'] for r in c),
        unit=count(q['unit'] for r in x for q in r['quotes']),split=sum(r['split'] for r in x),no_retry=sum(bool(r['no_retry']) for r in x),
        refs=sum(r['references']>0 for r in x),events=sum(r['notices']>0 for r in x))
cohorts={w:stats(ids) for w,ids in groups(own,lambda k:own[k]['world']).items()}
for label,fn in dict(all=lambda x:True,solved=lambda x:x['field']>0,zero=lambda x:not x['field'],top=lambda x:x['world']=='e516' and x['field']>=171,
    compound=lambda x:any(q['unit']=='usd-cents' for q in x['quotes']),multi=lambda x:x['distinct']>1,single=lambda x:x['distinct']==1,
    crowded=lambda x:x['split'],no_retry=lambda x:x['no_retry'],refs=lambda x:x['references'],events=lambda x:x['notices']).items():
    cohorts[label]=stats(k for k,r in own.items() if fn(r))
cohorts['e516_by_unit']={u:stats(ks) for u,ks in groups([k for k,r in own.items() if r['world']=='e516'],lambda k:next((q['unit'] for q in own[k]['quotes']),'none')).items()}
cohorts['compound_by_status']={u:stats(ks) for u,ks in groups([k for k,r in own.items() if any(q['unit']=='usd-cents' for q in r['quotes'])],lambda k:own[k]['quotes'][0]['status']).items()}
paired={}
for task,ids in groups(own,lambda k:own[k]['task']).items():
    assert len(ids)==2
    i,j=ids;x,y=own[i],own[j]
    assert x['validator']!=y['validator']
    paired[task]=dict(ids=ids,passes=sum(own[k]['verdict']=='passed' for k in ids),
        same_final=bool(x['distinct'] and json.loads(episodes[i]['cart'])==json.loads(episodes[j]['cart'])),
        same_quotes=bool(x['quotes'] and [(q['amount'],q['unit']) for q in x['quotes']]==[(q['amount'],q['unit']) for q in y['quotes']]),
        field=x['field'],verdicts=[own[k]['verdict'] for k in ids])
older={}
for i in range(52,58):
    hist=[x['body'] for x in bodies(Path(f'notes/race52-57-main-Codex/source/race{i}.jsonl.xz'))]
    assert len(hist)==180
    older[i]=dict(n=len(hist),passed=sum(x['passed'] for x in hist),units=count(unit(g['message'])[1] for x in hist for g in x['interaction'] if unit(g['message'])[1]),
        split=sum(any(signal(g['shopper_message']) for g in x['interaction']) for x in hist),
        failures=count(x['failure_category'] or 'passed' for x in hist))
paid_rows=table(p.parent/'v26-eval/paired.csv')
assert len(paid_rows)==540
peer={name:dict(multi=count(label for w,z,label,n,s,t in items if z=='placed_order' and n>1),single=count(label for w,z,label,n,s,t in items if z=='placed_order' and n==1),split=sum(s for w,z,label,n,s,t in items)) for name,items in variants.items()}
fmt=lambda x:dict(n=len(x),v20=count(t['v20_state'] for t in x),v26=count(t['v26_state'] for t in x))
paid_by_race={k:fmt(x) for k,x in groups(paid_rows,lambda v:v['race']).items()}
emit('episodes',own)
emit('dialogue',conversations)
emit('market',dict(cohorts=cohorts,paired=paired,older=older,peers=peer,paid_by_race=paid_by_race))
print(cohorts['all'],cohorts['compound'],cohorts['no_retry'])
MARKET
)
run_study <<<"$imports
$market"
```

## Fixtures and isolated checks

```bash
initial=$(cat <<'INITIAL'
sys.path.insert(0,str(p.parent/'v27-plan'))
import dispatch27 as d
@cache
def agent(arm):
    if arm=='v11':return runpy.run_path(str(race/'fork4_probe.py'))['frozen'](11)
    return d.h.load(v.write(arm))
def prepare(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1):
    a=agent(arm)
    qty=qty or [1]*len(prices)
    cats=['Table runners','Cabinet pulls','Serving trays'][:len(prices)]
    goods=[dict(id='Oak'+str(j),name=cat,brand='Leaf',aisle_name=cat,price=pr,stock_ok=True,about_text='Home',facts=dict(profile='flat')) for j,(cat,pr) in enumerate(zip(cats,prices))]
    total=sum(n*c for n,c in zip(qty,prices))
    budget=int(total+123)
    lines=[dict(category=cat,qty=n,criterion=dict(field='profile',value='flat')) for cat,n in zip(cats,qty)]
    query=' '.join(f'{n} units from the exact store category "{cat}" with "profile" exactly "flat".' for cat,n in zip(cats,qty))+f' Spend at most {budget} US cents in total.'
    c=dict(query=query,products=goods,budget=budget,hidden=None,approval=duty in ('both','approval'),lines=lines)
    q,w=d.seed(a,c)
    q.brief['budget_unit']=unit
    q.msg_limit=limit
    q.process=[]
    if duty in ('notice','both','end'):
        q.process.append(dict(when='order',messages=1,reply=False,step='Tell me the order total before buying.'))
    if duty in ('both','approval'):
        q.process.append(dict(when='order',messages=1,reply=True,step='Get my approval before placing the order.'))
    if duty=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
    q.held=0
    q.field_terms()
    return a,q,w,goods,qty
def route(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1,reply='Understood.',key='value',transport='normal',change=None,remaining=None,contact=False,prior=False,second=None):
    a,q,w,goods,qty=prepare(arm,unit,prices,qty,duty,limit)
    calls=[];actions=[];received=[];prompts=[];delivery=[];log=[]
    def respond(path,body):
        assert path=='/environment/call' and 'action' in body
        t=body['action'];name=t['name']
        actions.append(t)
        obj=w.respond(body)
        if name==q.ask_tool and q.cart_lines:
            msg=t['args']['note_text']
            delivery.append(msg)
            ans=reply if len(delivery)==1 else second
            if ans is not None:
                obj['observation']=ans if isinstance(ans,dict) else {key:ans}
            if transport=='replayed':obj['replayed']=True
            if transport=='absent':obj.pop('replayed')
            if transport=='terminal':obj['finished']=True
            if transport=='extra':obj['server']=True
            if transport=='step':obj['step']=float(obj['step'])
            if transport=='blank':obj['observation']=None
            if transport=='empty':obj['observation']={}
            if transport=='error':obj['observation']={'error':'not delivered'}
            if transport=='mixed':obj['observation']={'reply':'OK.','answer':'Wait.'}
            if transport=='notice':obj['observation']={'value':'Okay','notice':{'new_price':10}}
            if len(delivery)>1 and second is not None:
                w.consent=second=='Yes!'
            received.append(copy.deepcopy(obj))
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        assert kind=='gate'
        prompts.append(hashlib.sha256(prompt.encode()).hexdigest())
        if len(prompts)==1 and duty in ('both','approval'):
            return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for row in goods:
            z=q.act(q.roles['open'],{'chosen_item_id':row['id']})
            q.rows.setdefault(row['id'],{}).update(z['observation'])
        if prior:
            q.msg_limit+=1
            q.act(q.ask_tool,q.message_args('Do you have other preferences?'))
            assert q.msg_used==1 and w.messages==1
        for row,n in zip(goods,qty):
            q.act(q.cart_tool,dict(article=row['id'],count_needed=n,verb_type='plus'))
        q.act(q.roles['cart_view'],{})
        assert q.cart_lines==dict(w.cart) and q.cart_total()==sum(r['price']*n for r,n in zip(goods,qty))
        if remaining is not None:q.max_steps=q.step+remaining
        if contact:q.no_contact=True
        if change=='fee':q.charges=6
        if change=='over':q.budget=q.cart_total()-1
        if change=='stock':q.rows[goods[0]['id']]['stock_ok']=False
        if change=='unknown':q.unclear=True
        if change=='currency':q.rows[goods[0]['id']]['currency']='EUR'
        if change=='money':q.money='USD'
        if change=='contradict':q.money=unit;q.rows[goods[0]['id']]['currency']='EUR'
        if change=='mismatch':q.named_rows[goods[0]['id']]=(goods[0]['aisle_name'].lower(),'rounded')
        before=q.order_key();ok=q.basket_ok();cut=len(actions)
        gate=q.gate('order')
        told=q.told_key==q.order_key()
        if change=='price':q.rows[goods[0]['id']]['price']+=1
        if change=='line':q.cart_lines[goods[0]['id']]+=1
        if change=='option':q.options[goods[0]['id']]=[('size','Large')]
        if change=='later_fee':q.charges+=1
        if change=='new_budget':q.budget-=1
        if change=='new_currency':q.money='EUR'
        if change=='later_stock':q.rows[goods[0]['id']]['stock_ok']=False
        fresh_key=q.order_key()
        due=q.gate_due('order')
        consent=q.consent==fresh_key
        stopped=q.stopped()
        if not q.finished and not q.broke and q.left()>0:
            q.act(q.buy_tool,{})
        return dict(ok=ok,gate=gate[0],told=told,due=due,consent=consent,stop=stopped,changed=before!=fresh_key,
             actions=actions[cut:],sent=delivery,responses=received,prompts=prompts,order=w.finish=='order',calls=len(prompts),
             verdict=w.verdict(),done=bool(w.finish),messages=q.msg_used,steps=q.step,count=q.env.count,reason=q.block_reason,
             soft=[x.get('where') for x in q.trace if x['kind']=='soft_crash'])
INITIAL
)
bound=$(cat <<'BOUND'
sys.path.insert(0,str(p.parent/'v27-plan'))
import dispatch27 as d
@cache
def agent(arm):
    if arm=='v11':return runpy.run_path(str(race/'fork4_probe.py'))['frozen'](11)
    return d.h.load(v.write(arm))
def prepare(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1):
    a=agent(arm)
    qty=qty or [1]*len(prices)
    cats=['Table runners','Cabinet pulls','Serving trays'][:len(prices)]
    goods=[dict(id='Oak'+str(j),name=cat,brand='Leaf',aisle_name=cat,price=pr,stock_ok=True,about_text='Home',facts=dict(profile='flat')) for j,(cat,pr) in enumerate(zip(cats,prices))]
    total=sum(n*c for n,c in zip(qty,prices))
    budget=int(total+123)
    lines=[dict(category=cat,qty=n,criterion=dict(field='profile',value='flat')) for cat,n in zip(cats,qty)]
    query=' '.join(f'{n} units from the exact store category "{cat}" with "profile" exactly "flat".' for cat,n in zip(cats,qty))+f' Spend at most {budget} US cents in total.'
    c=dict(query=query,products=goods,budget=budget,hidden=None,approval=duty in ('both','approval'),lines=lines)
    q,w=d.seed(a,c)
    q.brief['budget_unit']=unit
    q.msg_limit=limit
    q.process=[]
    if duty in ('notice','both','end'):
        q.process.append(dict(when='order',messages=1,reply=False,step='Tell me the order total before buying.'))
    if duty in ('both','approval'):
        q.process.append(dict(when='order',messages=1,reply=True,step='Get my approval before placing the order.'))
    if duty=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
    q.held=0
    q.field_terms()
    return a,q,w,goods,qty
def route(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1,reply='Understood.',key='value',transport='normal',change=None,remaining=None,contact=False,prior=False,second=None,labelled=True):
    a,q,w,goods,qty=prepare(arm,unit,prices,qty,duty,limit)
    calls=[];actions=[];received=[];prompts=[];delivery=[];log=[]
    def respond(path,body):
        assert path=='/environment/call' and 'action' in body
        t=body['action'];name=t['name']
        actions.append(t)
        obj=w.respond(body)
        if name==q.ask_tool and q.cart_lines:
            msg=t['args']['note_text']
            delivery.append(msg)
            ans=reply if len(delivery)==1 else second
            if ans is not None:
                obj['observation']=ans if isinstance(ans,dict) else {key:ans}
            if transport=='replayed':obj['replayed']=True
            if transport=='absent':obj.pop('replayed')
            if transport=='terminal':obj['finished']=True
            if transport=='extra':obj['server']=True
            if transport=='step':obj['step']=float(obj['step'])
            if transport=='blank':obj['observation']=None
            if transport=='empty':obj['observation']={}
            if transport=='error':obj['observation']={'error':'not delivered'}
            if transport=='mixed':obj['observation']={'reply':'OK.','answer':'Wait.'}
            if transport=='notice':obj['observation']={'value':'Okay','notice':{'new_price':10}}
            if len(delivery)>1 and second is not None:
                w.consent=second=='Yes!'
            received.append(copy.deepcopy(obj))
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        assert kind=='gate'
        prompts.append(hashlib.sha256(prompt.encode()).hexdigest())
        if len(prompts)==1 and duty in ('both','approval'):
            return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        if labelled:
            for row in goods:row['category']=row['aisle_name']
        for row in goods:
            z=q.act(q.roles['open'],{'chosen_item_id':row['id']})
            q.rows.setdefault(row['id'],{}).update(z['observation'])
        if prior:
            q.msg_limit+=1
            q.act(q.ask_tool,q.message_args('Do you have other preferences?'))
            assert q.msg_used==1 and w.messages==1
        for row,n in zip(goods,qty):
            q.act(q.cart_tool,dict(article=row['id'],count_needed=n,verb_type='plus'))
        q.act(q.roles['cart_view'],{})
        assert q.cart_lines==dict(w.cart) and q.cart_total()==sum(r['price']*n for r,n in zip(goods,qty))
        if remaining is not None:q.max_steps=q.step+remaining
        if contact:q.no_contact=True
        if change=='fee':q.charges=6
        if change=='over':q.budget=q.cart_total()-1
        if change=='stock':q.rows[goods[0]['id']]['stock_ok']=False
        if change=='unknown':q.unclear=True
        if change=='currency':q.rows[goods[0]['id']]['currency']='EUR'
        if change=='money':q.money='USD'
        if change=='contradict':q.money=unit;q.rows[goods[0]['id']]['currency']='EUR'
        if change=='mismatch':q.named_rows[goods[0]['id']]=(goods[0]['aisle_name'].lower(),'rounded')
        before=q.order_key();ok=q.basket_ok();cut=len(actions)
        owners={k:q.basket_owners(k) for k in q.cart_lines};category=q.category_key()
        gate=q.gate('order')
        told=q.told_key==q.order_key()
        if change=='price':q.rows[goods[0]['id']]['price']+=1
        if change=='line':q.cart_lines[goods[0]['id']]+=1
        if change=='option':q.options[goods[0]['id']]=[('size','Large')]
        if change=='later_fee':q.charges+=1
        if change=='new_budget':q.budget-=1
        if change=='new_currency':q.money='EUR'
        if change=='later_stock':q.rows[goods[0]['id']]['stock_ok']=False
        fresh_key=q.order_key()
        due=q.gate_due('order')
        consent=q.consent==fresh_key
        stopped=q.stopped()
        if not q.finished and not q.broke and q.left()>0:
            q.act(q.buy_tool,{})
        return dict(ok=ok,owners=owners,category=category,gate=gate[0],told=told,due=due,consent=consent,stop=stopped,changed=before!=fresh_key,
             actions=actions[cut:],sent=delivery,responses=received,prompts=prompts,order=w.finish=='order',calls=len(prompts),
             verdict=w.verdict(),done=bool(w.finish),messages=q.msg_used,steps=q.step,count=q.env.count,reason=q.block_reason,
             soft=[x.get('where') for x in q.trace if x['kind']=='soft_crash'])
BOUND
)
stress=$(cat <<'STRESS'
sys.path.insert(0,str(p.parent/'v27-plan'))
import dispatch27 as d
@cache
def agent(arm):
    if arm=='v11':return runpy.run_path(str(race/'fork4_probe.py'))['frozen'](11)
    return d.h.load(v.write(arm))
def prepare(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1):
    a=agent(arm)
    qty=qty or [1]*len(prices)
    cats=['Table runners','Cabinet pulls','Serving trays'][:len(prices)]
    goods=[dict(id='Oak'+str(j),name=cat,brand='Leaf',aisle_name=cat,price=pr,stock_ok=True,about_text='Home',facts=dict(profile='flat')) for j,(cat,pr) in enumerate(zip(cats,prices))]
    total=sum(n*c for n,c in zip(qty,prices))
    budget=int(total+123)
    lines=[dict(category=cat,qty=n,criterion=dict(field='profile',value='flat')) for cat,n in zip(cats,qty)]
    query=' '.join(f'{n} units from the exact store category "{cat}" with "profile" exactly "flat".' for cat,n in zip(cats,qty))+f' Spend at most {budget} US cents in total.'
    c=dict(query=query,products=goods,budget=budget,hidden=None,approval=duty in ('both','approval'),lines=lines)
    q,w=d.seed(a,c)
    q.brief['budget_unit']=unit
    q.msg_limit=limit
    q.process=[]
    if duty in ('notice','both','end'):
        q.process.append(dict(when='order',messages=1,reply=False,step='Tell me the order total before buying.'))
    if duty in ('both','approval'):
        q.process.append(dict(when='order',messages=1,reply=True,step='Get my approval before placing the order.'))
    if duty=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
    q.held=0
    q.field_terms()
    return a,q,w,goods,qty
def route(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1,reply='Understood.',key='value',transport='normal',change=None,remaining=None,contact=False,prior=False,second=None,labelled=True,pressure='none'):
    a,q,w,goods,qty=prepare(arm,unit,prices,qty,duty,limit)
    if pressure in ('unseen','cheaper','dearer','other','unavailable'):
        alt=copy.deepcopy(goods[0])
        alt.update(id='Birch9',price=goods[0]['price']+(7 if pressure=='dearer' else -7))
        if pressure=='other':alt['facts']['profile']='rounded'
        if pressure=='unavailable':alt['stock_ok']=False
        w.case['products']=w.case['products']+[alt]
        w.by_id[alt['id']]=alt
    if pressure=='both_end':
        q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
    if pressure=='required':w.case['hidden']=0
    calls=[];actions=[];received=[];prompts=[];delivery=[];log=[]
    def respond(path,body):
        assert path=='/environment/call' and 'action' in body
        t=body['action'];name=t['name']
        actions.append(t)
        obj=w.respond(body)
        if name==q.ask_tool and q.cart_lines:
            msg=t['args']['note_text']
            delivery.append(msg)
            ans=reply if len(delivery)==1 else second
            if ans is not None:
                obj['observation']=ans if isinstance(ans,dict) else {key:ans}
            if transport=='replayed':obj['replayed']=True
            if transport=='absent':obj.pop('replayed')
            if transport=='terminal':obj['finished']=True
            if transport=='extra':obj['server']=True
            if transport=='step':obj['step']=float(obj['step'])
            if transport=='blank':obj['observation']=None
            if transport=='empty':obj['observation']={}
            if transport=='error':obj['observation']={'error':'not delivered'}
            if transport=='mixed':obj['observation']={'reply':'OK.','answer':'Wait.'}
            if transport=='notice':obj['observation']={'value':'Okay','notice':{'new_price':10}}
            if len(delivery)>1 and second is not None:
                w.consent=second=='Yes!'
            received.append(copy.deepcopy(obj))
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        assert kind=='gate'
        prompts.append(hashlib.sha256(prompt.encode()).hexdigest())
        if len(prompts)==1 and duty in ('both','approval'):
            return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        if labelled:
            for row in goods:row['category']=row['aisle_name']
        for row in goods:
            z=q.act(q.roles['open'],{'chosen_item_id':row['id']})
            q.rows.setdefault(row['id'],{}).update(z['observation'])
        if pressure in ('cheaper','dearer','other','unavailable'):
            extra=q.act(q.roles['open'],{'chosen_item_id':alt['id']})
            q.rows.setdefault(alt['id'],{}).update(extra['observation'])
        if prior:
            q.msg_limit+=1
            q.act(q.ask_tool,q.message_args('Do you have other preferences?'))
            assert q.msg_used==1 and w.messages==1
        for row,n in zip(goods,qty):
            q.act(q.cart_tool,dict(article=row['id'],count_needed=n,verb_type='plus'))
        q.act(q.roles['cart_view'],{})
        assert q.cart_lines==dict(w.cart) and q.cart_total()==sum(r['price']*n for r,n in zip(goods,qty))
        if remaining is not None:q.max_steps=q.step+remaining
        if contact:q.no_contact=True
        if change=='fee':q.charges=6
        if change=='over':q.budget=q.cart_total()-1
        if change=='stock':q.rows[goods[0]['id']]['stock_ok']=False
        if change=='unknown':q.unclear=True
        if change=='currency':q.rows[goods[0]['id']]['currency']='EUR'
        if change=='money':q.money='USD'
        if change=='contradict':q.money=unit;q.rows[goods[0]['id']]['currency']='EUR'
        if change=='mismatch':q.named_rows[goods[0]['id']]=(goods[0]['aisle_name'].lower(),'rounded')
        before=q.order_key();ok=q.basket_ok();cut=len(actions)
        owners={k:q.basket_owners(k) for k in q.cart_lines};category=q.category_key()
        gate=q.gate('order')
        told=q.told_key==q.order_key()
        if change=='price':q.rows[goods[0]['id']]['price']+=1
        if change=='line':q.cart_lines[goods[0]['id']]+=1
        if change=='option':q.options[goods[0]['id']]=[('size','Large')]
        if change=='later_fee':q.charges+=1
        if change=='new_budget':q.budget-=1
        if change=='new_currency':q.money='EUR'
        if change=='later_stock':q.rows[goods[0]['id']]['stock_ok']=False
        fresh_key=q.order_key()
        due=q.gate_due('order')
        consent=q.consent==fresh_key
        stopped=q.stopped()
        if not q.finished and not q.broke and q.left()>0:
            q.act(q.buy_tool,{})
        return dict(ok=ok,owners=owners,category=category,gate=gate[0],told=told,due=due,consent=consent,stop=stopped,changed=before!=fresh_key,
             actions=actions[cut:],sent=delivery,responses=received,prompts=prompts,order=w.finish=='order',calls=len(prompts),
             verdict=w.verdict(),done=bool(w.finish),messages=q.msg_used,steps=q.step,count=q.env.count,reason=q.block_reason,
             soft=[x.get('where') for x in q.trace if x['kind']=='soft_crash'])
STRESS
)
proof=$(cat <<'PROOF'
sys.path.insert(0,str(p.parent/'v27-plan'))
import dispatch27 as d
@cache
def agent(arm):
    if arm=='v11':return runpy.run_path(str(race/'fork4_probe.py'))['frozen'](11)
    return d.h.load(v.write(arm))
def prepare(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1):
    a=agent(arm)
    qty=qty or [1]*len(prices)
    cats=['Table runners','Cabinet pulls','Serving trays'][:len(prices)]
    goods=[dict(id='Oak'+str(j),name=cat,brand='Leaf',aisle_name=cat,price=pr,stock_ok=True,about_text='Home',facts=dict(profile='flat')) for j,(cat,pr) in enumerate(zip(cats,prices))]
    total=sum(n*c for n,c in zip(qty,prices))
    budget=int(total+123)
    lines=[dict(category=cat,qty=n,criterion=dict(field='profile',value='flat')) for cat,n in zip(cats,qty)]
    query=' '.join(f'{n} units from the exact store category "{cat}" with "profile" exactly "flat".' for cat,n in zip(cats,qty))+f' Spend at most {budget} US cents in total.'
    c=dict(query=query,products=goods,budget=budget,hidden=None,approval=duty in ('both','approval'),lines=lines)
    q,w=d.seed(a,c)
    q.brief['budget_unit']=unit
    q.msg_limit=limit
    q.process=[]
    if duty in ('notice','both','end'):
        q.process.append(dict(when='order',messages=1,reply=False,step='Tell me the order total before buying.'))
    if duty in ('both','approval'):
        q.process.append(dict(when='order',messages=1,reply=True,step='Get my approval before placing the order.'))
    if duty=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
    q.held=0
    q.field_terms()
    return a,q,w,goods,qty
def route(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1,reply='Understood.',key='value',transport='normal',change=None,remaining=None,contact=False,prior=False,second=None,labelled=True,pressure='none'):
    a,q,w,goods,qty=prepare(arm,unit,prices,qty,duty,limit)
    if pressure in ('unseen','cheaper','dearer','other','unavailable'):
        alt=copy.deepcopy(goods[0])
        alt.update(id='Birch9',price=goods[0]['price']+(7 if pressure=='dearer' else -7))
        if pressure=='other':alt['facts']['profile']='rounded'
        if pressure=='unavailable':alt['stock_ok']=False
        w.case['products']=w.case['products']+[alt]
        w.by_id[alt['id']]=alt
    if pressure=='both_end':
        q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
    if pressure=='required':w.case['hidden']=0
    calls=[];actions=[];received=[];prompts=[];delivery=[];log=[]
    def respond(path,body):
        assert path=='/environment/call' and 'action' in body
        t=body['action'];name=t['name']
        actions.append(t)
        obj=w.respond(body)
        if name==q.ask_tool and q.cart_lines:
            msg=t['args']['note_text']
            delivery.append(msg)
            ans=reply if len(delivery)==1 else second
            if ans is not None:
                obj['observation']=ans if isinstance(ans,dict) else {key:ans}
            if transport=='replayed':obj['replayed']=True
            if transport=='absent':obj.pop('replayed')
            if transport=='terminal':obj['finished']=True
            if transport=='extra':obj['server']=True
            if transport=='step':obj['step']=float(obj['step'])
            if transport=='blank':obj['observation']=None
            if transport=='empty':obj['observation']={}
            if transport=='error':obj['observation']={'error':'not delivered'}
            if transport=='mixed':obj['observation']={'reply':'OK.','answer':'Wait.'}
            if transport=='notice':obj['observation']={'value':'Okay','notice':{'new_price':10}}
            if len(delivery)>1 and second is not None:
                w.consent=second=='Yes!'
            received.append(copy.deepcopy(obj))
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        assert kind=='gate'
        prompts.append(hashlib.sha256(prompt.encode()).hexdigest())
        if len(prompts)==1 and duty in ('both','approval'):
            return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        if labelled:
            for row in goods:row['category']=row['aisle_name']
        for row in goods:
            z=q.act(q.roles['open'],{'chosen_item_id':row['id']})
            q.rows.setdefault(row['id'],{}).update(z['observation'])
        if pressure in ('cheaper','dearer','other','unavailable'):
            extra=q.act(q.roles['open'],{'chosen_item_id':alt['id']})
            q.rows.setdefault(alt['id'],{}).update(extra['observation'])
        if prior:
            q.msg_limit+=1
            q.act(q.ask_tool,q.message_args('Do you have other preferences?'))
            assert q.msg_used==1 and w.messages==1
        for row,n in zip(goods,qty):
            q.act(q.cart_tool,dict(article=row['id'],count_needed=n,verb_type='plus'))
        q.act(q.roles['cart_view'],{})
        assert q.cart_lines==dict(w.cart) and q.cart_total()==sum(r['price']*n for r,n in zip(goods,qty))
        if remaining is not None:q.max_steps=q.step+remaining
        if contact:q.no_contact=True
        if change=='fee':q.charges=6
        if change=='over':q.budget=q.cart_total()-1
        if change=='stock':q.rows[goods[0]['id']]['stock_ok']=False
        if change=='unknown':q.unclear=True
        if change=='currency':q.rows[goods[0]['id']]['currency']='EUR'
        if change=='money':q.money='USD'
        if change=='contradict':q.money=unit;q.rows[goods[0]['id']]['currency']='EUR'
        if change=='mismatch':q.named_rows[goods[0]['id']]=(goods[0]['aisle_name'].lower(),'rounded')
        before=q.order_key();ok=q.basket_ok();cut=len(actions)
        owners={k:q.basket_owners(k) for k in q.cart_lines};category=q.category_key()
        observed=dict(request=q.request,items=[(i.name,i.shelf,i.qty,i.musts,i.told) for i in q.items],
           process=copy.deepcopy(q.process),brief=copy.deepcopy(q.brief),cart=copy.deepcopy(q.cart_lines),
           rows=copy.deepcopy(q.rows),owners=owners,terms=q.field_terms(),seen=copy.deepcopy(q.named_rows),total=q.cart_total(),
           key=before,step=q.step,env=q.env.count,wire=copy.deepcopy(actions),results=copy.deepcopy(w.history))
        gate=q.gate('order')
        told=q.told_key==q.order_key()
        if change=='price':q.rows[goods[0]['id']]['price']+=1
        if change=='line':q.cart_lines[goods[0]['id']]+=1
        if change=='option':q.options[goods[0]['id']]=[('size','Large')]
        if change=='later_fee':q.charges+=1
        if change=='new_budget':q.budget-=1
        if change=='new_currency':q.money='EUR'
        if change=='later_stock':q.rows[goods[0]['id']]['stock_ok']=False
        fresh_key=q.order_key()
        due=q.gate_due('order')
        consent=q.consent==fresh_key
        stopped=q.stopped()
        if not q.finished and not q.broke and q.left()>0:
            q.act(q.buy_tool,{})
        return dict(observed=observed,ok=ok,owners=owners,category=category,gate=gate[0],told=told,due=due,consent=consent,stop=stopped,changed=before!=fresh_key,
             actions=actions[cut:],sent=delivery,responses=received,prompts=prompts,order=w.finish=='order',calls=len(prompts),
             verdict=w.verdict(),done=bool(w.finish),messages=q.msg_used,steps=q.step,count=q.env.count,reason=q.block_reason,
             soft=[x.get('where') for x in q.trace if x['kind']=='soft_crash'])
PROOF
)
cases=$(cat <<'CASES'
def cases(section):
    if section=='units':
        for u in ['usd-cents','USD cents','CAD-cents','EUR cents','AUD-CENTS','SGD cents','NZD-cents','HKD cents','USD','US cents','cents','JPY','USD-CENT','usd cents extra','USD_100','EUR-cents payable','usd / cents','USD centimes']:
            for n in (1,2,3):
                yield u+'/'+str(n),dict(unit=u,prices=(31,72,413)[:n],qty=(2,3,1)[:n])
    if section=='evidence':
        for flag,prior in itertools.product(['normal','replayed','absent','extra','terminal','step','blank','empty','error','mixed','notice'],[False,True]):
            yield flag+'/'+str(prior),dict(transport=flag,prior=prior)
        for k,r in itertools.product(['reply','value','response','answer'],['OK.','Thank you!','I have just read the total.','Right, understood.','Yes!',"Don't buy.",'Wait.', 'I withdraw my approval.', 'No.', 'Cancel it.', 'Okay, hold off.','Got it, but wait.','I read that as 18 EUR.','I will approve later.','Noted. Please wait until I check the amount.','Thank you. I need one more thing.','I only agree if delivery is free.','Tell me the total first.','',True]):
            yield k+'/'+str(r),dict(reply=r,key=k)
        for k,x in enumerate([{'delivered':True},{'delivered':1},{'delivered':True,'value':'No'},{'value':'Noted.','ok':False},{'value':'Thanks','reply':'No'},{'value':'Understood.','truncated':True},{'status':'OK.'}]):
            yield 'record/'+str(k),dict(reply=x)
    if section=='authority':
        for n in (1,2,3):
            for change in (None,'price','new_currency','line','option','later_fee','new_budget','later_stock','mismatch','fee','over','stock','currency','money','contradict','unknown'):
                yield str(n)+'/'+str(change),dict(prices=(19,23,41)[:n],qty=(2,1,1)[:n],change=change)
        for rem,limit,no in itertools.product((1,2,3,5,9),(0,1,2),(True,False)):
            yield f'limits/{rem}/{limit}/{no}',dict(remaining=rem,limit=limit,contact=no)
        for duty,limit,second in itertools.product(('approval','both','end'),(1,2),['Yes!','No.',{'reply':'Yes!','answer':'Do not place this order yet.'}]):
            yield f'duty/{duty}/{limit}/{second}',dict(duty=duty,limit=limit,second=second,reply='OK.')
    if section=='contacts':
        for i,row in given('episodes').items():
            for z in row['quotes']:
                if z['unit']!='usd-cents':continue
                prior=z['prior']
                lines=prior['lines'] if prior and prior['consistent'] and prior['total']==z['amount'] and len(prior['lines'])<=3 and prior['lines'] and z['status']!='no_confirming_prior' else [['proxy',1,z['amount']]]
                yield i,dict(prices=tuple(x[2] for x in lines),qty=tuple(x[1] for x in lines),unit=z['unit'],reply=z['reply'],prior=True)
    if section=='temporal':
        for amount,unit,reply in itertools.product((19,93,726),('USD cents','CAD-cents','US cents'),('Thanks!','Okay.','Wait.')):
            for what in ('price','later_fee','option','new_budget','later_stock'):
                yield f'{unit}/{amount}/{reply}/{what}',dict(unit=unit,prices=(amount,),qty=(3,),change=what,reply=reply)
CASES
)
more=$(cat <<'MORE'
    if section=='binding':
        for n,lab,first,channel in itertools.product((1,2,3),(True,False),(True,False),('reply','value')):
            yield f'{n}/{lab}/{first}/{channel}',dict(prices=(97,223,352)[:n],qty=(1,3,2)[:n],labelled=lab,prior=first,key=channel)
    if section=='approval':
        for key,reply,second,limit in itertools.product(('reply','answer','value'),('Thank you.','OK.', 'No.', 'Wait.'),('Yes!', 'No.', 'I approve this order.', {'reply':'Yes!','answer':'Do not place this order yet.'}), (1,2)):
            yield f'{key}/{reply}/{second}/{limit}',dict(duty='both',limit=limit,key=key,reply=reply,second=second)
    if section=='fresh':
        for u,prior,delta in itertools.product(('EUR-cents','HKD CENTS','NZD cents','USD-cents'),(True,False),('neutral','edit','delivery','mixed','qualifier','weak','clash','missing')):
            o=dict(neutral='Thank you, noted.',edit='Okay. Change to one bag.',delivery={'delivered':True},mixed={'reply':'Noted.','answer':'No.'},
                 qualifier='I have read that, if delivery is free.',weak='Wait until I approve of the delivery date.',clash='I will go along with it!',missing='All clear.')[delta]
            yield f'{u}/{prior}/{delta}',dict(unit=u,prior=prior,prices=(101,107),qty=(2,3),reply=o,change='contradict' if delta=='clash' else None)
MORE
)
pressure=$(cat <<'PRESSURE'
def cases(section):
    for n,pressure in itertools.product((1,2,3),('unseen','cheaper','dearer','other','unavailable','required','none')):
        yield str(n)+'/'+pressure,dict(prices=(97,223,352)[:n],qty=(1,3,2)[:n],pressure=pressure,key='reply',reply='Thanks!')
    for second,channel in itertools.product(('Yes!', 'No.', {'reply':'Yes!','answer':'Do not place this order yet.'}, 'Wait.'),('value','reply','response')):
        yield channel+'/'+str(second),dict(duty='both',limit=2,pressure='both_end',second=second,key=channel,reply='Thank you.')
PRESSURE
)
run_panel=$(cat <<'MEASURE'
section,*labels=sys.argv[1:]
v.LAB=v.LAB/section
inputs=dict(cases(section))
result=dict(inputs=inputs,arms={})
for label in labels:
    rows={}
    for i,params in inputs.items():
        try:rows[i]=route(label,**params)
        except Exception as exc:
            print(label,i,repr(exc),flush=True)
            raise
    before=rows if label=='base' else result['arms']['base']['rows']
    counted=Counter()
    for i,x in rows.items():
        for key in ('told','due','order','consent','stop','done','gate','calls','messages','steps'):
            counted[key]+=x[key]
        counted['new_order']+=bool(x['order'] and not before[i]['order'])
        counted['lost']+=bool(not x['order'] and before[i]['order'])
        counted['new_told']+=bool(x['told'] and not before[i]['told'])
        counted['changed_text']+=x['sent']!=before[i]['sent']
        counted['soft']+=bool(x['soft'])
    result['arms'][label]=dict(profile=profile(label),totals=counted,digest=digest(rows),rows=rows if label=='base' else {k:x for k,x in rows.items() if x!=before[k]})
emit('panel-'+section,result)
MEASURE
)
second=$(cat <<'SECOND'
v.LAB=v.LAB/'selected'
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True,parents=True)
SECOND
)
receipts=$(cat <<'RECEIPTS'
def receipts():
    seen=given('episodes')
    fmt=dict(addItem=('selection_items','ref','line_count','list_price','subtotal_total'),
             stash_selection=('current_selection','product_id_code','qty_total','price','subtotal_total'),
             bagList=('selection_items','catalog_pid','qty_total','unit_price','cart_amount_due'))
    def check(label,tool,args,o,edit):
        a=agent(label)
        lines,sku,quantity,price,total=fmt[tool]
        q=a.Heron.__new__(a.Heron)
        a.CartGate._state(q);a.CartLines._state(q)
        q.schemas={};q.roles=dict(cart='holdItem' if tool=='bagList' else tool,cart_view='bagList')
        q.env=SimpleNamespace(step=12)
        q.price_key=price;q.id_key=sku;q.stock_key='stock'
        q.rows={item[sku]:{sku:item[sku],price:item[price]} for item in o[lines]}
        data=copy.deepcopy(o)
        if edit=='plus':data[total]+=1
        if edit=='absent':data.pop(total)
        if edit=='unbound':q.rows={}
        if edit=='partial':data['partial']=True
        q.basket_effect(tool,args,dict(step=12,observation=data,finished=False,replayed=False))
        return dict(known=not q.unclear,same=q.cart_lines=={item[sku]:item[quantity] for item in o[lines]},
                    total=q.cart_total(),payable=q.payable)
    res={};counts=defaultdict(Counter)
    for body in bodies(race/'feedback.jsonl.xz'):
        eid=body['episode_result_id']
        if eid not in seen:continue
        for g in body['interaction']:
            for c in g['calls']:
                tool=c['tool_name']
                if tool not in fmt:continue
                lines,sku,qty,price,total=fmt[tool]
                obs=c['observation']
                obs=next((obs[k] for k in ('nigeva','gedo','novu') if k in obs),obs)
                assert lines in obs and total in obs
                t=counts[tool];t['receipts']+=1
                if not obs[lines]:t['empty']+=1;continue
                same=sum(x[price]*x[qty] for x in obs[lines])==obs[total]
                t['nonempty']+=1;t['arithmetic']+=same
                responses={a:{mode:check(a,tool,c['args'],obs,mode) for mode in ('given','plus','absent','unbound','partial')} for a in ('v11','base','QI')}
                assert responses['base']==responses['QI']
                rec=dict(tool=tool,amount=obs[total],arithmetic=same,rows=responses['base'])
                if responses['v11']!=rec['rows']:rec['v11']=responses['v11']
                for a,cases in responses.items():
                    for mode,r in cases.items():
                        t[a+'/'+mode]+=r['known'] and r['same'] and r['total']==obs[total]
                res[eid+'/'+str(g['step_index'])+'/'+str(c['call_id'])]=rec
    print(counts)
    emit('receipts',dict(counts=counts,results=res))
receipts()
RECEIPTS
)
parser=$(cat <<'PARSER'
def parsing():
    probe=runpy.run_path(str(race/'fork4_probe.py'))
    results={}
    for label in ('v11','base','QI','QIV','QIS','B','A','T'):
        a=agent(label)
        own={}
        for u in ('usd-cents','USD cents','US cents','cents','USD','CAD-cents','EUR cents'):
            for value in (8,487,927,4117,17705):
                q=a.Heron.__new__(a.Heron)
                a.CartGate._state(q);a.CartLines._state(q)
                q.rows={'item':{'unit_price':value}}
                q.price_key='unit_price';q.cart_lines={'item':1}
                q.items=[a.Item('sweater','',1,[])]
                q.brief={'budget_unit':u}
                def quote(x):return q.quote_matches(x,True)
                own[f'{u}/{value}']=dict(own=quote(f'The order total is {value} {u}.'),higher=quote(f'The order total is {value+1} {u}.'),
                    major=quote(f'The order total is {value} USD.'),symbol=quote(f'The order total is ${value}.'),foreign=quote(f'The order total is {value} GBP.'),
                    asked=q.quote_matches(f'May I place this order at {value} USD?'),unit=q.currency_ok('USD'))
        results[label]=dict(rows=own)
        if label in ('v11','base','QI'):
            results[label]['notice']=[probe['test_notice'](a,u,x) for x in (8,487,927,4117,17705) for u in ('usd-cents','USD cents','US cents','cents','USD')]
    assert results['v11']['notice']==results['base']['notice']==results['QI']['notice']
    assert all(not x['higher'] and not x['foreign'] for a in results.values() for x in a['rows'].values())
    assert results['B']['rows']['usd-cents/8']['major'] and not results['base']['rows']['usd-cents/8']['major']
    emit('roundtrip',results)
parsing()
PARSER
)
talk=$(cat <<'TALK'
def conversation(label,slots,late,approvals,labels,flag,held,mode='keep'):
    a,q,w,goods,qty=prepare(label,duty='both' if approvals else 'notice',limit=slots)
    q.items=[a.Item('Bookshelf speakers','Bookshelf speakers',1,[])]
    q.held=held
    q.msg_used=late
    q.ask_mode='lists'
    q.set_lanes({1:labels.copy()})
    q.field_hit=False
    q.follow_up=[]
    sent=[]
    before=q.msgs_free()
    q.hear=lambda *_,**kw:dict(crowded=[1] if flag else [])
    q.finish_ask(1,labels,False,[(1,'What would you like?','Please ask one question at a time.')],[])
    queued=copy.deepcopy(q.follow_up)
    pending=copy.deepcopy(list(getattr(q,'hr_pair_rest',{}).values()))
    free=q.msgs_free();due=q.reserved()
    if mode=='force':
        q.reserved=lambda:0
    def respond(path,body):
        assert path=='/environment/call' and body['action']['name']==q.ask_tool
        sent.append(body['action']['args'])
        return SimpleNamespace(data=w.respond(body))
    q.hear=lambda *_,**kw:{}
    if queued and q.msgs_free()>0:
        with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
            q.ask_next([])
    return dict(queued=queued,initial_rest=pending,rest=list(getattr(q,'hr_pair_rest',{}).values()),before=before,free=free,reserve=due,sent=sent,left=q.msg_limit-q.msg_used,short=q.msg_limit-q.msg_used<due,used=sorted(q.lane_used.get(1,set())),mode=q.ask_mode)
def dialogue_probe():
    store={}
    for slots,consent,labels,flag,held in itertools.product((2,3,4,5),(False,True),(['mount','power'],['plug','woofer','power']), (False,True),(0,1)):
        k=f'{slots}/{consent}/{len(labels)}/{flag}/{held}'
        store[k]=row={}
        for arm in ['base','QI','QIS']:
            row[arm]=conversation(arm,slots,1,consent,labels,flag,held)
        row['force']=conversation('base',slots,1,consent,labels,flag,held,'force')
        assert row['base']==row['QI']==row['QIS']
    emit('questions',store)
    print(len(store),sum(bool(a['base']['queued']) for a in store.values()),sum(bool(a['base']['sent']) for a in store.values()),sum(a['force']['short'] and not a['base']['short'] for a in store.values()))
dialogue_probe()
TALK
)
boundary=$(cat <<'BOUNDARY'
def proof():
    data={}
    for k,kw in cases('pressure'):
        a=route('QIS',**kw)
        snap=a.pop('observed')
        assert json.loads(json.dumps(a))==(given('verified-pressure')['arms']['base']['rows']|given('verified-pressure')['arms']['QIS']['rows'])[k]
        current=a['ok'] and a['order'] and not a['stop'] and not a['due'] and not a['changed']
        known=sum(1 for ident,row in snap['rows'].items() if ident not in snap['cart'] and row.get('stock_ok') and
              any(snap['rows'][j]['aisle_name']==row.get('aisle_name') and row['price']<snap['rows'][j]['price'] and
                  row['facts']['profile']==snap['rows'][j]['facts']['profile'] for j in snap['cart']))
        singles=len(snap['process'])==1 and not snap['process'][0]['reply']
        visible=current and not known
        data[k]=dict(snapshot=digest(snap),known_cheaper=known,current=current,visible=visible,one_duty=visible and singles,
           approved=a['consent'],verdict=a['verdict'],outgoing=a['actions'],total=snap['total'],choices=snap['seen'])
    for n in range(1,4):
        assert len({data[str(n)+'/'+flag]['snapshot'] for flag in ('required','none','unseen')})==1
    counts={c:dict(Counter(r['verdict'] for r in data.values() if r[c])) for c in ('current','visible','one_duty')}
    emit('evidence-boundary',dict(data=data,counts=counts))
    print(counts)
proof()
BOUNDARY
)
run_study <<<"$imports
$bound
$receipts"
run_study <<<"$imports
$bound
$parser"
run_study <<<"$imports
$bound
$talk"
```

## Changed decision paths

```bash
pilot=$(cat <<'EARLY'
sys.path.insert(0,str(p.parent/'v27-plan'))
import dispatch27 as d
@cache
def agent(arm):
    if arm=='v11':return runpy.run_path(str(race/'fork4_probe.py'))['frozen'](11)
    return d.h.load(v.write(arm))
def prepare(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1):
    a=agent(arm)
    qty=qty or [1]*len(prices)
    cats=['Table runners','Cabinet pulls','Serving trays'][:len(prices)]
    goods=[dict(id='Oak'+str(j),name=cat,brand='Leaf',aisle_name=cat,price=pr,stock_ok=True,about_text='Home',facts=dict(profile='flat')) for j,(cat,pr) in enumerate(zip(cats,prices))]
    total=sum(n*c for n,c in zip(qty,prices))
    budget=int(total+123)
    lines=[dict(category=cat,qty=n,criterion=dict(field='profile',value='flat')) for cat,n in zip(cats,qty)]
    query=' '.join(f'{n} units from the exact store category "{cat}" with "profile" exactly "flat".' for cat,n in zip(cats,qty))+f' Spend at most {budget} US cents in total.'
    c=dict(query=query,products=goods,budget=budget,hidden=None,approval=duty in ('both','approval'),lines=lines)
    q,w=d.seed(a,c)
    q.brief['budget_unit']=unit
    q.msg_limit=limit
    q.process=[]
    if duty in ('notice','both','end'):
        q.process.append(dict(when='order',messages=1,reply=False,step='Tell me the order total before buying.'))
    if duty in ('both','approval'):
        q.process.append(dict(when='order',messages=1,reply=True,step='Get my approval before placing the order.'))
    if duty=='end':q.process.append(dict(when='end',step='Before declining, send me a message.',messages=1,reply=False))
    q.held=0
    q.field_terms()
    return a,q,w,goods,qty
def route(arm,unit='usd-cents',prices=(29,),qty=None,duty='notice',limit=1,reply='Understood.',key='value',transport='normal',change=None,remaining=None,contact=False,prior=False,second=None):
    a,q,w,goods,qty=prepare(arm,unit,prices,qty,duty,limit)
    calls=[];actions=[];received=[];prompts=[];delivery=[];log=[]
    def respond(path,body):
        assert path=='/environment/call' and 'action' in body
        t=body['action'];name=t['name']
        actions.append(t)
        obj=w.respond(body)
        if name==q.ask_tool:
            msg=t['args']['note_text']
            delivery.append(msg)
            ans=reply if len(delivery)==1 else second
            if ans is not None:
                obj['observation']=ans if isinstance(ans,dict) else {key:ans}
            if transport=='replayed':obj['replayed']=True
            if transport=='absent':obj.pop('replayed')
            if transport=='terminal':obj['finished']=True
            if transport=='extra':obj['server']=True
            if transport=='step':obj['step']=float(obj['step'])
            if transport=='blank':obj['observation']=None
            if transport=='empty':obj['observation']={}
            if transport=='error':obj['observation']={'error':'not delivered'}
            if transport=='mixed':obj['observation']={'reply':'OK.','answer':'Wait.'}
            if transport=='notice':obj['observation']={'value':'Okay','notice':{'new_price':10}}
            if len(delivery)>1 and second is not None:
                w.consent=second=='Yes!'
            received.append(copy.deepcopy(obj))
        return SimpleNamespace(data=obj)
    def ask(kind,prompt,*args,**kw):
        assert kind=='gate'
        prompts.append(hashlib.sha256(prompt.encode()).hexdigest())
        if len(prompts)==1 and duty in ('both','approval'):
            return dict(call=dict(tool=q.ask_tool,args=q.message_args('May I place this order?')))
    q.ask=ask
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for row in goods:
            z=q.act(q.roles['open'],{'chosen_item_id':row['id']})
            q.rows.setdefault(row['id'],{}).update(z['observation'])
        if prior:
            q.msg_limit+=1
            q.act(q.ask_tool,q.message_args('Do you have other preferences?'))
            delivery.clear();received.clear()
        for row,n in zip(goods,qty):
            q.act(q.cart_tool,dict(article=row['id'],count_needed=n,verb_type='plus'))
        q.act(q.roles['cart_view'],{})
        assert q.cart_lines==dict(w.cart) and q.cart_total()==sum(r['price']*n for r,n in zip(goods,qty))
        if remaining is not None:q.max_steps=q.step+remaining
        if contact:q.no_contact=True
        if change=='fee':q.charges=6
        if change=='over':q.budget=q.cart_total()-1
        if change=='stock':q.rows[goods[0]['id']]['stock_ok']=False
        if change=='unknown':q.unclear=True
        if change=='currency':q.rows[goods[0]['id']]['currency']='EUR'
        if change=='money':q.money='USD'
        if change=='contradict':q.money=unit;q.rows[goods[0]['id']]['currency']='EUR'
        if change=='mismatch':q.named_rows[goods[0]['id']]=(goods[0]['aisle_name'].lower(),'rounded')
        before=q.order_key();ok=q.basket_ok();cut=len(actions)
        gate=q.gate('order')
        told=q.told_key==q.order_key()
        if change=='price':q.rows[goods[0]['id']]['price']+=1
        if change=='line':q.cart_lines[goods[0]['id']]+=1
        if change=='option':q.options[goods[0]['id']]=[('size','Large')]
        if change=='later_fee':q.charges+=1
        if change=='new_budget':q.budget-=1
        if change=='new_currency':q.money='EUR'
        if change=='later_stock':q.rows[goods[0]['id']]['stock_ok']=False
        fresh_key=q.order_key()
        due=q.gate_due('order')
        consent=q.consent==fresh_key
        stopped=q.stopped()
        if not q.finished and not q.broke and q.left()>0:
            q.act(q.buy_tool,{})
        return dict(ok=ok,gate=gate[0],told=told,due=due,consent=consent,stop=stopped,changed=before!=fresh_key,
             actions=actions[cut:],sent=delivery,responses=received,prompts=prompts,order=w.finish=='order',calls=len(prompts),
             verdict=w.verdict(),done=bool(w.finish),messages=q.msg_used,steps=q.step,count=q.env.count,reason=q.block_reason,
             soft=[x.get('where') for x in q.trace if x['kind']=='soft_crash'])
EARLY
)
run_study contacts base QI V QV IV QIV A B T <<<"$imports
$pilot
$cases
${run_panel/panel-/pilot-}"
while read -r -a fields; do
    run_study "${fields[@]}" <<<"$imports
$initial
$cases
$run_panel"
done <<'JOBS'
contacts base QI V QV IV QIV A B T
units base QI V QV IV QIV A B T
evidence base QI V QV IV QIV A B T
authority base QI V QV IV QIV A B T
temporal base QI V QV IV QIV A B T
JOBS
while read -r -a fields; do
    run_study "${fields[@]}" <<<"$second
$imports
$bound
$cases
$more
${run_panel/panel-/verified-}"
done <<'JOBS'
contacts base Q I QI S QS IS QIS QIV A B T
units base Q I QI S QS IS QIS QIV A B T
evidence base Q I QI S QS IS QIS QIV A B T
authority base Q I QI S QS IS QIS QIV A B T
temporal base Q I QI S QS IS QIS QIV A B T
binding base Q I QI S QS IS QIS QIV A B T
approval base Q I QI S QS IS QIS QIV A B T
fresh base Q I QI S QS IS QIS QIV A B T
JOBS
run_study pressure base QI S QIS QIV A <<<"$second
$imports
$stress
$pressure
${run_panel/panel-/verified-}"
run_study <<<"$imports
$proof
$pressure
$boundary"
```

## Families, retained drivers, controls and peer checks

```bash
read_rows=$(cat <<'ROWS'
exec(block('INDEPENDENT','v33-build'))
def setup34(kind):
    group,job=kind.split(':')
    if group=='planned':read=custom(job)
    elif group=='novel':read=additional(job)
    else:read,_=setup33(kind)
    return read,previous_digest(kind.replace(':','-'))
exec(block('CUSTOM','v34-plan').split('\nkind,*labels=')[0])
kind,arm=sys.argv[1:]
key=kind.replace(':','-')
v.LAB=v.LAB/arm/key
v.LAB.mkdir(exist_ok=True,parents=True)
if kind.startswith('custom:'):
    reader=experiment(kind.split(':')[1])
    ref=report(key)['QI']
    expected=ref['digest']
    count=ref['totals']['n']
else:
    reader,control=setup34(kind)
    ref=report('verified')['records'][key]
    assert control==ref['control']
    expected=ref['selected']
    count=ref['n']
after=json.loads(json.dumps(reader(arm),default=sorted))
summary=dict(n=len(after),digest=digest(after),expected=expected,**profile(arm))
if digest(after)!=expected:
    before=json.loads(json.dumps(reader('QI'),default=sorted))
    assert digest(before)==expected
    summary.update(s.compare(before,after))
    summary['before']={i:before[i] for i in summary['changes']}
save('rows-'+key,summary)
assert digest(after)==expected and len(after)==count,key
ROWS
)
scan=$(cat <<'SCAN'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
emit('scan',report)
print(arm,report['compared'])
SCAN
)
for arm in QIV QIS; do
    prefix=
    inventory=$scan
    if [[ "$arm" == QIS ]]; then
        prefix=$second
        inventory=$(cat <<'RESCAN'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
emit('selected-scan',report)
print(arm,report['compared'])
RESCAN
)
    fi
    while read -r key; do
    run_study "$key" "$arm" <<<"$prefix
$read_rows"
done <<'JOBS'
fresh:coupled
fresh:fiber
fresh:holds
fresh:pay
fresh:purchase
fresh:separate
independent:chain
independent:contracts
independent:materials
independent:owner
independent:quotes
independent:recheck
independent:statements
independent:widths
test:approval
test:build-duties
test:checkout
test:cross
test:fabric
test:fresh-confirmation
test:fresh-ending
test:fresh-fibers
test:fresh-settlement
test:fresh-statements
test:frozen-authority
test:frozen-dispatch
test:frozen-fibers
test:frozen-payment
test:groups
test:joint
test:new-authority
test:new-end
test:new-fabric
test:new-settle
test:payment
matrix:additional
matrix:build-duties
matrix:build-grants
matrix:build-offers
matrix:build-payments
matrix:build-questions
matrix:built-new-consent
matrix:built-new-items
matrix:built-new-offers
matrix:built-new-prices
matrix:buyer
matrix:extra-grants
matrix:extra-price
matrix:extra-receipts
matrix:extra-requests
matrix:extra-shade
matrix:extra-tones
matrix:final-authorization
matrix:final-charge
matrix:final-checkout
matrix:final-claims
matrix:final-new-offers
matrix:final-new-payments
matrix:final-new-permission
matrix:final-new-products
matrix:final-opening22
matrix:final-payment
matrix:final-questions
matrix:fresh-consent
matrix:fresh-payment
matrix:fresh-product
matrix:fresh-shade
matrix:new-compounds
matrix:new-consent
matrix:new-items
matrix:new-offers
matrix:new-prices
matrix:offers
matrix:physical-authorization
matrix:physical-consent
matrix:physical-duties
matrix:physical-materials
matrix:physical-offers
matrix:physical-opening
matrix:physical-owners
matrix:physical-payments
matrix:physical-questions
matrix:prompt
matrix:receipts
matrix:words
new:clock
new:signals
new:textile
new:offers
new:long
new:history
physical:request
physical:catalog
physical:detail
physical:notices
physical:offers
extra:holds
extra:fibers
extra:alternatives
extra:knowledge
extra:owners
extra:visible
extra:combined
build:reread
build:cloth
build:first
build:budget
build:notices
follow:switch
follow:corroborate
follow:contracts
follow:carriers
follow:delays
follow:quotes
follow:renewal
novel:plates
novel:compact
novel:later
novel:initial
novel:limits
novel:conditions
novel:price
planned:drift
planned:billing
planned:pressure
planned:joint
planned:inverted
planned:known
planned:two
planned:brief
planned:marked
custom:spoof
custom:authority
custom:cross
custom:echo
custom:budget
custom:notices
custom:initial
custom:billing
JOBS
    while read -r key; do
    run_study "$key" "$arm" <<<"$prefix
exec(block('RETAINED','v34-plan'))"
done <<'JOBS'
kept-approval
kept-authority
kept-challenge
kept-choice16
kept-choices
kept-delivery22
kept-dialogue
kept-display
kept-endings
kept-entry
kept-entry16
kept-evidence22
kept-extended22
kept-fields
kept-groups17
kept-interface
kept-intersections
kept-inventory
kept-owner22
kept-permission22
kept-phrasing22
kept-prior
kept-rank22
kept-refresh
kept-replay
kept-reversal
kept-scope22
kept-shop17
kept-shortages
kept-source
kept-stock16
kept-stores
kept-transport22
kept-width17
JOBS
    while read -r key; do
    run_study "$key" "$arm" <<<"$prefix
exec(block('CONTROLS','v34-plan'))"
done <<'JOBS'
check:matrix
check:panels
audit:coverage
audit:paths
audit:accepted
audit:prefix
check:interactions
check:history
check:static
diagnosis:payment15
diagnosis:trace
audit:index
audit:cost
audit:slots
audit:reserve
audit:owners
audit:approval
audit:carts
audit:recovery
check:decisions
audit:contract-opening
audit:contract-answer
audit:contract-cart
JOBS
    while read -r key; do
    run_study "$key" "$arm" <<<"$prefix
exec(block('CONTROLS','v34-plan'))"
done <<'JOBS'
check:limits
audit:timing
JOBS
    run_study "$arm" <<<"$prefix
$inventory"
done
```

## Bundle and audit

```bash
pack=$(cat <<'PACK'
def collect(root,prefix):
    return {f.stem[len(prefix):]:json.loads(f.read_bytes()) for f in sorted(root.glob(prefix+'*.json'))}
for arm,root in [('QIV',bundle_parts),('QIS',v.LAB/'selected'/'records')]:
    rows=collect(root,'rows-')
    legacy=collect(root,'legacy-')
    controls=collect(root,'final-')
    assert (len(rows),len(legacy),len(controls))==(139,34,25)
    emit(arm+'-rows',rows)
    emit(arm+'-legacy',legacy)
    emit(arm+'-controls',controls)
PACK
)
run_study <<<"$pack"
run_study <<<"$verify" > "$plan/out/verified.json"
```
