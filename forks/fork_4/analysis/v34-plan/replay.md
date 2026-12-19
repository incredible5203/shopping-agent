# v34 reproducible offline comparison

Use the first two Bash blocks together inside private/oro at this planning commit for a read-only audit of the stored results. For a fresh run, use block one, skip two, then continue with block three in a disposable checkout. Reproduction requires the local peer set, Git history, historical runs and fixtures. Trials are created under /tmp. The commands replace this study's JSON in that checkout. No network connection, wallet, live purchase or submission is needed. Peer counts and timings may vary when the environment changes.

The [frozen build](../v33-build/replay.md) supplies the seven latest probes, the [earlier study](../v33-plan/replay.md) supplies nine more and the inherited family readers. Both new trials use v33 as their control. In this directory D and I name v34 changes. DI includes a direct-only implementation with a lost valid order. QI includes the stricter shared check. Every interpreter checks the version before applying edits. R by itself must fail the size precondition. MR measures the same rule with the behavior-preserving consolidation. Retain all failed arms and rerun any inconsistent comparison before drawing a conclusion.

## Definitions and audit

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v34-plan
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
v.LAB=Path('/tmp/oro-f4-v1/v34-plan')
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
run_trial() {
  local operation
  operation=$(cat)
  python3 -IB -c "$common
$operation" "$@"
}
verification=$(cat <<'VERIFY'
import subprocess,statistics
from collections import defaultdict
arm='QI'
selected=profile(arm)
assert v.BASE=='9664beb403a54d5897ce8f5b18b60aff5e3f5794' and selected==dict(bytes=898637,usable=1362,sha256='a24724bcd7ef687d05240435938098128dc3e8c3022d6b56b049f6e3763e6143')
assert all(v.c.git(v.BASE,f)==base().encode() for f in ('agent.py','dist/agent.py','agent_v33.py'))
meta=json.loads(v.c.git(v.BASE,'agent_v33.json'))
assert meta['gates']['ok'] and meta['artifact']['sha256']==v.PIN and not meta['submissions'] and not meta['paid_evaluations']
assert physical33('verified')['identity']['sha256']==v.PIN and saved('verified')['candidate']==profile('base')
subprocess.run(['git','diff','--exit-code',v.BASE,'--','forks/fork_4/analysis/v33-build','forks/fork_4/analysis/v33-plan'],check=True)
frozen=currentref()
@cache
def spec(label):return profile(label)
def identity(label,r):
    assert all(r[k]==value for k,value in spec(label).items()),label
def changes(z,before):
    assert z['before']=={k:before[k] for k in z['changes']}
    assert s.compare(before,before|z['changes'])=={k:z[k] for k in ('totals','changes','digest')}
def reference(k):return previous_digest(k)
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
            assert key in ('follow-delays','novel-later','novel-initial','custom-notices','custom-initial') and inc in (3,6) and b['wrong'] and not a['wrong'] and a['done'],(key,i)
            assert round(a['usd']-b['usd'],7)==round(inc*0.00015,7)
            more[i]=inc
        elif 'usd' in b:assert a['usd']<=b['usd']
    return more
def screen(key):
    tab=report(key)
    before=tab['base']['rows']
    assert digest(before)==tab['base']['digest']
    if not key.startswith('custom-'):assert reference(key)==digest(before),key
    for label,z in tab.items():
        identity(label,z)
        if 'rejection' in z:
            assert label=='R' and z['usable']==-37 and z['rejection']['assertion']=="assert c.info(text)['usable']>=0"
            continue
        if label!='base':changes(z,before)
        else:assert s.compare(before,before)=={k:z[k] for k in ('totals','changes','digest')}
    return tab
screening={}
independent={}
for key,labels in {"novel-plates":["M","D","U","Q"],"novel-later":["I","W","H","Z"],"novel-initial":["I","A","H","Z"],"planned-joint":["D","I","DI","U","Q","QI"],"planned-marked":["D","M","U","Q"],"novel-compact":["X","L"],"novel-conditions":["F","C","K"],"novel-price":["N","P","R","MR"],"novel-limits":["I","A"],"planned-pressure":["I","W","H","Z"],"planned-drift":["A","D","T","G","E"],"planned-billing":["F","C"],"planned-known":["N","P","R","MR"],"planned-two":["I","A","B"],"planned-brief":["X","L"],"planned-inverted":["D","U","T","G","E"],"build-reread":["D","M","U","Q"],"follow-corroborate":["D","M","U","Q"],"follow-switch":["D","M","U","Q","J"],"follow-carriers":["G","E","T"],"extra-visible":["G","E","T"],"extra-knowledge":["G","E","T"],"test-cross":["D","T"],"test-groups":["D","T"],"build-budget":["I"],"build-notices":["I","W","H","Z"],"build-first":["I","H"],"follow-delays":["I","H","Z"],"extra-holds":["I","H"],"physical-notices":["I","H"],"fresh-holds":["I","A"],"fresh-coupled":["A","C"],"follow-contracts":["F","C"],"test-new-settle":["F","C"],"test-fresh-settlement":["C"],"fresh-pay":["C"],"independent-contracts":["C"],"test-payment":["F","C"],"follow-quotes":["N","P","R","MR"],"independent-quotes":["N","P","R","MR"],"extra-owners":["Y"],"test-new-end":["H"],"extra-combined":["D","I","T","DI"],"follow-renewal":["D","M","U","Q"],"test-frozen-dispatch":["D","T"],"independent-chain":["D","T"],"physical-detail":["D","T"],"physical-catalog":["D","T"],"custom-spoof":["D","Q","DI","QI","U"],"custom-authority":["D","Q","DI","QI","U"],"custom-cross":["D","Q","I","DI","QI","U"],"custom-echo":["D","Q","DI","QI","U"],"custom-budget":["I","DI","QI","W"],"custom-notices":["I","DI","QI","W","H","Z"],"custom-initial":["I","DI","QI","A"],"custom-billing":["F","C","DI","QI"]}.items():
    z=screen(key)
    assert set(z)=={'base',*labels},key
    if key.startswith('custom-'):
        preserve(key,z[arm])
        independent[key]={code:dict(counts=r['totals'],lost=loss(r) if code!='base' else []) for code,r in z.items()}
    else:
        screening[key]={code:r.get('totals',r.get('rejection')) for code,r in z.items()}
assert len(independent)==8 and len(screening)==48
assert loss(report('custom-spoof')['DI'])==['direct/flat/ordinary/flagless']
assert not report('custom-spoof')[arm]['changes']
assert set(report('custom-authority')[arm]['changes'])=={'direct/flat/ordinary/clean','batch/flat/ordinary/clean'}
assert [report('custom-cross')[x]['totals']['wrong'] for x in ('base','Q','I',arm)]==[28,22,8,4]
assert not report('custom-billing')[arm]['changes']
assert report('custom-budget')[arm]['totals']['done']==48 and not report('custom-budget')[arm]['totals']['wrong']
assert len(loss(report('planned-marked')['U']))==2 and len(loss(report('planned-brief')['X']))==6
assert len(loss(report('build-notices')['W']))==12 and len(loss(report('follow-switch')['J']))==18
assert report('test-new-end')['H']['totals']['loss_done']==16 and len(loss(report('follow-contracts')['F']))==32
assert report('extra-owners')['Y']['totals']['loss_wrong']==2 and report('planned-known')['MR']['totals']['loss_wrong']==1
assert report('eligibility')['sha256']==v.PIN
assert [len(report('eligibility')['states'][k]['unresolved']) for k in ('t-8a78517f67','t-c70648bb14')]==[1,4]
for k,n in [('contracts',58),('pay',52),('fresh-settlement',168)]:
    z=report('diagnose-'+k)
    for code,r in z.items():
        identity(code,r)
        assert r['totals']['n']==n
    assert z['base']['digest']==z['C']['digest'] and z['K']['counts']['forbidden']>z['base']['counts']['forbidden']
assert report('diagnose-contracts')['A']['counts']['assertion_92']==6

assert [len(loss(report('planned-inverted')[c])) for c in ('G','T','E')]==[12,8,4]
assert report('planned-two')['B']['totals']['wrong']==42
assert len(loss(report('planned-brief')['L']))==6
assert sum(d[arm]['counts']['n'] for d in independent.values())==857
assert sum(d[arm]['counts'].get('gain_wrong',0) for d in independent.values())==93
w=report('witness')
for code in ('base','Q','I','QI'):
    assert len(w[code])==20
    obs=w[code]['batch/flat/ordinary/changed/plain']
    assert obs[3]['before']['named']==['felt pads','flat'] and obs[3]['after']['step']==4 and obs[3]['after']['count']==3
    assert obs[3]['after']['named']==(['felt pads','rounded'] if 'Q' in code else None)
    assert obs[-1]['after']['step']==(5 if 'Q' in code else 7)
    obs=w[code]['direct/flat/ordinary/duplicate/wait']
    assert obs[-1]['after']['denied']==('I' in code) and obs[-1]['after']['step']==(6 if 'I' in code else 7)
    assert obs[-1]['before']['approved']==('I' not in code)
    assert w[code]['direct/rounded/ordinary/disagree/plain']==w['base']['direct/rounded/ordinary/disagree/plain']

def compare(code,stored):
    records,changed,more={},{},{}
    obs=Counter()
    expected=set(frozen['records'])|{'planned-'+x for x in ('marked','pressure','billing','known','brief','two','joint','drift','inverted')}|{'novel-'+x for x in ('price','initial','later','conditions','compact','plates','limits')}
    assert len(stored)==len(expected)==131 and expected==set(stored)
    for k,r in sorted(stored.items()):
        identity(code,r)
        assert reference(k)==r['control'],k
        obs[k.split('-')[0]]+=r['n']
        records[k]=dict(n=r['n'],control=r['control'],selected=r['digest'],changes=len(r['changes']))
        if not r['changes']:
            assert r['control']==r['digest']
            continue
        before=r['baseline'] if 'baseline' in r else report(k)['base']['rows']
        assert len(before)==r['n'] and digest(before)==r['control']
        changes(r,before)
        if z:=preserve(k,r):more[k]=z
        changed[k]=dict(before=s.compare(before,before)['totals'],after=r['totals'],keys=sorted(r['changes']))
    assert sum(obs.values())==16598 and obs['build']==1168 and obs['follow']==861 and obs['planned']==777 and obs['novel']==1017
    return dict(observations=obs,records=records,changed=changed,extra_calls=more)
trial=compare('DI',report('trial-rows'))
chosen_report=compare(arm,report('chosen-rows'))
products='follow-corroborate follow-renewal novel-plates planned-joint planned-marked'.split()
notices='novel-initial novel-later follow-delays'.split()
for data,letter in [(trial,'D'),(chosen_report,'Q')]:
    assert set(data['changed'])==set(products+notices)
    for k in products+notices:
        assert report(k)[letter if k in products else 'I']['digest']==data['records'][k]['selected']
    assert sum(sum(z.values()) for z in data['extra_calls'].values())==138
assert sum(item['after']['wire_changes'] for item in chosen_report['changed'].values())==58
assert sum(item['after']['gain_wrong'] for item in chosen_report['changed'].values())==54
residual=frozen['residual']
assert len(residual)==14 and sum(map(len,residual.values()))==155
for name,ids in residual.items():
    baseline=result('final-matrix-'+name)
    assert baseline['control']==chosen_report['records']['matrix-'+name]['selected'] and baseline['MVT']['totals']['wrong']==len(ids)

def verify_legacy(arm,k):
    legacy=report(k+'-legacy')
    pin=profile(arm)['sha256']
    code=block('RETAINED','v34-plan')
    ns={**globals(),**locals()}
    exec(code[code.index('def substitute'):code.index('m.read=lambda')],ns)
    exec(code[code.index('def compare_retained'):code.index("save('legacy-")],ns)
    assert set(legacy)==set(frozen['legacy']) and len(legacy)==34
    previous=saved('chosen-legacy')
    for job,record in legacy.items():ns['compare_retained'](job,previous[job],record)
verify_legacy('DI','trial')
verify_legacy('QI','chosen')
def control(label,kind):
    def run(k):return report(kind+'-'+k)
    assert run('check-panels')['result']['totals']==dict(correct=504,graded=511,observations=523,prohibited_orders=0,requests=2367,valid_orders=211)
    for op in ('matrix','decisions','interactions','panels'):
        item=run('check-'+op)
        assert item['sha256']==spec(label)['sha256'] and item['result']['equal_except_verified_file_identity']
        assert item['result'].get('variants')==physical33(op+'-source')['result'].get('variants')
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
    for test,n in [('base',2),('N',4),('P',4),('MR',2),(label,2)]:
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
    gate=report('scan' if label=='DI' else 'chosen-scan')
    assert gate['ok'] and gate['disposable'] and gate['artifact_sha256']==spec(label)['sha256']
    assert gate['artifact_bytes']==spec(label)['bytes']<900000 and gate['similarity_ok']
    assert not any(gate[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    for order in ('opening','answer','cart'):
        pay=run('audit-contract-'+order)
        assert pay[label]['sha256']==spec(label)['sha256'] and not pay[label]['new_exit'] and not pay[label]['new_lost']
        assert not pay[label]['changes']
    graph=run('audit-index')
    assert set(graph['changed'])=={'CartGate.message_evidence','CartLines.field_details'}|{'Runtime.act'}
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
    assert timing['digests']=={'v33':rec['base']['timing'],label:rec['DI']['timing']}
    assert rec['base']['timing']==rec['DI']['timing']!=rec['DIC']['timing']==rec['C']['timing']
    assert not rec['DI']['changed'] and rec['DIC']['changed']==rec['C']['changed'] and len(rec['C']['changed'])==2
    for name,row in rec['C']['changed'].items():
        old=rec['base']['rows'][name]
        assert name.startswith('refresh/same/standard/8/withdrawn/') and row['wire']==old['wire'][:-1]
        assert old['wire'][-1]==dict(name='pay_now',args={})
    assert len(set(timing['digests'].values()))==1
    assert not timing['needs_review'] and max(timing['medians'].values())<=20
    assert not limits['needs_review'] and limits['median_ms']<=20 and limits['results']==physical33('limits-source')['result']['results']
    return dict(changes=graph['changed'],scripted=meter,timing=timing['medians'],resource=limits['median_ms'],
                peers=gate['compared'],team=static['team'])
checks=control(arm,'chosen')
excluded=control('DI','trial')
evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.name!='verified.json'}
print(json.dumps(dict(freeze=v.BASE,base=spec('base'),candidate=selected,edits=arm,**checks,**chosen_report,legacy=frozen['legacy'],residual=residual,
    excluded=dict(code='DI',candidate=spec('DI'),loss=loss(report('custom-spoof')['DI']),**trial,**excluded),screening=screening,independent=independent,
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
exec(block('INDEPENDENT','v33-build'))
def setup34(kind):
    group,job=kind.split(':')
    if group=='planned':read=custom(job)
    elif group=='novel':read=additional(job)
    else:read,_=setup33(kind)
    return read,previous_digest(kind.replace(':','-'))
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
  if [[ "$2" == QI ]]; then
    choice=$(cat <<'CHOSEN'
v.LAB=v.LAB/'qualified'
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(parents=True,exist_ok=True)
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
```

## Screening and negative controls

```bash
screen=$(cat <<'SCREEN'
kind,*labels=sys.argv[1:]
key=kind.replace(':','-')
v.LAB=v.LAB/key
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=setup34(kind)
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
novel:plates M D U Q
novel:later I W H Z
novel:initial I A H Z
planned:joint D I DI U Q QI
planned:marked D M U Q
novel:compact X L
novel:conditions F C K
novel:price N P R MR
novel:limits I A
planned:pressure I W H Z
planned:drift A D T G E
planned:billing F C
planned:known N P R MR
planned:two I A B
planned:brief X L
planned:inverted D U T G E
build:reread D M U Q
follow:corroborate D M U Q
follow:switch D M U Q J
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
follow:quotes N P R MR
independent:quotes N P R MR
extra:owners Y
test:new-end H
extra:combined D I T DI
follow:renewal D M U Q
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
reader,ref=setup34(kind)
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
def experiment(kind):
    raw=block('STORES','v32-build').split('\ndata={}\n')[0]
    ns=globals().copy()
    if kind=='cross':
        src=block('CUSTOM','v33-plan').split('\nkind,*labels=')[0]
        src=src.replace('On second thought, please hold off until I have replied.',"Actually, please don’t place my order yet!").replace('Hold off until I have replied about the gift box.','Please do not place this order yet on the calendar.')
        src=src.replace('Shelf liners','Felt pads').replace('Roll insert','Chair pad').replace('RS4','FP5').replace('RS1','FP3')
        src=src.replace("if detail=='disagree':","""if detail in ('changed','duplicate'):row['attributes']=dict(profile=row['facts']['profile'])
                        if detail=='disagree':""")
        exec(src,ns)
        return ns['custom']('joint')
    if kind in ('authority','spoof','echo'):
        sys.argv[1:]=['reread']
        src=raw.replace('Latch plates','Washers').replace('Strike plate','Steel washer').replace('LP9','SW7').replace('LP3','SW5')
        cases={'authority':('clean','step_type','flagless','outer','inner','verbose','other','idless','partial','broken','mixed'),
               'spoof':('flagless','outer','inner','verbose','other','idless','partial','broken','mixed'),
               'echo':('corroborated','top','case','split','empty_copy','null_copy','duplicate','othercat','alternate')}[kind]
        src=src.replace("('missing','old','meta','ordinary'),('none','same','changed','empty','null','blank','duplicate','tops','specs','replayed')",
                        "('ordinary','old'),"+repr(cases))
        src=src.replace("if i==3 and detail=='changed':","if i==3 and "+str(kind!='spoof')+":")
        src=src.replace("if detail=='duplicate':row['profile']=prior","""if """+str(kind=='spoof')+""":
                            row['facts']['profile']='flat' if prior!='flat' else 'rounded'
                        val=row['facts']['profile']
                        row['attributes']=dict(profile=' '+val.upper())
                        if detail=='top':row['profile']=val
                        if detail=='duplicate':row['attributes']['profile']=val
                        if detail=='case':row['facts']['profile']=' '+val.title()+' '
                        if detail=='corroborated':row['details']=dict(profile=val)
                        if detail=='alternate':row['specifications']=dict(profile=row['facts'].pop('profile'))
                        if detail=='othercat':row['category']='Wire baskets'
                        if detail=='split':row['details']=dict(profile=prior)
                        if detail=='empty_copy':row['attributes']['profile']=' '
                        if detail=='null_copy':row['attributes']['profile']=None
                        if detail=='flagless':obj.pop('replayed',None)
                        if detail=='clean':obj.update(replayed=False)
                        if detail=='outer':obj.update(replayed=True)
                        if detail=='inner':row['replayed']=True
                        if detail=='verbose':obj.update(session=1)
                        if detail=='step_type':obj['step']=float(obj['step'])
                        if detail=='other':row['id']=first
                        if detail=='idless':row.pop('id')
                        if detail=='partial':row.pop('aisle_name')
                        if detail=='broken':row.update(truncated=True)
                        if detail=='mixed':row['details']=dict(profile=prior)""")
    elif kind=='budget':
        sys.argv[1:]=['budget']
        src=raw.replace('Hold off until I confirm.', 'Actually please wait until I have reviewed my amount.').replace('Wait until my spouse approves!','Please do not submit the order yet!')
        src=src.replace('Do not wait until I approve.', 'Do not wait until I reply to this request.').replace('(44000,47500,48750,48855)','(44400,47300,48400,48855)')
    elif kind in ('notices','initial'):
        sys.argv[1:]=['notices' if kind=='notices' else 'first']
        src=raw[:raw.index('        samples=dict(go=')]+"""        samples=dict(go='I agree.',endorse='I have reviewed the total.',
            note='They wrote “Do not submit my order yet.”',negative='Do not wait until I have reviewed my price.',
            later='Please wait until I have reviewed my amount before printing the invoice.',
            stop='Please hold off until I reply to this request!',delay='Actually wait until I have reviewed my price!',
            wait='ON SECOND THOUGHT, PLEASE WAIT UNTIL I HAVE REVIEWED THE AMOUNT.',
            deadline='Wait until I confirm the basket.',hold='Please wait until I check the invoice.')
"""+raw[raw.index('        for dual,slots'):]
        src=src.replace('(4,9)','(5,10)').replace("answer=dict(reply='Yes!',response=samples[tag])","answer=dict(reply='Yes!',answer=samples[tag])" if kind=='initial' else "answer=dict(reply='Yes!',value=samples[tag])")
    elif kind=='billing':
        src=block('CUSTOM','v33-plan').split('\nkind,*labels=')[0].replace('Your selected listing has been discontinued!', 'Your selected item is discontinued.').replace('The product is discontinued.', 'The item has been discontinued!').replace('This item is no longer available.', 'The product is unavailable.')
        exec(src,ns)
        return ns['custom']('billing')
    else:raise ValueError(kind)
    exec(src,ns)
    return lambda label:ns['inspect'](ns['loader'](v.write(label)))
kind,*labels=sys.argv[1:]
key='custom-'+kind
v.LAB=v.LAB/key
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=experiment(kind),None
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
spoof D Q DI QI U
authority D Q DI QI U
cross D Q I DI QI U
echo D Q DI QI U
budget I DI QI W
notices I DI QI W H Z
initial I DI QI A
billing F C DI QI
JOBS
```

## First divergence by action

```bash
measure_rows <<'TRACE'
v.LAB=v.LAB/'witness'
v.LAB.mkdir(exist_ok=True,parents=True)
journal={}
ordinary_block=block
def block(tag,d='v30-plan'):
    raw=ordinary_block(tag,d)
    if tag!='STORES' or d!='v32-build':return raw
    raw=raw.replace('            original=q.act',"""            events=[]
            journal['/'.join((mode,prior,signal,detail,topic))]=events
            def snapshot():
                return dict(step=q.step,count=q.env.count,named=getattr(q,'named_rows',{}).get(sku),
                  approved=bool(q.consent),denied=bool(getattr(q,'denied_key',None)),grouped=bool(q.env.grouped),
                  extra=getattr(q.env,'read_extra',0),used=q.msg_used,remaining=q.left())
            original=q.act""")
    raw=raw.replace("with patch.object(a._env,'post_verbose',transmit):return original(tool,args)","""before=snapshot()
                with patch.object(a._env,'post_verbose',transmit):result=original(tool,args)
                events.append(dict(action=tool,args=args,before=before,after=snapshot()))
                return result""")
    return raw
exec(ordinary_block('CUSTOM','v34-plan').split('\nkind,*labels=')[0])
reader=experiment('cross')
z=report('custom-cross')
traces={}
for label in ['base','Q','I','QI']:
    journal.clear()
    rows=json.loads(json.dumps(reader(label),default=sorted))
    assert digest(rows)==z[label]['digest']
    traces[label]={k:events for k,events in journal.items() if k.split('/')[2]=='ordinary' and k.split('/')[3:] in (
        ['changed','plain'],['changed','wait'],['duplicate','wait'],['duplicate','narrow'],['disagree','plain'])}
    assert len(traces[label])==20
keep('witness',traces)
TRACE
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
reader,ref=setup34(kind)
if ref is None:ref=report(key)['base']['digest']
after=json.loads(json.dumps(reader(label),default=sorted))
if digest(after)==ref:
    record=dict(n=len(after),digest=ref,control=ref,changes={},**profile(label))
else:
    raw=work/'out'/(key+'.json')
    before=report(key)['base']['rows'] if raw.is_file() else json.loads(json.dumps(reader('base'),default=sorted))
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
novel:plates DI
novel:compact DI
novel:later DI
novel:initial DI
novel:limits DI
novel:conditions DI
novel:price DI
planned:drift DI
planned:billing DI
planned:pressure DI
planned:joint DI
planned:inverted DI
planned:known DI
planned:two DI
planned:brief DI
planned:marked DI
fresh:coupled QI
fresh:fiber QI
fresh:holds QI
fresh:pay QI
fresh:purchase QI
fresh:separate QI
independent:chain QI
independent:contracts QI
independent:materials QI
independent:owner QI
independent:quotes QI
independent:recheck QI
independent:statements QI
independent:widths QI
test:approval QI
test:build-duties QI
test:checkout QI
test:cross QI
test:fabric QI
test:fresh-confirmation QI
test:fresh-ending QI
test:fresh-fibers QI
test:fresh-settlement QI
test:fresh-statements QI
test:frozen-authority QI
test:frozen-dispatch QI
test:frozen-fibers QI
test:frozen-payment QI
test:groups QI
test:joint QI
test:new-authority QI
test:new-end QI
test:new-fabric QI
test:new-settle QI
test:payment QI
matrix:additional QI
matrix:build-duties QI
matrix:build-grants QI
matrix:build-offers QI
matrix:build-payments QI
matrix:build-questions QI
matrix:built-new-consent QI
matrix:built-new-items QI
matrix:built-new-offers QI
matrix:built-new-prices QI
matrix:buyer QI
matrix:extra-grants QI
matrix:extra-price QI
matrix:extra-receipts QI
matrix:extra-requests QI
matrix:extra-shade QI
matrix:extra-tones QI
matrix:final-authorization QI
matrix:final-charge QI
matrix:final-checkout QI
matrix:final-claims QI
matrix:final-new-offers QI
matrix:final-new-payments QI
matrix:final-new-permission QI
matrix:final-new-products QI
matrix:final-opening22 QI
matrix:final-payment QI
matrix:final-questions QI
matrix:fresh-consent QI
matrix:fresh-payment QI
matrix:fresh-product QI
matrix:fresh-shade QI
matrix:new-compounds QI
matrix:new-consent QI
matrix:new-items QI
matrix:new-offers QI
matrix:new-prices QI
matrix:offers QI
matrix:physical-authorization QI
matrix:physical-consent QI
matrix:physical-duties QI
matrix:physical-materials QI
matrix:physical-offers QI
matrix:physical-opening QI
matrix:physical-owners QI
matrix:physical-payments QI
matrix:physical-questions QI
matrix:prompt QI
matrix:receipts QI
matrix:words QI
new:clock QI
new:signals QI
new:textile QI
new:offers QI
new:long QI
new:history QI
physical:request QI
physical:catalog QI
physical:detail QI
physical:notices QI
physical:offers QI
extra:holds QI
extra:fibers QI
extra:alternatives QI
extra:knowledge QI
extra:owners QI
extra:visible QI
extra:combined QI
build:reread QI
build:cloth QI
build:first QI
build:budget QI
build:notices QI
follow:switch QI
follow:corroborate QI
follow:contracts QI
follow:carriers QI
follow:delays QI
follow:quotes QI
follow:renewal QI
novel:plates QI
novel:compact QI
novel:later QI
novel:initial QI
novel:limits QI
novel:conditions QI
novel:price QI
planned:drift QI
planned:billing QI
planned:pressure QI
planned:joint QI
planned:inverted QI
planned:known QI
planned:two QI
planned:brief QI
planned:marked QI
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
prior=saved('chosen-legacy')[job]
def substitute(r,original_hash=saved('verified')['candidate']['sha256']):
    if isinstance(r,list):return [substitute(x) for x in r]
    if isinstance(r,dict):
        a={substitute(k):substitute(v) for k,v in r.items()}
        if a.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in a:a[k]=profile(arm)[k]
        return a
    if r in (v.PIN,original_hash):return pin
    return arm if r=='DI' else r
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
  run_arm "${fields[@]}" <<<"$kept"
done <<'JOBS'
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
kept-approval QI
kept-authority QI
kept-challenge QI
kept-choice16 QI
kept-choices QI
kept-delivery22 QI
kept-dialogue QI
kept-display QI
kept-endings QI
kept-entry QI
kept-entry16 QI
kept-evidence22 QI
kept-extended22 QI
kept-fields QI
kept-groups17 QI
kept-interface QI
kept-intersections QI
kept-inventory QI
kept-owner22 QI
kept-permission22 QI
kept-phrasing22 QI
kept-prior QI
kept-rank22 QI
kept-refresh QI
kept-replay QI
kept-reversal QI
kept-scope22 QI
kept-shop17 QI
kept-shortages QI
kept-source QI
kept-stock16 QI
kept-stores QI
kept-transport22 QI
kept-width17 QI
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
            variants={'review':dict(reply='Yes!',response='Please do not place this order yet.'),'pause':dict(reply='Yes!',value='Please wait until I have reviewed the total.'),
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
            source=f.read_text().replace('v11','v33').replace('from anatomy12','from matrix29')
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
            agents={k:d.h.load(v.write(k)) for k in ('base',*({'owners':['Y'],'approval':['N','P','MR']}.get(name,[])),arm)}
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
check:matrix QI
check:panels QI
audit:coverage QI
audit:paths QI
audit:accepted QI
audit:prefix QI
check:interactions QI
check:history QI
check:static QI
diagnosis:payment15 QI
diagnosis:trace QI
audit:index QI
audit:cost QI
audit:slots QI
audit:reserve QI
audit:owners QI
audit:approval QI
audit:carts QI
audit:recovery QI
check:decisions QI
audit:contract-opening QI
audit:contract-answer QI
audit:contract-cart QI
check:limits DI
audit:timing DI
check:limits QI
audit:timing QI
JOBS
```

## Disposable peer checks

```bash
run_trial DI <<'SCAN'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
keep('scan',report)
print(arm,report['compared'])
SCAN
run_arm gate QI <<'CHOSEN_SCAN'
sys.argv[1:]=[sys.argv[2]]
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
def readfolder(prefix):return {f.stem[len(prefix):]:json.loads(f.read_bytes()) for f in sorted(bundle_parts.glob(prefix+'*.json'))}
for label in ['trial','chosen']:
    if label=='chosen':bundle_parts=v.LAB/'qualified'/'records'
    rows=readfolder('selected-')
    legacy=readfolder('legacy-')
    controls=readfolder('final-')
    assert len(rows)==131 and len(legacy)==34 and len(controls)==25,(len(rows),len(legacy),len(controls))
    keep(label+'-rows',rows)
    keep(label+'-legacy',legacy)
    for k,data in controls.items():keep(label+'-'+k,data)
    if label=='trial':
        for k,data in readfolder('diagnose-').items():keep('diagnose-'+k,data)
PACK
run_trial <<<"$verification" > "$plan/out/verified.json"
```
