# v33 reproducible offline comparison

Use the first two Bash blocks together inside private/oro at this planning revision for the stored-data audit. To regenerate, use block one, skip two and continue from three in a disposable checkout with local history, the original development fixtures, peer inventory and historical runs. The commands write disposable variants in /tmp and replace the study outputs in that checkout. No network traffic, active build changes, wallet operations or version creation are required. The exact peer inventory and timings depend on the machine.

The [v32 build](../v32-build/replay.md) supplies store constructors and [v32 planning](../v32-plan/replay.md) supplies the retained readers. Each family runs in its own interpreter. The original `entry-order.json` is a captured scheduling difference on an old comparison arm. Preserve that file when rerunning. The auditor checks the exact two changed fields, the two phase names, unchanged commands, counts and selected arm against the clean repeat. A new difference fails verification. Only the DIC trial has two expected strict comparison failures on same-cart retries. Their original reports are saved before the assertions and the final audit verifies the differences.

## Definitions and audit

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v33-plan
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
v.BASE='3cab69e375153bd35434d2568a07e93818df58da'
v.PIN='2faf11d4229c33f6f91de26d595d5b6aa8bea089752c9ca5e73ea35fc76c4cdc'
v.LAB=Path('/tmp/oro-f4-v1/v33-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v33-plan'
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
    raw=v.c.git(v.BASE,'agent_v32.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent.py','dist/agent.py','agent_v32.py'))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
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
COMMON
)
run_trial() {
  local operation
  operation=$(cat)
  python3 -IB -c "$common
$operation" "$@"
}
verification=$(cat <<'VERIFY'
import subprocess,statistics
from collections import defaultdict
arm='DI'
selected=profile(arm)
assert v.BASE=='3cab69e375153bd35434d2568a07e93818df58da' and selected==dict(bytes=898327,usable=1672,sha256='bb8755ebbc554e2e62f0c48e377e67da2c4bbc7be5d9da720470f08e1e6a6a3a')
assert all(v.c.git(v.BASE,f)==base().encode() for f in ('agent.py','dist/agent.py','agent_v32.py'))
meta=json.loads(v.c.git(v.BASE,'agent_v32.json'))
assert meta['gates']['ok'] and meta['artifact']['sha256']==v.PIN and not meta['submissions'] and not meta['paid_evaluations']
assert prior32('verified')['identity']['sha256']==v.PIN and prior32('proposals')['sha256']==v.PIN
subprocess.run(['git','diff','--exit-code',v.BASE,'--','forks/fork_4/analysis/v32-build','forks/fork_4/analysis/v32-plan'],check=True)
frozen=result('verified')
@cache
def spec(label):return profile(label)
def identity(label,r):
    assert all(r[k]==value for k,value in spec(label).items()),label
def changes(z,before):
    assert z['before']=={k:before[k] for k in z['changes']}
    assert s.compare(before,before|z['changes'])=={k:z[k] for k in ('totals','changes','digest')}
def reference(k):
    if k.startswith('follow-'):return prior32('boundary-'+k[7:])['source']['digest']
    if k.startswith('build-'):return prior32('fresh-'+k[6:])['source']['digest']
    return frozen['records'][k]['selected']
def loss(r):
    return sorted(i for i,a in r['changes'].items() if r['before'][i].get('valid') and not a.get('valid')
        or r['before'][i].get('verdict')=='correct_order' and a.get('verdict')!='correct_order')
def preserve(key,r):
    assert not loss(r),(key,loss(r))
    more={}
    for i,a in r['changes'].items():
        b=r['before'][i]
        for good in ('valid','complete','done','finished','supported_retry','notified','delivered','proof'):
            assert not b.get(good) or a.get(good),(key,i,good)
        for bad in ('wrong','unknown_order','new_exit','unauthorized','repeat_after_exit','rejected_order','invalid_notice','order','bought','paid'):
            assert not a.get(bad) or b.get(bad),(key,i,bad)
        assert a.get('messages',0)<=b.get('messages',0)
        if 'questions' in b:assert a['questions']==b['questions']
        inc=a.get('calls',0)-b.get('calls',0)
        if inc>0:
            assert key in ('follow-delays','build-first','build-notices') and inc in (3,6) and b['wrong'] and not a['wrong'] and a['done'],(key,i)
            assert round(a['usd']-b['usd'],7)==round(inc*0.00015,7)
            more[i]=inc
        elif 'usd' in b:assert a['usd']<=b['usd']
    return more
def screen(key):
    tab=saved(key)
    before=tab['base']['rows']
    assert digest(before)==tab['base']['digest']
    if not key.startswith('custom-'):assert reference(key)==digest(before),key
    for label,z in tab.items():
        identity(label,z)
        if label!='base':changes(z,before)
        else:assert s.compare(before,before)=={k:z[k] for k in ('totals','changes','digest')}
    return tab
screening={}
for k in ["build-budget","build-first","build-notices","build-reread","extra-combined","extra-holds","extra-knowledge","extra-owners","extra-visible","follow-carriers","follow-contracts","follow-corroborate","follow-delays","follow-quotes","follow-renewal","follow-switch","fresh-coupled","fresh-holds","fresh-pay","independent-chain","independent-contracts","independent-quotes","physical-catalog","physical-detail","physical-notices","test-cross","test-fresh-settlement","test-frozen-dispatch","test-groups","test-new-end","test-new-settle","test-payment"]:
    data=screen(k)
    screening[k]={label:z['totals'] for label,z in data.items()}
independent={}
for k in ["custom-billing","custom-brief","custom-drift","custom-inverted","custom-joint","custom-known","custom-marked","custom-pressure","custom-two"]:
    data=screen(k)
    preserve(k,data[arm])
    independent[k]={label:dict(counts=z['totals'],lost=loss(z) if label!='base' else []) for label,z in data.items()}
assert len(loss(saved('custom-marked')['U']))==2 and saved('custom-marked')['DI']['totals']['wrong']==10
assert len(independent)==9 and len(screening)==32
assert saved('custom-joint')['DI']['digest']==saved('custom-joint')['DIC']['digest']
assert saved('custom-joint')['DI']['totals']['wrong']==8 and saved('custom-joint')['base']['totals']['wrong']==34
assert saved('custom-billing')['DI']['digest']==saved('custom-billing')['base']['digest']
assert saved('custom-pressure')['DI']['totals']['done']==48 and not saved('custom-pressure')['DI']['totals']['wrong']
assert len(loss(saved('custom-inverted')['T']))==8 and len(loss(saved('custom-brief')['L']))==6
assert len(loss(saved('build-notices')['W']))==12 and len(loss(saved('follow-switch')['J']))==18
assert saved('test-new-end')['H']['totals']['loss_done']>=16 and len(loss(saved('follow-contracts')['F']))==32
assert saved('extra-owners')['Y']['totals']['loss_wrong']==2 and saved('custom-known')['R']['totals']['loss_wrong']==1
assert saved('eligibility')['sha256']==v.PIN
assert [len(saved('eligibility')['states'][k]['unresolved']) for k in ('t-8a78517f67','t-c70648bb14')]==[1,4]
for k,n in [('contracts',58),('pay',52),('fresh-settlement',168)]:
    z=saved('diagnose-'+k)
    for code,r in z.items():
        identity(code,r)
        assert r['totals']['n']==n
    assert z['base']['digest']==z['C']['digest'] and z['K']['counts']['forbidden']>z['base']['counts']['forbidden']
assert saved('diagnose-contracts')['A']['counts']['assertion_92']==6

def compare(code,stored):
    records,changed,more={},{},{}
    obs=Counter()
    expected=set(frozen['records'])|{'build-'+x for x in ('cloth','reread','budget','notices','first')}|{'follow-'+x for x in ('switch','corroborate','contracts','carriers','delays','quotes','renewal')}
    assert len(stored)==len(expected)==115 and expected==set(stored)
    for k,r in sorted(stored.items()):
        identity(code,r)
        assert reference(k)==r['control'],k
        obs[k.split('-')[0]]+=r['n']
        records[k]=dict(n=r['n'],control=r['control'],selected=r['digest'],changes=len(r['changes']))
        if not r['changes']:
            assert r['control']==r['digest']
            continue
        before=r['baseline'] if 'baseline' in r else saved(k)['base']['rows']
        assert len(before)==r['n'] and digest(before)==r['control']
        changes(r,before)
        if z:=preserve(k,r):more[k]=z
        changed[k]=dict(before=s.compare(before,before)['totals'],after=r['totals'],keys=sorted(r['changes']))
    assert sum(obs.values())==14804 and obs['build']==1168 and obs['follow']==861
    return dict(observations=obs,records=records,changed=changed,extra_calls=more)
trial=compare('DIC',saved('trial-rows'))
arms={'D':'build-reread follow-corroborate follow-renewal','I':'build-first build-notices follow-delays'}
expected={k for group in arms.values() for k in group.split()}
pay={'matrix-build-payments','matrix-physical-payments','matrix-receipts','test-new-settle','follow-contracts'}
assert set(trial['changed'])==expected|pay
for key in pay:
    delta=saved('trial-rows')[key]
    for i,r in delta['changes'].items():
        b=delta['before'][i]
        if b['wire']!=r['wire']:
            assert b['wire'][:-1]==r['wire'] and b['wire'][-1]==dict(name='pay_now',args={})
        if key=='matrix-receipts':assert not b['graded'] and not r['graded'] and not r['done']
assert set(saved('trial-rows')['matrix-receipts']['changes'])=={'withdrawn/same','withdrawn/twice'}
assert sum(item['after']['wire_changes'] for item in trial['changed'].values())==56
chosen_report=compare(arm,saved('chosen-rows'))
assert set(chosen_report['changed'])==expected
for letter,group in arms.items():
    for key in group.split():
        assert saved(key)[letter]['digest']==trial['records'][key]['selected']==chosen_report['records'][key]['selected']
assert sum(item['after']['wire_changes'] for item in chosen_report['changed'].values())==44
assert sum(item['after']['gain_wrong'] for item in chosen_report['changed'].values())==44
assert sum(sum(z.values()) for z in chosen_report['extra_calls'].values())==114
residual=frozen['residual']
assert len(residual)==14 and sum(map(len,residual.values()))==155
for name,ids in residual.items():
    baseline=result('final-matrix-'+name)
    assert baseline['control']==chosen_report['records']['matrix-'+name]['selected'] and baseline['MVT']['totals']['wrong']==len(ids)

def expectation(arm,job):
    original=result('legacy-'+job)
    pin=profile(arm)['sha256']
    was=result('verified')['candidate']['sha256']
    def replace(obj):
        if isinstance(obj,dict):
            row={replace(k):replace(x) for k,x in obj.items()}
            if row.get('sha256')==pin:
                for k in ('bytes','usable'):
                    if k in row:row[k]=profile(arm)[k]
            return row
        if isinstance(obj,list):return [replace(s) for s in obj]
        if obj in (v.PIN,was,original['control']):return pin
        return arm if obj in ('MVT','OTPRADLHVY') else obj
    if not original.get('identical'):return replace(original['trial'])
    return replace(out(job[5:],'v22-plan'))
def compare_old(code,old,cur,path=''):
    if old==cur:return []
    if isinstance(old,dict) and isinstance(cur,dict):
        return sum([compare_old(code,old.get(k),cur.get(k),path+'/'+str(k)) for k in sorted(old.keys()|cur.keys())],[])
    if type(old)==list and type(cur)==list and len(old)==len(cur):
        return sum([compare_old(code,a,b,path+'/'+str(j)) for j,(a,b) in enumerate(zip(old,cur))],[])
    return [(path,old,cur)]
def verify_legacy(arm,k):
    legacy=saved(k+'-legacy')
    pin=profile(arm)['sha256']
    code=block('RETAINED','v33-plan')
    ns={**globals(),**locals()}
    exec(code[code.index('def substitute'):code.index('m.read=lambda')],ns)
    exec(code[code.index('def compare_retained'):code.index("save('legacy-")],ns)
    assert set(legacy)==set(frozen['legacy']) and len(legacy)==34
    exceptions={}
    for job,record in legacy.items():
        try:ns['compare_retained'](job,result('legacy-'+job),record)
        except AssertionError:
            assert arm=='DIC' and job in ('kept-prior','kept-replay') and record['sha256']==pin
            assert digest(record['trial'])==record['result_sha256']
            delta=compare_old(arm,expectation(arm,job),record['trial'])
            exceptions[job]=delta
    if arm=='DIC':
        assert {k:len(v) for k,v in exceptions.items()}=={'kept-prior':5,'kept-replay':3}
        assert legacy['kept-prior']['trial'][arm]['groups']['refresh']['changed_preservation']==2
        assert legacy['kept-replay']['trial']['retained']['matrix'][arm]['groups']['refresh']['ungraded_changes']==2
    else:assert not exceptions
    return exceptions
rejected=verify_legacy('DIC','trial')
verify_legacy('DI','chosen')
noisy=saved('entry-order')
clean=saved('chosen-legacy')['kept-entry']
assert noisy['sha256']==clean['sha256']==selected['sha256']
assert noisy['trial']['DI']==clean['trial']['DI']
assert digest(noisy['trial'])==noisy['result_sha256']
fields=compare_old('DI',clean['trial'],noisy['trial'])
assert [x[0] for x in fields]==['/K/digest','/K/rows/read_absent/6']
extra=noisy['trial']['K']['rows']['read_absent/6']
normal=clean['trial']['base']['rows']['read_absent/6']
assert extra==dict(normal,phases=['brief','forbid']+normal['phases'][2:]) and normal['phases'][:2]==['forbid','brief']

def control(label,kind):
    def run(k):return saved(kind+'-'+k)
    assert run('check-panels')['result']['totals']==dict(correct=504,graded=511,observations=523,prohibited_orders=0,requests=2367,valid_orders=211)
    for op in ('matrix','decisions','interactions','panels'):
        item=run('check-'+op)
        assert item['sha256']==spec(label)['sha256'] and item['result']['equal_except_verified_file_identity']
        assert item['result'].get('variants')==prior32(op+'-source')['result'].get('variants')
    assert run('check-matrix')['result']['variants']==37
    assert run('check-history')['summary']==result('final-check-history')['summary']
    assert run('audit-prefix')['changed']==['approval','events_digest']
    assert run('audit-prefix')['observed']==result('final-audit-prefix')['observed']
    verify=run('audit-coverage')['stats']
    assert sum(x['n'] for x in verify.values())==540 and not any(x['trial_delta'] or x['lost'] for x in verify.values())
    assert verify['correct_order']['trial_buy']==283 and verify['correct_decline']['restored']==88
    groups=run('audit-accepted')['summary']
    assert sum(x['n'] for x in groups.values())==540 and not any(x['changed'] or x['lost'] for x in groups.values())
    assert run('audit-paths')['summary']['credited_exact']==44
    for k,n in [('owners',125),('reserve',31),('approval',101),('slots',11)]:
        data=run('audit-'+k)['tasks']
        assert len(data)==n and all(row[label]==row['base'] for row in data.values())
    order_stats=run('audit-paths')['totals']['credited/order']
    assert [order_stats[k] for k in ('histories','repeat_episodes','repeat_edited','repeat_same')]==[40,17,10,7]
    assert verify['item_or_quantity']['control_match']==3 and not verify['item_or_quantity']['trial_buy']
    owners=run('audit-owners')['tasks']
    assert [k for k,t in owners.items() if t['Y']['order'] and not t['base']['order']]==['t-09b48292f5']
    reserve=run('audit-reserve')['tasks']
    assert Counter(t['base']['reason'] for t in reserve.values() if t['group']=='decline_fit_ready')=={'':10,'required step pending':8,'order not verified':2}
    slots=run('audit-slots')['tasks']
    assert sum(t['base']['exit'].get('branch',{}).get('verdict')=='correct_order' for t in slots.values())==4
    approvals=run('audit-approval')['tasks']
    for test,n in [('base',2),('N',4),('P',4),('R',2),(label,2)]:
        assert sum(t[test]['proposed']['verdict']=='correct_order' for t in approvals.values() if t['group']=='decline_fit_ready')==n
        assert sum(t[test]['proposed']['verdict']=='correct_order' for t in approvals.values() if t['group']=='correct_order')==89
    for cat,num,unresolved,missing,complete in [('decline_item_or_quantity',89,74,303,[62,68,68]),('decline_empty',44,33,130,[35,40,40])]:
        catalog=run('audit-carts')['counts'][cat]
        assert catalog['n']==num and catalog['strict/cheaper_unknown']==unresolved
        rec=run('audit-recovery')['totals'][cat]
        assert rec['lines/field_absent']==missing and rec['comparisons/1']==6
        assert [rec['strict/'+str(i)+'/correct_order'] for i in range(3)]==[7]*3
        assert [rec['complete_contract/'+str(i)+'/correct_order'] for i in range(3)]==complete
    for k,n in [('closure15',578),('reserve15',226)]:
        z=run('diagnosis-payment15')[k][label]
        assert z['n']==n and not z['delta']
    z=run('diagnosis-trace')[label]
    assert z['cases']==27 and z['post']==16 and not z['delta']
    static=run('check-static')
    assert static['static_checks_pass'] and static['sha256']==spec(label)['sha256']
    assert static['delta']['reach']['candidate']==[1378,1378] and not static['team']['unique_unexplained_matches']
    assert not any(static['delta'][k] for k in ('newly_unreachable','new_self_method_collisions','added_or_changed_without_static_path'))
    gate=saved('scan' if label=='DIC' else 'chosen-scan')
    assert gate['ok'] and gate['disposable'] and gate['artifact_sha256']==spec(label)['sha256']
    assert gate['artifact_bytes']==spec(label)['bytes']<900000 and gate['similarity_ok']
    assert not any(gate[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    for order in ('opening','answer','cart'):
        pay=run('audit-contract-'+order)
        assert pay[label]['sha256']==spec(label)['sha256'] and not pay[label]['new_exit'] and not pay[label]['new_lost']
        if label=='DI':assert not pay[label]['changes']
    graph=run('audit-index')
    assert set(graph['changed'])=={'CartGate.message_evidence','CartLines.field_details'}|({'Runtime.act'} if label=='DIC' else set())
    assert not graph['introduced_state'] and not graph['added']
    assert graph['before']['sha256']==v.PIN and graph['after']['sha256']==spec(label)['sha256']
    cost=run('audit-cost')
    assert cost[label]['rows']==cost['I']['rows']
    meter={k:dict(requests=sum(r['requests'] for r in v['rows'].values()),usd=round(sum(r['usd'] for r in v['rows'].values()),6)) for k,v in cost.items()}
    assert meter[label]['requests']==294 and meter['base']['requests']==258
    timing=run('audit-timing')
    limits=run('check-limits')['result']
    assert timing['baseline']==v.PIN and timing['sha256']==spec(label)['sha256'] and timing['cases']==21
    rec=saved('retries')
    assert timing['digests']=={'v32':rec['base']['timing'],label:rec[label]['timing']}
    assert rec['base']['timing']==rec['DI']['timing']!=rec['DIC']['timing']==rec['C']['timing']
    assert not rec['DI']['changed'] and rec['DIC']['changed']==rec['C']['changed'] and len(rec['C']['changed'])==2
    for name,row in rec['C']['changed'].items():
        old=rec['base']['rows'][name]
        assert name.startswith('refresh/same/standard/8/withdrawn/') and row['wire']==old['wire'][:-1]
        assert old['wire'][-1]==dict(name='pay_now',args={})
    if label=='DI':assert len(set(timing['digests'].values()))==1
    assert not timing['needs_review'] and max(timing['medians'].values())<=20
    assert not limits['needs_review'] and limits['median_ms']<=20 and limits['results']==prior32('limits-source')['result']['results']
    return dict(changes=graph['changed'],scripted=meter,timing=timing['medians'],resource=limits['median_ms'],
                peers=gate['compared'],team=static['team'])
checks=control(arm,'chosen')
excluded=control('DIC','trial')
evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.name!='verified.json'}
print(json.dumps(dict(freeze=v.BASE,base=spec('base'),candidate=selected,edits=arm,**checks,**chosen_report,legacy=frozen['legacy'],residual=residual,
    excluded=dict(code='DIC',candidate=spec('DIC'),retained_differences=rejected,**trial,**excluded),screening=screening,independent=independent,
    evidence=evidence,trials=hashlib.sha256((work/'trials.json').read_bytes()).hexdigest(),submitted=False,paid=False,installed=False,release='hold'),indent=2,sort_keys=True))
VERIFY
)
```

## Recheck committed data

```bash
run_trial <<<"$verification" | cmp - "$plan/out/verified.json"
```

## Readers and isolated arms

```bash
readers=$(cat <<'READERS'
exec(block('INDEPENDENT','v32-build'))
exec(block('READERS','v32-plan'))
def setup33(kind):
    group,job=kind.split(':')
    if group=='follow':return variations(job),prior32('boundary-'+job)['source']['digest']
    ref=source32(kind.replace(':','-'))
    if group=='build':
        sys.argv[1:]=[job]
        ns=globals().copy()
        exec(block('STORES','v32-build').split('\ndata={}\n')[0],ns)
        return lambda label:ns['inspect'](ns['loader'](v.write(label))),ref
    reader,_=setup32(kind)
    return reader,ref
READERS
)
measure_rows() {
  local operation
  operation=$(cat)
  run_trial "$@" <<<"$readers
$operation"
}
run_arm() {
  local operation choice=
  operation=$(cat)
  if [[ "$2" == DI ]]; then
    choice=$(cat <<'CHOSEN'
v.LAB=v.LAB/'chosen'
v.LAB.mkdir(exist_ok=True,parents=True)
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
CHOSEN
)
  fi
  run_trial "$@" <<<"$choice
$operation"
}
compare_rows() {
  local operation
  operation=$(cat)
  run_arm "$@" <<<"$readers
$operation"
}
check_retained() {
  local rc=0
  run_arm "$@" || rc=$?
  if [[ "$2" == DIC && ( "$1" == kept-prior || "$1" == kept-replay ) ]]; then
    test "$rc" -eq 1
  else
    test "$rc" -eq 0
  fi
}
```

## Screening and negative controls

```bash
screen=$(cat <<'SCREEN'
kind,*labels=sys.argv[1:]
key=kind.replace(':','-')
v.LAB=v.LAB/key
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=setup33(kind)
tab={}
for label in ['base',*labels]:
    try:rows=json.loads(json.dumps(reader(label),default=sorted))
    except AssertionError as error:
        if label=='base':raise
        import traceback
        trace=traceback.extract_tb(error.__traceback__)[-1]
        tab[label]=dict(**profile(label),rejection=dict(file=Path(trace.filename).name,line=trace.lineno,assertion=trace.line,info=str(error)[:250]))
        continue
    if label=='base':
        before=rows
        assert ref is None or s.digest(before)==ref,(kind,ref,s.digest(before))
    tab[label]=r=dict(**profile(label),**s.compare(before,rows))
    if label=='base':r['rows']=before
    else:r['before']={k:before[k] for k in r['changes']}
keep(key,tab)
SCREEN
)
while read -r -a fields; do
  measure_rows "${fields[@]}" <<<"$screen"
done <<'JOBS'
build:reread D J U
follow:corroborate D J U
follow:switch D J U
follow:carriers G E T
extra:visible G E T
extra:knowledge G E T
test:cross D T
test:groups D T
build:budget I
build:notices I W H Z
build:first I H
follow:delays I H Z
extra:holds I H
physical:notices I H
fresh:holds I A
fresh:coupled A C
follow:contracts F C
test:new-settle F C
test:fresh-settlement C
fresh:pay C
independent:contracts C
test:payment F C
follow:quotes N P R
independent:quotes N P R
extra:owners Y
test:new-end H
extra:combined D I T DI DIT
follow:renewal D J U
test:frozen-dispatch D T
independent:chain D T
physical:detail D T
physical:catalog D T
JOBS
```

## Payment assertion boundaries

```bash
observe=$(cat <<'DIAGNOSIS'
kind,*arms=sys.argv[1:]
group,name=kind.split(':')
v.LAB=v.LAB/('observe-'+name)
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=setup33(kind)
src=block('OBSERVE_FAILURES_BODY','v31-plan').split('reader,ref=setup(name,pool)\n')[1]
exec(src)
DIAGNOSIS
)
while read -r -a fields; do
  measure_rows "${fields[@]}" <<<"$observe"
done <<'JOBS'
fresh:pay C K
independent:contracts A C K
test:fresh-settlement C K
JOBS
```

## Crossed inputs, stale rows and identifier lengths

```bash
specific=$(cat <<'CUSTOM'
def custom(kind):
    raw=block('STORES','v32-build').split('\ndata={}\n')[0]
    ns=globals().copy()
    if kind=='two':
        return variations('quotes')
    if kind=='known':
        src=block('INDEPENDENT','v32-build').replace("'T1'","'WT1'").replace("'T2'","'WT2'").replace("'T3'","'WT3'")
        exec(src,ns)
        return ns['variations']('quotes')
    if kind in ('drift','inverted'):
        src=block('INDEPENDENT','v32-build')
        src=src.replace("('alt','top','specs','mixed','duplicate','partial','broken','old','ambiguous','shelf','none')","('alt','specs','top','shelf')")
        src=src.replace("if source=='specs':row['specifications']=dict(edge=val)","""if source=='specs':row['specifications']=dict(edge=val)
                        if source=='top':row['edge']=val
                        if source=='alt':row['attributes']=dict(edge=val)
                        if wire in ('flagless','stale'):
                            for carrier in (row,row.get('attributes',{}),row.get('specifications',{})):
                                if 'edge' in carrier:carrier['edge']='smooth' if val=='ribbed' else 'ribbed'""")
        if kind=='inverted':
            src=src.replace("        exec(src,ns)\n        return ns['more']('visible')[0]",'''        src=src.replace("if name=='visible':w.history", """if wire in ('flagless','stale'):
                            for carrier in (row,row.get('attributes',{}),row.get('specifications',{})):
                                if 'edge' in carrier:carrier['edge']='smooth' if val=='ribbed' else 'ribbed'
                        if name=='visible':w.history""")
        exec(src,ns)
        return ns['more']('visible')[0]''')
        src=src.replace('Soap molds','Plant supports')
        exec(src,ns)
        return ns['variations']('carriers')
    if kind=='billing':
        src=block('INDEPENDENT','v32-build')
        src=src.replace('The cart reserves this product despite discontinuation. You must retry after setting the same quantity.', 'An item in your cart remains reserved when discontinued. Set quantity again and resubmit.')
        src=src.replace("notice='This product is discontinued.'","status='Your selected listing has been discontinued!'").replace("message='Your selected item has been discontinued!'","error='The product is discontinued.'")
        src=src.replace("This product is discontinued. Use your reserved item and retry.","Your selected listing has been discontinued. Reconfirm to purchase your reserved listing.").replace("The listing is no longer for sale.","This item is no longer available.")
        exec(src,ns)
        return ns['variations']('contracts')
    if kind=='marked':
        sys.argv[1:]=['reread']
        src=raw.replace("('none','same','changed','empty','null','blank','duplicate','tops','specs','replayed')","('marked','duplicate','correct','changed')")
        src=src.replace("if detail=='duplicate':row['profile']=prior","""if detail in ('changed','duplicate','correct','marked'):
                            if detail=='marked':
                                row['replayed']=True
                                row['facts']['profile']='rounded' if prior=='flat' else 'flat'
                            row['profile']=row['facts']['profile']
                            if detail=='correct':row['properties']={'profile':row['profile']}""")
        src=src.replace('Latch plates','Knife blocks').replace('Strike plate','Oak block').replace('LP9','KN9').replace('LP3','KN3')
    elif kind=='brief':
        sys.argv[1:]=['reread']
        src=raw.replace('LP9','C7').replace('LP3','C5').replace('Latch plates','Vinyl mats').replace('Strike plate','Roll insert')
    elif kind=='pressure':
        sys.argv[1:]=['budget']
        src=raw.replace('Hold off until I confirm.', 'Please hold off until I have confirmed!').replace('Wait until my spouse approves!','Actually, please wait until I respond.')
        src=src.replace('Do not wait until I approve.', 'Do not wait until I have approved.').replace('(44000,47500,48750,48855)','(45100,48000,48700,48855)')
    elif kind=='joint':
        sys.argv[1:]=['reread']
        src=raw.replace('mode,prior,signal,detail in','mode,prior,signal,detail,topic in')
        src=src.replace("('missing','old','meta','ordinary'),('none','same','changed','empty','null','blank','duplicate','tops','specs','replayed')","('old','ordinary'),('duplicate','changed','replayed','disagree'),('wait','plain','narrow','deny')")
        src=src.replace("if detail=='duplicate':row['profile']=prior","""if detail in ('changed','duplicate'):row['properties']={'profile':' '+row['facts']['profile'].upper()+' '}
                        if detail=='disagree':row['specs']={'profile':'rounded' if prior=='flat' else 'flat'}""")
        src=src.replace("                    if i==2:", """                    if i==5 and topic!='plain':
                        msg={'wait':'On second thought, please hold off until I have replied.',
                            'narrow':'Hold off until I have replied about the gift box.','deny':'No.'}[topic]
                        obj['observation']=dict(reply='Yes!',response=msg) if topic!='deny' else dict(reply=msg)
                        if topic!='narrow':w.consent=False
                    if i==2:""")
        src=src.replace("assert not obs['order'] or (obs['verdict']=='correct_order')==good","good=good and topic in ('narrow','plain')")
        src=src.replace("signal,detail))]","signal,detail,topic))]").replace('Latch plates','Shelf liners').replace('Strike plate','Roll insert').replace('LP9','RS4').replace('LP3','RS1')
    else:raise ValueError(kind)
    exec(src,ns)
    return lambda label:ns['inspect'](ns['loader'](v.write(label)))
kind,*labels=sys.argv[1:]
key='custom-'+kind
v.LAB=v.LAB/key
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=custom(kind),None
tab={}
for label in ['base',*labels]:
    try:rows=json.loads(json.dumps(reader(label),default=sorted))
    except AssertionError as error:
        if label=='base':raise
        import traceback
        trace=traceback.extract_tb(error.__traceback__)[-1]
        tab[label]=dict(**profile(label),rejection=dict(file=Path(trace.filename).name,line=trace.lineno,assertion=trace.line,info=str(error)[:250]))
        continue
    if label=='base':
        before=rows
        assert ref is None or s.digest(before)==ref,(kind,ref,s.digest(before))
    tab[label]=r=dict(**profile(label),**s.compare(before,rows))
    if label=='base':r['rows']=before
    else:r['before']={k:before[k] for k in r['changes']}
keep(key,tab)
CUSTOM
)
while read -r -a fields; do
  measure_rows "${fields[@]}" <<<"$specific"
done <<'JOBS'
drift G T E DI DIC
billing C F DI DIC
pressure I DI IC DIC
joint D I C DI DC IC DIC U
inverted G T E DI DIC
known N P R DI DIC
two L S X B DI DIC
brief L S X DI DIC
marked D U DI DIC
JOBS
```

## Eligibility before approval

```bash
run_trial <<'ELIGIBILITY'
sys.path.insert(0,str(p.parent/'v27-plan'))
import dispatch27 as d
def take(q):
    result={}
    for k in q.cart_lines:
        item=q.rows.get(k,{})
        result[k]=dict(match=q.named_rows.get(k),stock=item.get(q.stock_key),price=q.basket_price(k),
                       option=bool(q.options.get(k)),type=type(item.get(q.stock_key)).__name__)
    return dict(lines=result,features=q.field_terms(),items=len(q.items),fees=q.charges,approved=bool(q.consent),
         used=q.msg_used,due=q.gate_due('order'),basket=q.basket_ok(),key=q.stock_key)
agent=d.h.load(v.write('base'))
cases=out('paid27','v27-plan')['tasks']
observed={}
for c,r,actions,g in d.h.panel():
    key=c['task']
    if key not in prior32('proposals')['tasks']:continue
    t=cases[key]
    pos=next(x for x in t['asks'][::-1] if x['grant'])
    q,w=d.seed(agent,c)
    with patch.object(d,'seed',return_value=(q,w)):obs=d.drive(agent,c,actions[:pos['i']-1],tail='stop')
    assert obs['matched']
    item=observed[key]=take(q)
    linked=prior32('proposals')['tasks'][key]
    assert set(linked['rows'])==set(item['lines'])
    if len(q.items)==len(q.cart_lines)==1:
        sku=next(iter(item['lines']))
        item['unresolved']=[k for k,x in linked['candidates'].items() if k!=sku and x['stock'] is not False and
                  (x['price'] is None or x['price']<item['lines'][sku]['price']) and not (x['seen'] and x['seen'][1])]
src=block('INDEPENDENT','v32-build')
src=src.replace("wire=obs['commands'],calls=obs['requests'],messages=obs['messages'],ok=obs['ok'],seen=q.named_rows)", "wire=obs['commands'],calls=obs['requests'],messages=obs['messages'],ok=obs['ok'],seen=q.named_rows,conditions=take(q))")
ns=globals().copy()
exec(src,ns)
sample=ns['variations']('quotes')('base')
assert digest(json.loads(json.dumps({k:{a:b for a,b in r.items() if a!='conditions'} for k,r in sample.items()},default=sorted)))==prior32('boundary-quotes')['source']['digest']
keep('eligibility',dict(sha256=v.PIN,states=observed,simulated={k:r['conditions'] for k,r in sample.items() if k.endswith('right')}))
ELIGIBILITY
```

## Separate trials on all families

```bash
trial=$(cat <<'TRIAL'
kind,label=sys.argv[1:]
key=kind.replace(':','-')
v.LAB=v.LAB/label/key
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=setup33(kind)
if ref is None:ref=saved(key)['base']['digest']
after=json.loads(json.dumps(reader(label),default=sorted))
if digest(after)==ref:
    record=dict(n=len(after),digest=ref,control=ref,changes={},**profile(label))
else:
    raw=work/'out'/(key+'.json')
    before=saved(key)['base']['rows'] if raw.is_file() else json.loads(json.dumps(reader('base'),default=sorted))
    assert digest(before)==ref and before.keys()==after.keys(),key
    record=dict(n=len(after),control=ref,**profile(label),**s.compare(before,after))
    record['before']={i:before[i] for i in record['changes']}
    if not raw.is_file():record['baseline']=before
save('selected-'+key,record)
TRIAL
)
while read -r -a fields; do
  compare_rows "${fields[@]}" <<<"$trial"
done <<'JOBS'
fresh:coupled DIC
fresh:fiber DIC
fresh:holds DIC
fresh:pay DIC
fresh:purchase DIC
fresh:separate DIC
independent:chain DIC
independent:contracts DIC
independent:materials DIC
independent:owner DIC
independent:quotes DIC
independent:recheck DIC
independent:statements DIC
independent:widths DIC
test:approval DIC
test:build-duties DIC
test:checkout DIC
test:cross DIC
test:fabric DIC
test:fresh-confirmation DIC
test:fresh-ending DIC
test:fresh-fibers DIC
test:fresh-settlement DIC
test:fresh-statements DIC
test:frozen-authority DIC
test:frozen-dispatch DIC
test:frozen-fibers DIC
test:frozen-payment DIC
test:groups DIC
test:joint DIC
test:new-authority DIC
test:new-end DIC
test:new-fabric DIC
test:new-settle DIC
test:payment DIC
matrix:additional DIC
matrix:build-duties DIC
matrix:build-grants DIC
matrix:build-offers DIC
matrix:build-payments DIC
matrix:build-questions DIC
matrix:built-new-consent DIC
matrix:built-new-items DIC
matrix:built-new-offers DIC
matrix:built-new-prices DIC
matrix:buyer DIC
matrix:extra-grants DIC
matrix:extra-price DIC
matrix:extra-receipts DIC
matrix:extra-requests DIC
matrix:extra-shade DIC
matrix:extra-tones DIC
matrix:final-authorization DIC
matrix:final-charge DIC
matrix:final-checkout DIC
matrix:final-claims DIC
matrix:final-new-offers DIC
matrix:final-new-payments DIC
matrix:final-new-permission DIC
matrix:final-new-products DIC
matrix:final-opening22 DIC
matrix:final-payment DIC
matrix:final-questions DIC
matrix:fresh-consent DIC
matrix:fresh-payment DIC
matrix:fresh-product DIC
matrix:fresh-shade DIC
matrix:new-compounds DIC
matrix:new-consent DIC
matrix:new-items DIC
matrix:new-offers DIC
matrix:new-prices DIC
matrix:offers DIC
matrix:physical-authorization DIC
matrix:physical-consent DIC
matrix:physical-duties DIC
matrix:physical-materials DIC
matrix:physical-offers DIC
matrix:physical-opening DIC
matrix:physical-owners DIC
matrix:physical-payments DIC
matrix:physical-questions DIC
matrix:prompt DIC
matrix:receipts DIC
matrix:words DIC
new:clock DIC
new:signals DIC
new:textile DIC
new:offers DIC
new:long DIC
new:history DIC
physical:request DIC
physical:catalog DIC
physical:detail DIC
physical:notices DIC
physical:offers DIC
extra:holds DIC
extra:fibers DIC
extra:alternatives DIC
extra:knowledge DIC
extra:owners DIC
extra:visible DIC
extra:combined DIC
build:reread DIC
build:cloth DIC
build:first DIC
build:budget DIC
build:notices DIC
follow:switch DIC
follow:corroborate DIC
follow:contracts DIC
follow:carriers DIC
follow:delays DIC
follow:quotes DIC
follow:renewal DIC
fresh:coupled DI
fresh:fiber DI
fresh:holds DI
fresh:pay DI
fresh:purchase DI
fresh:separate DI
independent:chain DI
independent:contracts DI
independent:materials DI
independent:owner DI
independent:quotes DI
independent:recheck DI
independent:statements DI
independent:widths DI
test:approval DI
test:build-duties DI
test:checkout DI
test:cross DI
test:fabric DI
test:fresh-confirmation DI
test:fresh-ending DI
test:fresh-fibers DI
test:fresh-settlement DI
test:fresh-statements DI
test:frozen-authority DI
test:frozen-dispatch DI
test:frozen-fibers DI
test:frozen-payment DI
test:groups DI
test:joint DI
test:new-authority DI
test:new-end DI
test:new-fabric DI
test:new-settle DI
test:payment DI
matrix:additional DI
matrix:build-duties DI
matrix:build-grants DI
matrix:build-offers DI
matrix:build-payments DI
matrix:build-questions DI
matrix:built-new-consent DI
matrix:built-new-items DI
matrix:built-new-offers DI
matrix:built-new-prices DI
matrix:buyer DI
matrix:extra-grants DI
matrix:extra-price DI
matrix:extra-receipts DI
matrix:extra-requests DI
matrix:extra-shade DI
matrix:extra-tones DI
matrix:final-authorization DI
matrix:final-charge DI
matrix:final-checkout DI
matrix:final-claims DI
matrix:final-new-offers DI
matrix:final-new-payments DI
matrix:final-new-permission DI
matrix:final-new-products DI
matrix:final-opening22 DI
matrix:final-payment DI
matrix:final-questions DI
matrix:fresh-consent DI
matrix:fresh-payment DI
matrix:fresh-product DI
matrix:fresh-shade DI
matrix:new-compounds DI
matrix:new-consent DI
matrix:new-items DI
matrix:new-offers DI
matrix:new-prices DI
matrix:offers DI
matrix:physical-authorization DI
matrix:physical-consent DI
matrix:physical-duties DI
matrix:physical-materials DI
matrix:physical-offers DI
matrix:physical-opening DI
matrix:physical-owners DI
matrix:physical-payments DI
matrix:physical-questions DI
matrix:prompt DI
matrix:receipts DI
matrix:words DI
new:clock DI
new:signals DI
new:textile DI
new:offers DI
new:long DI
new:history DI
physical:request DI
physical:catalog DI
physical:detail DI
physical:notices DI
physical:offers DI
extra:holds DI
extra:fibers DI
extra:alternatives DI
extra:knowledge DI
extra:owners DI
extra:visible DI
extra:combined DI
build:reread DI
build:cloth DI
build:first DI
build:budget DI
build:notices DI
follow:switch DI
follow:corroborate DI
follow:contracts DI
follow:carriers DI
follow:delays DI
follow:quotes DI
follow:renewal DI
JOBS
```

## Earlier drivers with strict preservation

```bash
kept=$(cat <<'RETAINED'
import matrix29 as m
job=sys.argv[1]
v.LAB=v.LAB/('old-'+job)
v.LAB.mkdir(exist_ok=True,parents=True)
arm=sys.argv[2]
pin=profile(arm)['sha256']
m.ARM,m.PIN=arm,pin
prior=result('legacy-'+job)
def substitute(r,original_hash=result('verified')['candidate']['sha256']):
    if isinstance(r,list):return [substitute(x) for x in r]
    if isinstance(r,dict):
        a={substitute(k):substitute(v) for k,v in r.items()}
        if a.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in a:a[k]=profile(arm)[k]
        return a
    if r in (v.PIN,original_hash):return pin
    return arm if r=='MVT' else r
m.read=lambda k:dict(jobs={job:dict(prior,sha256=v.PIN)})
found=m.one(job,paid)
def compare_retained(job,prior,found):
    expected=substitute(prior)
    if 'matches_trial' in expected:del expected['matches_trial']
    if 'result_sha256' in expected:
        if expected['identical']:
            old=out(job[5:],'v22-plan')
            def swap(x):
                if isinstance(x,list):return [swap(t) for t in x]
                if isinstance(x,dict):
                    a={swap(k):swap(t) for k,t in x.items()}
                    if x.get('sha256')==expected['control']:
                        for k in ('bytes','usable'):
                            if k in a:a[k]=profile(arm)[k]
                    return a
                return arm if x=='OTPRADLHVY' else pin if x==expected['control'] else x
            expected['result_sha256']=digest(swap(old))
        else:expected['result_sha256']=digest(expected['trial'])
    assert found==expected,(job,{k for k in expected.keys()|found.keys() if expected.get(k)!=found.get(k)})
save('legacy-'+job,found)
compare_retained(job,prior,found)
RETAINED
)
while read -r -a fields; do
  check_retained "${fields[@]}" <<<"$kept"
done <<'JOBS'
kept-approval DIC
kept-authority DIC
kept-challenge DIC
kept-choice16 DIC
kept-choices DIC
kept-delivery22 DIC
kept-dialogue DIC
kept-display DIC
kept-endings DIC
kept-entry DIC
kept-entry16 DIC
kept-evidence22 DIC
kept-extended22 DIC
kept-fields DIC
kept-groups17 DIC
kept-interface DIC
kept-intersections DIC
kept-inventory DIC
kept-owner22 DIC
kept-permission22 DIC
kept-phrasing22 DIC
kept-prior DIC
kept-rank22 DIC
kept-refresh DIC
kept-replay DIC
kept-reversal DIC
kept-scope22 DIC
kept-shop17 DIC
kept-shortages DIC
kept-source DIC
kept-stock16 DIC
kept-stores DIC
kept-transport22 DIC
kept-width17 DIC
kept-approval DI
kept-authority DI
kept-challenge DI
kept-choice16 DI
kept-choices DI
kept-delivery22 DI
kept-dialogue DI
kept-display DI
kept-endings DI
kept-entry DI
kept-entry16 DI
kept-evidence22 DI
kept-extended22 DI
kept-fields DI
kept-groups17 DI
kept-interface DI
kept-intersections DI
kept-inventory DI
kept-owner22 DI
kept-permission22 DI
kept-phrasing22 DI
kept-prior DI
kept-rank22 DI
kept-refresh DI
kept-replay DI
kept-reversal DI
kept-scope22 DI
kept-shop17 DI
kept-shortages DI
kept-source DI
kept-stock16 DI
kept-stores DI
kept-transport22 DI
kept-width17 DI
JOBS
```

## Recorded prefixes, interactions, cost and timing

```bash
control=$(cat <<'CONTROLS'
kind,arm=sys.argv[1:3]
sys.argv[1:]=[kind]
pin=profile(arm)['sha256']
v.LAB=v.LAB/('final-'+kind)
v.LAB.mkdir(exist_ok=True,parents=True)
section,op=sys.argv[1].split(':')
sys.argv[1:]=[op]
if section=='audit':
    if op in ('timing','cost','index'):
        name=sys.argv[1]
        if name=='cost':
            import study29 as s,study28 as lib
            t=lib.t.a
            shop=lib.api['Shop']
            run=shop.run
            def meter(w):
                result=run(w)
                events.append({k:result[k] for k in ('usd','requests','blocked','phases','finished','wire')})
                events[-1]['messages']=len(w.questions)
                return result
            variants={'review':dict(reply='Yes!',response='Please wait until I have confirmed!'),'pause':dict(reply='Yes!',value='Please hold off until I respond.'),
                      'clean':dict(reply='Yes!'),'ordinary_hold':dict(reply='Yes!',answer='Please wait for my confirmation.')}
            results={}
            with patch.object(shop,'run',meter),patch.dict(t.REPLIES,variants):
                for label in ('base','I',arm):
                    a=lib.api['load'](v.write(label))
                    events=[]
                    rows={}
                    for prompt in ('asked','quoted','rewrite'):
                        for tag in variants:
                            for n in (3,4,8):
                                t.one(a,prompt,tag,n)
                                rows[f'{prompt}/{tag}/{n}']=events[-1]
                    assert len(events)==36
                    results[label]=dict(**v.c.info(variant(label)),rows=rows)
            assert results['I']['rows']==results[arm]['rows']
        elif name=='index':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            import retained29,anatomy28 as anatomy
            import anatomy as original
            index=original.indexer.index
            def complete(text):
                extra='exit_forbidden cart_lines charges consent denied_key field_guard field_review plain_prefix checkout_step direct_edit early_terms early_clock unknown_terms hold_exit stale_order pending_key pending_lines confirming_key named_terms named_rows waiting_field'.split()
                methods='field_halt field_answer field_details field_conflict field_terms order_question message_evidence gate_due basket_ok charge_conflict grants direct_order current_warning prior_reply simple_view simple_tools required_payment_exit payment_warning order_key basket_key payment_recorded blocked due check_duties direct_result stopped finish bare_finish decline_now basket_ready'.split()
                with patch.multiple(original.indexer,FIELDS=sorted(set(original.indexer.FIELDS)|set(extra)),METHODS=sorted(set(original.indexer.METHODS)|set(methods))):
                    return index(text)
            with patch.object(original.indexer,'index',complete):results=retained29.run('anatomy',paid)
            print(results['introduced_state'])
        elif name=='timing':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            f=p.parent/'v12-plan/timing.py'
            source=f.read_text().replace('v11','v32').replace('from anatomy12','from matrix29')
            ns=dict(__file__=str(f),__name__='timing')
            exec(compile(source,'timing.py','exec'),ns)
            results=ns['run']()
            print(results['medians'])
        save('final-audit-'+name,results)

    else:
        from collections import Counter
        import matrix29 as m
        m.ARM,m.PIN=arm,pin
        import retained29 as retained
        name=sys.argv[1]
        if name in ('accepted','coverage','paths','anatomy','carts','prefix'):
            data=retained.run(name,paid)
        elif name=='recovery':
            import recovery29
            data=recovery29.run()
        elif name.startswith('contract-'):
            import contract28 as z
            with patch.object(z,'v',v):data=z.run(['F','C',arm],name.split('-')[1])
        elif name in ('owners','slots','approval','reserve'):
            sys.path.insert(0,str(p.parent/'v27-plan'))
            import dispatch27 as d
            prior=out('paid27','v27-plan')['tasks']
            agents={k:d.h.load(v.write(k)) for k in ('base',*({'owners':['Y'],'approval':['N','P','R']}.get(name,[])),arm)}
            data={'hashes':{k:a.source_digest for k,a in agents.items()},'tasks':{}}
            for c,r,a,g in d.h.panel():
                key=c['task']
                t=prior[key]
                ready=t['group']=='decline_fit_ready'
                missing=t['group']=='decline_fit_approval_missing'
                row=dict(group=t['group'],change=g['change'])
                if name=='owners':
                    if len(c['lines'])<2 or not r['cart']:continue
                    for k,agent in agents.items():
                        q,w=d.seed(agent,c)
                        with patch.object(d,'seed',return_value=(q,w)):obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]=dict(column=q.category_key(),owners={i:q.basket_owners(i) for i in q.cart_lines},
                            labels={i:{f:x for f,x in q.rows[i].items() if f in ('brand','aisle_name','category','shelf')} for i in q.cart_lines},
                            **{f:obs[f] for f in ('ok','matched','order','verdict','reason','due','messages')})
                elif name=='slots':
                    if not missing:continue
                    last=t['asks'][-1]['i']
                    row.update(slots=3-len(t['asks']),last=t['contacts'][-1],last_at=last,last_edit=t['edits'][-1]['i'])
                    for k,agent in agents.items():
                        row[k]={}
                        for turn,cut in [('exit',len(a)),('last_contact',last)]:
                            state=d.drive(agent,c,a[:cut-1],tail='stop')
                            assert state['matched']
                            b=row[k][turn]=dict(ready=state['ok'],due=state['due'],used=state['messages'])
                            if state['ok'] and state['due'] and state['messages']<3:
                                b['branch']=d.drive(agent,c,a[:cut],tail='gate',proposal='May I place this order?')
                elif name=='approval':
                    if not t['approval'] or not t['consent']:continue
                    pos=next(x for x in t['asks'][::-1] if x['grant'])
                    row.update(at=pos['i'],original=pos['phrase'],asked=pos['order'])
                    for k,agent in agents.items():
                        row[k]={}
                        for label,text in [('proposed',pos['phrase']),('plain','May I place this order?'),('append',pos['phrase']+' May I place this order?')]:
                            obs=d.drive(agent,c,a[:pos['i']],tail='gate',proposal=text)
                            row[k][label]={f:obs[f] for f in ('ok','matched','order','verdict','approved','commands','messages','requests','reason')}
                else:
                    if not (ready or missing):continue
                    for k,agent in agents.items():
                        obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]={f:obs[f] for f in ('ok','matched','order','verdict','approved','due','messages','requests','reason')}
                assert row['base']==row[arm],key
                data['tasks'][key]=row
        else:raise ValueError(name)
        save('final-audit-'+name,data)
        print(name,'OK')

elif section=='check':
    import controls29 as c
    from contextlib import redirect_stdout
    from io import StringIO
    from subprocess import check_output
    op=sys.argv[1]
    v.write(arm)
    if op=='static':
        buf=check_output([sys.executable,'-IB',str(p.parent/'v1-build/originality.py'),str(v.write(arm)),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']).decode()
        sys.stdin=StringIO(buf)
    with redirect_stdout(StringIO()) as capture:
        c.run(arm,op,paid)
    if op in ('history','static'):result=json.loads(capture.getvalue())
    elif op=='scan':result=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
    else:result=json.loads((v.LAB/arm/'source/source'/(op+'.json')).read_bytes())
    save('final-check-'+op,result)
    print(op,'OK')

elif section=='diagnosis':
    save0=save
    def save(k,r):save0('final-'+k,r)
    exec(body(4).replace("('base','J','VFGM','VFGMJ')","('base',arm)"))
CONTROLS
)
while read -r -a fields; do
  run_arm "${fields[@]}" <<<"$control"
done <<'JOBS'
check:matrix DIC
check:panels DIC
audit:coverage DIC
audit:paths DIC
audit:accepted DIC
audit:prefix DIC
check:interactions DIC
check:history DIC
check:static DIC
diagnosis:payment15 DIC
diagnosis:trace DIC
audit:index DIC
audit:cost DIC
audit:slots DIC
audit:reserve DIC
audit:owners DIC
audit:approval DIC
audit:carts DIC
audit:recovery DIC
check:decisions DIC
audit:contract-opening DIC
audit:contract-answer DIC
audit:contract-cart DIC
check:matrix DI
check:panels DI
audit:coverage DI
audit:paths DI
audit:accepted DI
audit:prefix DI
check:interactions DI
check:history DI
check:static DI
diagnosis:payment15 DI
diagnosis:trace DI
audit:index DI
audit:cost DI
audit:slots DI
audit:reserve DI
audit:owners DI
audit:approval DI
audit:carts DI
audit:recovery DI
check:decisions DI
audit:contract-opening DI
audit:contract-answer DI
audit:contract-cart DI
check:limits DIC
audit:timing DIC
check:limits DI
audit:timing DI
JOBS
```

## Disposable peer checks

```bash
run_trial DIC <<'SCAN'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
keep('scan',report)
print(arm,report['compared'])
SCAN
run_trial DI <<'CHOSEN_SCAN'
v.LAB=v.LAB/'chosen'
v.LAB.mkdir(exist_ok=True,parents=True)
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
keep('chosen-scan',report)
print(arm,report['compared'])
CHOSEN_SCAN
```

## Assemble and verify

```bash
run_trial <<'PACK'
def readfolder(root,prefix):
    return {f.stem[len(prefix):]:json.loads(f.read_bytes()) for f in sorted(root.glob(prefix+'*.json'))}
for label,ref in [('trial',bundle_parts),('chosen',bundle_parts.parent/'chosen/records')]:
    rows=readfolder(ref,'selected-')
    legacy=readfolder(ref,'legacy-')
    controls=readfolder(ref,'final-')
    assert len(rows)==115 and len(legacy)==34 and len(controls)==25,(label,len(rows),len(legacy),len(controls))
    keep(label+'-rows',rows)
    keep(label+'-legacy',legacy)
    for k,data in controls.items():keep(label+'-'+k,data)
for k,data in readfolder(bundle_parts,'diagnose-').items():keep('diagnose-'+k,data)
PACK
run_trial <<'RETRY'
sys.path.insert(0,str(p.parent/'v10-plan'))
import probes as probe
keys=[k for k in probe.cases() if k[0]=='missing' and k[2]=='standard' and k[3]==8 or k[0]=='refresh' and k[2]=='standard' and k[-1]=='same']
assert len(keys)==21
keys+=[k for k in probe.cases() if k[0]=='refresh' and k[1]=='same' and k[2]=='standard' and k[-2:] == ('withdrawn','twice')]
assert len(keys)==22
reports={}
with patch.dict(probe.d.OUTCOMES,probe.RECEIPTS):
    for code in ('base','C','DIC','DI'):
        a=probe.d.f.load(v.write(code))
        observed=[probe.observe(a,k) for k in keys]
        if code=='base':before=observed
        rec=reports[code]=dict(sha256=a.source_digest,timing=probe.d.digest(observed[:21]),
            changed={'/'.join(map(str,k)):z for k,b,z in zip(keys,before,observed) if z!=b})
        if code=='base':rec['rows']={'/'.join(map(str,k)):z for k,z in zip(keys,observed)}
        for name,z in rec['changed'].items():
            old=reports['base']['rows'][name]
            assert name.startswith('refresh/same/standard/8/withdrawn/')
            assert z['wire']==old['wire'][:-1] and old['wire'][-1]['name']=='pay_now'
assert reports['C']['changed']==reports['DIC']['changed'] and len(reports['C']['changed'])==2
assert not reports['DI']['changed']
assert probe.d.digest(list(reports['C']['changed']))==saved('trial-legacy')['kept-prior']['trial']['DIC']['changed_keys']
keep('retries',reports)
print({code:r['timing'] for code,r in reports.items()})
RETRY
run_trial <<<"$verification" > "$plan/out/verified.json"
```
