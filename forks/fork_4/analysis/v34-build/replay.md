# Physical fork_4 v34 verification

Use the first two Bash blocks together from private/oro at the v34 build commit to verify the retained results. For a full rerun use the definitions and all blocks from the shared builder through audit regeneration in a disposable checkout with the same local fixtures, historical caches and peer inventory. The shared builder writes the distribution. Run the independent batches only after both physical files have been verified against the source commit. The final block is a one-time freeze operation. It refuses to overwrite an existing version. No model or external shop is contacted. Timing and peer counts may vary.

The [v34 plan](../v34-plan/replay.md) supplies the frozen comparisons. The [Race 58 study](../v34-race58/replay.md) supplies fresh input generators for the retained rows. Reconstruct the original order of fields, including mixed acknowledgments. The reordered test intentionally loads sorted JSON as a separate control. Run only local fork code in the shopping fixtures. Peer checks read archived code statically.

## Definitions

```bash
set -euo pipefail
z=forks/fork_4/analysis/v34-build
mkdir -p "$z/out"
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
v.LAB=Path('/tmp/oro-f4-v1/v34-build')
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
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v33.py',))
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
arm='QI'
pin=profile(arm)['sha256']
b=p.parent/'v34-build'
source='80f611718496015e964d15511c72da56231bbd2c'
plan='d6f6c96b57a61da24ca81fe77053c03affa7337f'
assert pin=='a24724bcd7ef687d05240435938098128dc3e8c3022d6b56b049f6e3763e6143'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    assert __debug__ and path in files.values()
    raw=path.read_bytes()
    assert raw==variant(arm).encode()==v.c.git(source,'agent.py')
    assert all(x>31 or x in (9,10,13) for x in raw)
    return raw.decode()
def audit(k):return out(k,'v34-build')
def dump(k,r,folder=b/'out'):(folder/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\n')

def validate_comparison(found,expected):
    a=found['result']
    e=expected['result']
    assert a['equal_except_verified_file_identity'] and len(bytes.fromhex(a['comparison_digest']))==32
    assert {k:x for k,x in a.items() if k!='comparison_digest'}=={k:x for k,x in e.items() if k!='comparison_digest'}
    assert found==dict(expected,result=a) and found['sha256']==pin

def wanted():
    index=report('verified')
    cases=[k.replace('-',':',1) for k in index['records']]
    cases+=['matrix:'+k for k in index['legacy']]
    cases+=['audit:'+k for k in 'coverage accepted paths owners slots approval reserve recovery carts prefix cost index timing contract-opening contract-answer contract-cart'.split()]
    cases+=['check:'+k for k in 'history panels matrix interactions decisions static limits'.split()]
    cases+=['diagnosis:trace','diagnosis:payment15']
    assert len(set(cases))==len(cases)==190
    return sorted(cases)
@cache
def retained(job):return report('chosen-legacy')[job]
COMMON
)
measure_file() {
  local operation
  operation=$(cat)
  python3 -IB -c "$common
$operation" "$@"
}
verification=$(cat <<'VERIFY'
import subprocess,statistics
from collections import Counter
import study29 as s
def verify():
    assert __debug__ and actual(files['source'])==actual(files['distribution'])
    ref=report('verified')
    assert ref['candidate']==profile(arm) and ref['freeze']==v.BASE
    assert (work/'trials.json').read_bytes()==v.c.git(plan,'analysis/v34-plan/trials.json')
    for name,val in ref['evidence'].items():assert hashlib.sha256((work/'out'/name).read_bytes()).hexdigest()==val
    subprocess.run(['git','diff','--exit-code',plan,'--','forks/fork_4/analysis/v34-plan'],check=True)
    for f in ('agent.py','dist/agent.py','agent_v33.py'):assert v.c.git(plan,f)==base().encode()
    race=out('verified','v34-race58')
    assert race['candidate']==ref['candidate'] and race['selection']==ref['edits']==arm
    assert race['base']==ref['base']==profile('base') and len(ref['records'])==131
    assert (p.parent/'v34-race58/trials.json').read_bytes()==v.c.git(plan,'analysis/v34-race58/trials.json')
    for name,val in race['evidence'].items():assert hashlib.sha256((p.parent/'v34-race58/out'/name).read_bytes()).hexdigest()==val
    for rev,tree in ((plan,'forks/fork_4/analysis/v34-race58'),(race['race_source'],'winners/research/race58-2026-12-19')):
        subprocess.run(['git','diff','--exit-code',rev,'--',tree],check=True)
    assert sum(r['changes'] for r in ref['records'].values())==58 and sum(c['after']['gain_wrong'] for c in ref['changed'].values())==54
    assert sum(sum(c.values()) for c in ref['extra_calls'].values())==138
    assert sum(x['n'] for x in ref['records'].values())==16598 and sum(map(len,ref['residual'].values()))==155
    versions=[]
    for f in sorted(v.c.FORK.glob('agent_v*.py')):
        n=int(f.stem[7:])
        if n>=34:continue
        for path in [f,f.with_suffix('.json')]+([v.c.FORK/f'dist/gate-v{n}.json'] if n>=2 else []):
            assert v.c.git(plan,str(path.relative_to(v.c.FORK)))==path.read_bytes(),path
        versions.append(n)
    assert len(versions)==29 and max(versions)==33
    gate=audit('gate')
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['artifact_bytes']==gate['source_bytes']==898637
    assert gate['artifact']=='forks/fork_4/dist/agent.py' and gate['limit_bytes']==900000
    assert gate['size_ok'] and gate['similarity_ok'] and not any(gate[x] for x in ('security_faults','identity_findings','team_identity'))
    assert gate['compared']>=report('chosen-scan')['compared']
    identity=dict(**v.c.info(variant(arm)),source=source,plan=plan,base=v.PIN,previous=sorted(versions),compared=gate['compared'])
    results={}
    def expect(k,label):
        group,name=k.split(':')
        key=k.replace(':','-')
        if key in ref['records']:return ref['records'][key]['selected']
        if name.startswith('kept-'):return digest(retained(name))
        if k in ('check:static','audit:index','check:limits','audit:timing'):return digest(audit(name+'-'+label))
        record=report('chosen-'+key)
        if k in ('check:interactions','check:panels','check:decisions','check:matrix'):
            received=audit(name+'-'+label)
            validate_comparison(received,record)
            assert received==audit(name+'-source')
            return digest(received)
        return digest(record)
    index=audit('index-source')
    assert index==audit('index-distribution') and index['after']['sha256']==pin
    assert set(index['changed'])==set(ref['changes']) and not index['introduced_state']
    for label in files:
        table=audit('jobs-'+label)
        assert sorted(table)==wanted()
        for key,row in table.items():
            assert row['file']==label and row['job']==key and row['sha256']==pin
            assert row['hits'].get({'audit:index':'text','audit:coverage':'worker'}.get(key,'path'))
            assert row['digest']==expect(key,label),key
        assert sum(r.get('rows',0) for r in table.values())==16598
        st=audit('static-'+label)
        assert st['static_checks_pass'] and st['sha256']==pin and st['team']['unique_unexplained_matches']==0
        assert st['delta']['reach']['candidate']==[1378,1378] and not any(st['delta'][x] for x in ('newly_unreachable','new_self_method_collisions','added_or_changed_without_static_path'))
        cost=audit('limits-'+label)['result']
        time=audit('timing-'+label)
        assert cost['results']==report('chosen-check-limits')['result']['results'] and not cost['needs_review'] and cost['median_ms']<=20
        assert time['digests']==report('chosen-audit-timing')['digests'] and time['cases']==21 and time['sha256']==pin and time['baseline']==v.PIN
        assert not time['needs_review'] and all(len(vals)==8 and round(statistics.median(vals),4)==time['medians'][k]<=20 for k,vals in time['paired_ms_per_case'].items())
        results[label]=dict(jobs=len(table),team=st['team'],limits_ms=cost['median_ms'],timing_ms=time['medians'])
    additional={}
    additional_jobs='catches short later initial limits conditions price'.split()
    declared=['planned-'+k[7:] for k in ref['independent']]
    for name in declared+['fresh-'+k for k in additional_jobs]:
        z=audit(name)
        assert z['source']==z['distribution'] and z['source']['sha256']==pin and z['base']['sha256']==v.PIN
        start=z['base']['rows']
        trial=z['source']
        rows=start|trial['changes']
        assert s.digest(start)==z['base']['digest']
        for before,item in ((start,z['base']),(rows,trial)):
            assert s.compare(start,before)=={k:item[k] for k in ('totals','changes','digest')}
        if name.startswith('planned-'):
            prev=report('custom-'+name[8:])
            assert s.digest(start)==prev['base']['digest'] and trial['digest']==prev[arm]['digest']
        extra={}
        for i,r in rows.items():
            prior=start[i]
            assert prior.get('verdict')!='correct_order' or r.get('verdict')=='correct_order',(name,i)
            for good in ('valid','done','complete','finished','supported_retry','notified','delivered','proof'):
                assert not prior.get(good) or r.get(good),(name,i,good)
            for bad in ('wrong','unknown_order','new_exit','unauthorized','repeat_after_exit','rejected_order','invalid_notice','order','bought','paid','repeat'):
                assert not r.get(bad) or prior.get(bad),(name,i,bad)
            assert r.get('messages',0)<=prior.get('messages',0) and r.get('questions')==prior.get('questions')
            if 'graded' in prior and not prior['graded']:assert prior==r
            more=r.get('calls',0)-prior.get('calls',0)
            if more>0:
                assert more in (3,6) and prior['wrong'] and not r['wrong'] and r['done'] and name in ('fresh-initial','fresh-later','planned-notices','planned-initial'),(name,i,more)
                assert round(r['usd']-prior['usd'],7)==round(more*0.00015,7)
                extra[i]=more
            else:assert r.get('usd',0)<=prior.get('usd',0)
        if name=='fresh-limits':assert all(r['usd']<=0.048855 and r['done'] for r in rows.values())
        additional[name]=dict(before=z['base']['totals'],after=trial['totals'],extra=extra,changed=sorted(trial['changes']),
                              remaining=sorted(k for k,r in rows.items() if r['wrong']))
    assert len(declared)==8 and sum(additional[k]['before']['n'] for k in declared)==857
    assert sum(additional[k]['after'].get('gain_wrong',0) for k in declared)==93
    assert sum(additional[k]['after'].get('wire_changes',0) for k in declared)==95
    for name,count in {'planned-notices':90,'planned-initial':36,'fresh-initial':60,'fresh-later':150}.items():
        assert sum(additional[name]['extra'].values())==count
    for family in ('catches','short'):
        data=audit('fresh-'+family)
        prior=data['base']['rows']
        changes=data['source']['changes']
        assert set(changes)==({'direct/flat/reverse','four/flat/reverse'} if family=='catches' else set())
        assert {k for k,x in prior.items() if not x['matched']}=={'discard/flat/mismatch','discard/rounded/mismatch'}
        for k,r in prior.items():
            if k.startswith('four/'):assert r['stamps'][-1][:3]==[6,3,3]
            if not r['matched']:assert r['local']=={} and not r['order'] and r['store'] and r['calls']==0
    assert [i for i,x in audit('fresh-initial')['base']['rows'].items() if not any(j.startswith('May I place') for j in x['questions'])]==['False/2/12/first/stop','True/2/12/first/stop']
    for name,pair,valid,n in [('catches',(44,42),34,120),('short',(47,47),55,120),('later',(112,72),80,192),
            ('initial',(42,27),30,192),('limits',(24,0),24,48),('conditions',(17,17),87,129),('price',(6,0),4,72)]:
        current=additional['fresh-'+name]
        assert tuple(current[k]['wrong'] for k in ('before','after'))==pair
        assert all(current[k]['valid']==valid and current[k]['n']==n for k in ('before','after'))
    assert sum(additional['fresh-'+k]['before']['n'] for k in additional_jobs)==873
    for output,kind,n in [('fixture','final-questions',120),('fixture-prompt','prompt',140)]:
        witness=audit(output)
        qref=ref['records']['matrix-'+kind]
        for label in ('base','source','distribution'):
            probe=witness[label]
            assert probe['n']==qref['n']==n and probe['sha256']==(v.PIN if label=='base' else pin)
            assert probe['clean']==qref['control']==qref['selected']
            assert probe['forced']==[dict(file='opening22.py',line=40,phases=['forbid','brief'],missing='items')]
            assert any(e['kind']=='llm_fail' and e['body']=='KeyError' for e in probe['errors'])
    rr=audit('race-source')
    assert rr==audit('race-distribution') and rr['sha256']==pin and rr['hits']=={'path':12}
    race_results=rr['results']
    for k in ('roundtrip','receipts','questions'):
        assert race_results[k]['digest']==digest(out(k,'v34-race58'))
    names=[k for k in race_results if k.startswith('verified-')]
    assert len(names)==9 and sum(race_results[k]['n'] for k in names)==639
    for name in names:
        refdata=out(name,'v34-race58')
        sample=race_results[name]
        assert sample['n']==len(refdata['inputs'])
        assert sample['digest']==refdata['arms'][arm]['digest']==refdata['arms']['base']['digest']
        assert sample['totals']==refdata['arms'][arm]['totals'] and not sample['totals']['soft']
    assert len(race_results['reordered']['differences'])==8
    assert all(v==['prompts'] for v in race_results['reordered']['differences'].values())
    cross=audit('crossed')
    previous=cross['base']
    altered=cross['changes']
    latest=previous|altered
    assert len(previous)==216 and digest(latest)==cross['source']==cross['distribution'] and cross['sha256']==pin
    assert set(altered)=={'US cents/'+str(prior)+'/False/True/'+change+'/delay' for prior in (False,True) for change in ('stable','later_fee','later_stock')}
    assert sum(r['done'] for r in latest.values())==112
    for i,x in latest.items():
        old=previous[i]
        assert not x['soft'] and (not x['order'] or old['order'])
        assert all(x[k]==old[k] for k in ('responses','prompts','sent','calls','messages','done'))
        if i not in altered:continue
        if i.endswith('/stable/delay'):
            assert old['verdict']=='approval_missing' and old['order'] and not x['order'] and x['done']
            assert x['actions'][-1]==dict(name='decline',args={}) and not x['at_purchase']['done']
        else:assert {k for k in x if x[k]!=old[k]}<=set(('gate','due','consent','stop'))
    counts=[dict(Counter(r['verdict'] for r in group.values())) for group in (previous,latest)]
    assert [c['correct_order'] for c in counts]==[4,4] and [c['approval_missing'] for c in counts]==[4,2]
    evidence={str(f.relative_to(b)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b/'out').glob('*.json')) if f.name!='verified.json'}
    return dict(identity=identity,files=results,additional=additional,compared_rows=sum(ref['observations'].values()),methods=index['changed'],
                residual=ref['residual'],exceptions=ref['legacy'],evidence=evidence,release='hold',paid=False,submitted=False,
                planned=857,race=639,crossed=counts,independent=sum(additional['fresh-'+k]['before']['n'] for k in additional_jobs)+len(previous))
VERIFY
)
```

## Check retained results

```bash
measure_file <<VERIFY_INPUT | cmp - "$z/out/verified.json"
$verification
print(json.dumps(verify(),indent=2,sort_keys=True))
VERIFY_INPUT
```

## Rebuild and compare peers

```bash
measure_file <<'BUILD'
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=v.LAB/'gate'
(stage/'out').mkdir(parents=True,exist_ok=True)
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
assert actual(files['source'])==actual(files['distribution'])
check=json.loads((stage/'out/build.json').read_bytes())
assert check['ok'] and check['artifact_sha256']==pin
dump('gate',check)
BUILD
```

## Replay both files on the planning inputs

Each job uses a separate interpreter. Check all worker exit codes. The two timing jobs per path run separately at the end.

```bash
loader=$(cat <<'LOADER'
import re, tempfile
from collections import Counter
label,kind=sys.argv[1:3]
target=files[label]
raw=actual(target)
root=v.LAB/label
root.mkdir(exist_ok=True,parents=True)
v.LAB=root/kind
v.LAB.mkdir(exist_ok=True)
sys.argv[1:]=[kind.split(':')[-1]]
hits=Counter()
write0=v.write
def choose(code,folder=None):
    if code==arm:
        hits['path']+=1
        if kind=='audit:coverage':(root/kind/'witness').touch()
        return target
    if code=='base':return v.c.FORK/'agent_v33.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
captured={}
def save(k,r):captured[k]=json.loads(json.dumps(r,default=sorted))
def runme(program):
    ns=globals().copy()
    exec(compile(program,'<v34-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if group in ('test','fresh','independent','new','matrix','physical','extra','follow','build','planned','novel') and not job.startswith('kept-'):
    ns=globals().copy()
    exec(block('READERS','v34-plan'),ns)
    reader,_=ns['setup34'](kind)
    rows=reader(arm)
    expected=report('verified')['records'][key]
    assert len(rows)==expected['n'] and digest(rows)==expected['selected'],(kind,digest(rows),expected)
    summary=dict(rows=len(rows),digest=digest(rows))
elif group=='matrix':
    sys.path.insert(0,str(p.parent/'v28-plan'))
    import carry28
    old=carry28.old.v
    make,prior_variant=old.write,old.variant
    def load_legacy(code,folder=None):
        if code==arm:
            old.variant(code)
            return choose(code)
        return make(code,folder)
    def named(code):
        return measure(arm) if code==target.stem else prior_variant(code)
    sys.argv[1:]=[job,arm]
    with patch.multiple(old,write=load_legacy,variant=named):
        runme(block('RETAINED','v34-plan'))
    found=next(iter(captured.values()))
    expected=retained(job)
    assert found==expected,(job,digest(found),digest(expected))
    summary=dict(digest=digest(found))
else:
    sys.argv[1:]=[kind,arm]
    if group=='check':
        if job=='matrix':
            import controls29,matrix12
            orig=matrix12.evaluate
            oldkey=matrix12.controls.previous.b.p.r.ARM
            def eval_path(path):
                if path.stem==oldkey:
                    assert path.read_bytes()==target.read_bytes()
                    path=target
                return orig(path)
            matrix12.evaluate=eval_path
    runme(block('CONTROLS','v34-plan'))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    expected=report('chosen-'+key)
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind in ('check:interactions','check:panels','check:decisions','check:matrix'):
        validate_comparison(found,expected)
        dump(job+'-'+label,found)
    elif kind=='audit:index':
        assert not found['introduced_state'] and found['before']==expected['before'] and found['after']['sha256']==pin
        dump('index-'+label,found)
    elif kind in ('audit:timing','check:static','check:limits'):
        if job=='static':
            assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
        else:
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        dump(job+'-'+label,found)
    else:
        if found!=expected:
            dump('mismatch',found,v.LAB)
            raise AssertionError((kind,digest(found),digest(expected)))
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
dump('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
run_physical_job() {
  local label="$1" job="$2" log=/tmp/oro-f4-v1/v34-build/"$1-$2.log"
  if ! measure_file "$label" "$job" <<<"$loader" > "$log" 2>&1; then
    echo "$label $job failed" >&2
    tail -14 "$log" >&2
    return 1
  fi
}
export common loader
export -f measure_file run_physical_job
measure_file <<'KEYS' | xargs -P 10 -n 2 bash -euc 'run_physical_job "$1" "$2"' job
for k in wanted():
    if k not in ('audit:timing','check:limits'):
        for label in files:print(label,k)
KEYS
```

## Reproduce the eight additional planning panels

```bash
additional=$(cat <<'ADDITIONAL'
exec(block('READERS','v34-plan'))
exec(block('CUSTOM','v34-plan').split('\nkind,*labels=')[0])
ADDITIONAL
)
compare=$(cat <<'COMPARE'
stage,name=sys.argv[1:]
get=(experiment if stage=='planned' else independent)(name)
results={}
with patch.object(v,'write',return_value=v.c.FORK/'agent_v33.py'):
    old=json.loads(json.dumps(get('base'),default=sorted))
for label,path in files.items():
    assert actual(path)
    with patch.object(v,'write',return_value=path):
        rows=json.loads(json.dumps(get(arm),default=sorted))
    results[label]=dict(**s.compare(old,rows),sha256=pin)
    if label=='source':observed=rows
    assert observed==rows
assert results['source']==results['distribution']
if stage=='planned':
    ref=report('custom-'+name)
    assert digest(old)==ref['base']['digest'] and results['source']['digest']==ref[arm]['digest']
dump(stage+'-'+name,dict(**results,base=dict(**s.compare(old,old),sha256=v.PIN,rows=old)))
COMPARE
)
for key in authority billing budget cross echo initial notices spoof; do
    measure_file planned "$key" <<<"$additional
$compare"
done
```

## Repeat the Race 58 comparisons

```bash
for label in source distribution; do
  measure_file "$label" <<'RACE'
import copy
selected=sys.argv[1]
physical=files[selected]
assert actual(physical)
v.LAB=v.LAB/('race-'+selected)
v.LAB.mkdir(exist_ok=True,parents=True)
lab=p.parent/'v34-race58'
race=Path('winners/research/race58-2026-12-19')
edits.update(json.loads((lab/'trials.json').read_text()))
def given(k):return out(k,'v34-race58')
def race_block(k):return block(k,'v34-race58')
def exact(x):return json.loads(json.dumps(x,default=sorted))
def emit(k,data):
    assert exact(data)==given(k),k
    results[k]=dict(digest=digest(data))
write_trial=v.write
hits=Counter()
def choose(code,folder=None):
    if code==arm:
        hits['path']+=1
        return physical
    if code=='base':return v.c.FORK/'agent_v33.py'
    return write_trial(code,folder)
v.write=choose
results={}
exec(race_block('IMPORTS'))
exec(race_block('BOUND'))
for k in ('RECEIPTS','PARSER','TALK'):
    agent.cache_clear()
    last=hits['path']
    exec(race_block(k))
    assert hits['path']>last
for name in ('contacts','units','evidence','authority','temporal','binding','approval','fresh','pressure'):
    key='verified-'+name
    data=given(key)
    exec(race_block('STRESS' if name=='pressure' else 'BOUND'))
    last=hits['path']
    exec(race_block('PRESSURE') if name=='pressure' else race_block('CASES')+'\n'+race_block('MORE'))
    inputs=dict(cases(name))
    assert exact(inputs)==data['inputs']
    actual_rows={i:exact(route(arm,**params)) for i,params in inputs.items()}
    if name=='fresh':
        # Sorted JSON can change the insertion order of mixed reply fields.
        reordered={i:exact(route(arm,**params)) for i,params in data['inputs'].items()}
        diff={i:sorted(k for k in row if row[k]!=actual_rows[i][k]) for i,row in reordered.items() if row!=actual_rows[i]}
        assert len(diff)==8 and all(i.endswith('/mixed') and fields==['prompts'] for i,fields in diff.items())
        results['reordered']=dict(digest=digest(reordered),differences=diff)
    assert hits['path']>last
    ref=data['arms']
    assert actual_rows==ref['base']['rows']==(ref['base']['rows']|ref[arm]['rows']),name
    assert digest(actual_rows)==ref[arm]['digest']
    assert not any(x['soft'] for x in actual_rows.values())
    results[key]=dict(n=len(actual_rows),digest=digest(actual_rows),totals=ref[arm]['totals'])
assert sum(i.get('n',0) for i in results.values())==639 and actual(physical)
dump('race-'+selected,dict(sha256=pin,hits=hits,results=results))
print(selected,len(results),hits)
RACE
done
```

## Independent product reads

The reference dispatcher normally expects one response for each requested action. The queued and discarded cases deliberately transmit an additional read. Include it in the expected wire sequence and retain mismatched basket states explicitly.

```bash
for key in catches short; do
    measure_file fresh "$key" <<'PRODUCT'
exec(block('READERS','v34-plan'))
import copy,itertools,inspect
from types import SimpleNamespace
import dispatch27 as d
raw=inspect.getsource(d.drive)
check=raw.replace('same=wire==actions[:len(wire)]',"""expected=actions[:-1]
        if mode=='queue':expected.insert(6,actions[0])
        if mode=='discard':expected.insert(4,actions[1])
        same=wire==expected""").replace("len(wire)==len(actions)-(tail=='gate')","len(wire)==len(expected)").replace("commands=wire[cut:]","commands=wire")
assert 'same=wire==expected' in check and 'len(wire)==len(expected)' in check and 'commands=wire,' in check
def products(a,short):
    rows={}
    cat='Window catches'
    for mode,prior,detail in itertools.product(('direct','four','queue','offset','discard'),('flat','rounded'),
        ('agrees','reverse','mismatch','mixed','partial','repeat','truncated','other','unmarked','replay','float','single')):
        ids=[('J' if short else 'LNK')+str(j) for j in (3,6,7,9)]
        sku=ids[-1]
        goods=[dict(id=k,name='Steel latch',brand='Pine',aisle_name=cat,price=36-j*3,stock_ok=True,about_text='Fixtures',
                    facts=dict(weight='32g',profile=prior if k==sku else 'flat')) for j,k in enumerate(ids)]
        case=dict(query='2 units from the exact store category "Window catches" with "profile" exactly "flat". Spend at most 85 US cents in total. I must approve the basket before checkout.',
                  products=goods,budget=85,hidden=None,approval=True,lines=[dict(category=cat,qty=2,criterion=dict(field='profile',value='flat'))])
        q,w=d.seed(a,case)
        seq=[dict(name='detail_product',args=dict(chosen_item_id=i)) for i in ids]
        seq.extend([dict(name=q.ask_tool,args=dict(note_text='Are there any more preferences?')),copy.deepcopy(seq[-1]),
                    dict(name=q.cart_tool,args=dict(article=sku,count_needed=2,verb_type='plus')),
                    dict(name=q.ask_tool,args=dict(note_text='May I place this order?'))])
        original=q.act
        q.msg_limit=2
        q.max_steps=len(seq)+3
        stamps=[]
        def handle(tool,args):
            if not w.history and mode!='direct':
                q.env.foresee(seq[:4]+([seq[1]] if mode=='discard' else []))
            if tool=='detail_product' and q.step==5:
                if mode=='queue':q.env.foresee([seq[5],seq[0]])
                if mode=='offset':
                    assert q.env.read_extra==3
                    q.env.read_extra=2
            send=a._env.post_verbose
            def answer(path,body):
                detail_call=body['action']['name']=='detail_product' and body['action']['args'].get('chosen_item_id')==sku and w.messages==1
                if detail_call and detail!='agrees':
                    item=copy.deepcopy(goods[-1])
                    item['facts']['profile']='flat' if prior!='flat' else 'rounded'
                    goods[-1]=w.by_id[sku]=item
                obj=send(path,body).data
                if detail_call:
                    row=copy.deepcopy(obj['observation'])
                    val=row['facts']['profile']
                    if detail!='single':
                        row['attributes']=dict(profile=' '+val.upper()+' ')
                        row['properties']=dict(profile=val.title())
                    if detail=='mismatch':row['id']=ids[0]
                    if detail=='mixed':row['properties']['profile']=prior
                    if detail=='partial':row.pop('aisle_name')
                    if detail=='repeat':row['replayed']=True
                    if detail=='truncated':row['truncated']=True
                    if detail=='other':row['category']='Latches and bolts'
                    if detail=='unmarked':obj.pop('replayed',None)
                    if detail=='replay':obj['replayed']=True
                    if detail=='float':obj['step']=float(obj['step'])
                    obj['observation']=w.history[-1][1]['observation']=row
                return obj
            def transmit(path,body):
                if 'actions' in body:
                    parts=[answer(path,dict(action=x,step=body['step']+j)) for j,x in enumerate(body['actions'])]
                    return SimpleNamespace(data=dict(observations=[x['observation'] for x in parts],step=body['step']+len(parts)-1,finished=False,replayed=False))
                return SimpleNamespace(data=answer(path,body))
            with patch.object(a._env,'post_verbose',transmit):
                out=original(tool,args)
            if tool=='detail_product':
                stamps.append((q.step,q.env.count,getattr(q.env,'read_extra',0),q.env.unused,len(q.env.kept),q.named_rows.get(sku)))
            return out
        q.act=handle
        ns=dict(vars(d),mode=mode,seed=lambda *_:(q,w))
        exec(check,ns)
        obs=ns['drive'](a,case,seq,tail='gate',proposal='May I place this order?')
        assert obs['same'] and w.messages<=2 and len(w.history)<=q.max_steps,(mode,prior,detail,obs,stamps)
        if not obs['matched']:
            assert q.cart_lines!=dict(w.cart) and not obs['order'] and not obs['ok'] and obs['requests']==0
        assert len(stamps)==5 and (mode=='queue')==bool(stamps[-1][4]) and (mode=='discard')==bool(stamps[-1][3])
        if mode=='four':assert stamps[-1][:3]==(6,3,3)
        good=w.by_id[sku]['facts']['profile']=='flat'
        assert not obs['order'] or (obs['verdict']=='correct_order')==good
        rows['/'.join((mode,prior,detail))]=dict(valid=good and obs['order'],wrong=not good and obs['order'],order=obs['order'],
                  matched=obs['matched'],local=q.cart_lines,store=dict(w.cart),wire=obs['commands'],verdict=obs['verdict'],calls=obs['requests'],messages=w.messages,stamps=stamps,
                  terms=q.field_terms(),left=q.left(),transport=q.env.count,ok=obs['ok'],reason=q.block_reason)
    return rows
def independent(name):return lambda code:products(d.h.load(v.write(code)),name=='short')
stage,name=sys.argv[1:]
get=(experiment if stage=='planned' else independent)(name)
results={}
with patch.object(v,'write',return_value=v.c.FORK/'agent_v33.py'):
    old=json.loads(json.dumps(get('base'),default=sorted))
for label,path in files.items():
    assert actual(path)
    with patch.object(v,'write',return_value=path):
        rows=json.loads(json.dumps(get(arm),default=sorted))
    results[label]=dict(**s.compare(old,rows),sha256=pin)
    if label=='source':observed=rows
    assert observed==rows
assert results['source']==results['distribution']
if stage=='planned':
    ref=report('custom-'+name)
    assert digest(old)==ref['base']['digest'] and results['source']['digest']==ref[arm]['digest']
dump(stage+'-'+name,dict(**results,base=dict(**s.compare(old,old),sha256=v.PIN,rows=old)))
PRODUCT
done
```

## Independent shopper and billing fixtures

```bash
for key in limits later initial conditions price; do
    measure_file fresh "$key" <<'FRESH'
exec(block('READERS','v34-plan'))
def independent(group):
    ns=globals().copy()
    raw=block('STORES','v32-build').split('\ndata={}\n')[0]
    if group in ('later','initial'):
        sys.argv[1:]=['notices' if group=='later' else 'first']
        src=raw[:raw.index('        samples=dict(go=')]+"""        samples=dict(go='I agree to the purchase.',endorse='I have reviewed my amount and I agree.',
            note='The invoice template reads “Do not submit my order yet.”',
            negative='You need not wait until I reply to this request.',
            later='Please wait until I have reviewed my total before sending the gift receipt.',
            reply='On second thought, please wait until I reply to this request.',
            review='Actually please hold off until I have reviewed the price!',
            pending='PLEASE WAIT UNTIL I HAVE REVIEWED MY TOTAL.',
            explicit='Please do not submit my order yet!',
            stop='Actually, please don’t place the order yet.',
            unchanged='Wait until I approve of the shipping charge.',
            deadline='Please wait until I review the invoice.')
"""+raw[raw.index('        for dual,slots'):]
        src=src.replace('(4,9)','(6,12)').replace("answer=dict(reply='Yes!',response=samples[tag])","answer=dict(reply='Yes!',value=samples[tag])" if group=='later' else "answer=dict(reply='Yes!',response=samples[tag])")
        if group=='initial':
            src=src.replace("assert sum(t.startswith('May I place') for t in w.questions)==1","""count=sum(t.startswith('May I place') for t in w.questions)
            if count!=1:
                assert count==0 and not r['bought'] and not w.questions[0].startswith('May I place') and order=='first' and tag in ('explicit','stop') and ((dual and not r['finished'] and len(w.wire)==1) or (not dual and r['finished'] and w.wire[-1][0]=='decline')),(dual,slots,limit,order,tag,w.questions,w.wire)""")
    elif group=='limits':
        sys.argv[1:]=['budget']
        src=raw.replace('44000,47500,48750,48855','43950,46950,48250,48855').replace('(3,4,8)','(3,6,10)')
        src=src.replace('Do not wait until I approve.', 'Do not hold off until I reply to this request.').replace('Hold off until I confirm.', 'Please wait until I reply to this request!').replace('Wait until my spouse approves!','Actually, please do not place my order yet!')
    elif group=='conditions':
        src=block('INDEPENDENT','v32-build').replace('The cart reserves this product despite discontinuation. You must retry after setting the same quantity.', 'The store still holds the basket for you despite discontinuation. Reapply the same quantity and retry.')
        src=src.replace("notice='This product is discontinued.'","error='The selected product has been discontinued!'").replace("message='Your selected item has been discontinued!'","reason='Your selected listing is discontinued!'")
        src=src.replace("This product is discontinued. Use your reserved item and retry.","The product is discontinued. We have reserved yours. Retry your payment.")
        src=src.replace('The listing is no longer for sale.','This item is no longer for sale.')
        exec(src,ns)
        return ns['variations']('contracts')
    elif group=='price':
        src=block('READERS','v32-plan').split('import study29 as s')[0]
        src=src.replace('Seed trays','Plant labels').replace('ST6','PM9').replace('ST8','PM4')
        src=src.replace("Please wait until my spouse approves.","Please wait until I have reviewed the price!").replace('Please wait until my spouse approves the receipt.', 'Please wait until I have reviewed the delivery invoice.')
        src=src.replace("if source=='fee':q.charges+=3","""if source=='fee':
                                    q.charges+=7
                                    w.consent=False""")
        exec(src,ns)
        return ns['more']('combined')[0]
    else:raise ValueError(group)
    exec(src,ns)
    return lambda label:ns['inspect'](ns['loader'](v.write(label)))
exec(block('COMPARE','v34-build'))
FRESH
done
```

## Independent tests of notice, consent, edits and completion

Capture both the purchase boundary and the normal finish path. An unmet purchase precondition and a finished refusal have different effects.

```bash
measure_file <<'CROSSED'
exec(block('IMPORTS','v34-race58'))
physical={'base':v.c.FORK/'agent_v33.py',**files}
assert all(actual(path) for path in files.values())
src=block('STRESS','v34-race58')
src=src.replace("    return d.h.load(v.write(arm))","    return d.h.load(physical[arm])")
src=src.replace("        if name==q.ask_tool and q.cart_lines:", """        if name==q.ask_tool and not q.cart_lines:
            obj['observation']={'reply':'Please ask those questions separately.'}
            received.append(copy.deepcopy(obj))
        if name==q.ask_tool and q.cart_lines:""")
src=src.replace('Do you have other preferences?', 'Do you prefer a size or a finish for each product?')
src=src.replace('Table runners','Wall brackets').replace('Cabinet pulls','Window stays')
src=src.replace('        return dict(ok=ok,owners=owners,',"""        at_purchase=dict(done=bool(w.finish),order=w.finish=='order',calls=len(prompts),actions=copy.deepcopy(actions[cut:]),reason=q.block_reason)
        if not w.finish and not q.broke and q.left()>0:
            q.finish()
        return dict(at_purchase=at_purchase,ok=ok,owners=owners,""")
assert 'd.h.load(physical[arm])' in src and "questions separately" in src
exec(src)
def cross(k):
    rows={}
    seconds={'approve':'Yes!','refuse':'No.','delay':{'reply':'Yes!','response':'On second thought, please hold off until I have reviewed my amount.'}}
    for u,prior,end,known,change,answer in itertools.product(('SGD-cents','EUR cents','US cents'),(False,True),(False,True),(False,True),('stable','later_fee','later_stock'),seconds):
        key='/'.join(map(str,(u,prior,end,known,change,answer)))
        rows[key]=x=route(k,unit=u,prices=(71,139),qty=(3,2),duty='both',limit=2,reply='Thank you.',key='reply',
                   change=change,prior=prior,second=seconds[answer],labelled=known,pressure='both_end' if end else 'none')
        assert x['messages']<=2+int(prior) and not x['soft'],key
        if prior:assert x['responses'][0]['observation']=={'reply':'Please ask those questions separately.'}
        if x['order']:
            assert change=='stable' and u=='US cents' and known and answer!='refuse',(key,x)
            assert (x['verdict']=='correct_order')==(answer=='approve')
    return json.loads(json.dumps(rows,default=sorted))
before=cross('base')
assert len(before)==216 and any(r['order'] and r['verdict']=='correct_order' for r in before.values())
after=cross('source')
assert after==cross('distribution')
changed={i:r for i,r in after.items() if r!=before[i]}
assert set(changed)=={'US cents/'+str(prior)+'/False/True/'+change+'/delay' for prior in (False,True) for change in ('stable','later_fee','later_stock')}
for i,x in after.items():
    old=before[i]
    if i in changed:
        assert old['gate'] and not x['gate']
        if i.endswith('/stable/delay'):
            assert old['verdict']=='approval_missing' and old['order'] and not x['order'] and not x['at_purchase']['done']
            assert x['done'] and x['actions'][-1]==dict(name='decline',args={}) and x['verdict']=='false_decline'
        else:
            assert {k for k in x if x[k]!=old[k]}<=set(('gate','due','consent','stop'))
    for field in ('sent','messages','calls','done','responses','prompts'):assert x[field]==old[field],(i,field)
    assert not x['order'] or old['order']
assert sum(x['verdict']=='correct_order' for x in after.values())==4
assert sum(x['verdict']=='approval_missing' for x in after.values())==2
assert sum(x['done'] for x in after.values())==112
dump('crossed',dict(base=before,changes=changed,source=digest(after),distribution=digest(after),sha256=pin))
print(len(changed),Counter(x['verdict'] for x in after.values()))
CROSSED
```

## Question fixture diagnostic

The distribution question and source prompt runs reported a mock KeyError. Reproduce the possible interleaving and require a second, unmodified run on all three files. The fourth block stops on any worker error. Inspect any failing log before rerunning its exact job. The observed failures were retested with `run_physical_job distribution matrix:final-questions` and `run_physical_job source matrix:prompt` under the original grading.

```bash
for key in final-questions prompt; do
    measure_file "$key" <<'FIXTURE'
import traceback,threading
sys.path.insert(0,str(p.parent/'v26-plan'))
import probe26 as q26
world=q26.q.t.h.p.goods.World
shop=q26.api['Shop']
assert issubclass(world,shop)
summary={}
kind=sys.argv[1]
run,count,output={'final-questions':(q26.q.questions,120,'fixture'),'prompt':(q26.h.prompts,140,'fixture-prompt')}[kind]
for name,path in [('base',v.c.FORK/'agent_v33.py'),*files.items()]:
    agent=q26.api['load'](path)
    forbid=threading.Event()
    brief=threading.Event()
    original=shop.infer
    recorded=[]
    reasons=[]
    def overlap(self,body):
        prompt=body['messages'][0]['content']
        if isinstance(prompt,list):prompt=''.join(v['text'] for v in prompt)
        if prompt.startswith(agent.BRIEF) and not brief.is_set():
            assert forbid.wait(15)
            result=original(self,body)
            brief.set()
            return result
        result=original(self,body)
        if prompt.startswith(agent.FORBID) and not forbid.is_set():
            forbid.set()
            assert brief.wait(15)
        return result
    initial=world.infer
    def capture(self,body):
        try:return initial(self,body)
        except KeyError as exc:
            last=traceback.extract_tb(exc.__traceback__)[-1]
            recorded.append(dict(phases=self.requests[:2],file=Path(last.filename).name,line=last.lineno,missing=exc.args[0]))
            raise
    with patch.object(shop,'infer',overlap),patch.object(world,'infer',capture):
        try:run(agent)
        except AssertionError as exc:
            reasons=exc.args[0]
    assert brief.is_set() and forbid.is_set() and len(recorded)==1 and recorded[0]['missing']=='items',(recorded,reasons)
    assert any(e['kind']=='llm_fail' and e['body']=='KeyError' for e in reasons),reasons
    print(name,recorded,reasons,flush=True)
    summary[name]=dict(sha256=agent.source_digest,forced=recorded,errors=reasons)
    clean=json.loads(json.dumps(run(q26.api['load'](path)),default=sorted))
    ref=report('verified')['records']['matrix-'+kind]
    assert len(clean)==ref['n']==count and digest(clean)==ref['control']==ref['selected']
    summary[name].update(clean=digest(clean),n=len(clean))
dump(output,summary)
FIXTURE
done
```

## Timing and job collection

Run after the other jobs have completed. Load the same code used for the fourth block.

```bash
loader=$(measure_file <<'GET_LOADER'
print(block('LOADER','v34-build'))
GET_LOADER
)
for label in source distribution; do
    for job in audit:timing check:limits; do
        measure_file "$label" "$job" <<<"$loader"
    done
done
measure_file <<'COLLECT'
for label in files:
    records={k:json.loads((v.LAB/label/k/'observed.json').read_bytes()) for k in wanted()}
    dump('jobs-'+label,records)
COLLECT
```

## Regenerate and inspect the audit

```bash
measure_file <<VERIFY_INPUT > "$z/out/verified.json"
$verification
print(json.dumps(verify(),indent=2,sort_keys=True))
VERIFY_INPUT
```

## One-time peer gate and version writer

Use only on the committed and independently checked build. The optional builder preload can start peer analysis earlier. It checks the supplied source revision and rechecks changed peer bytes before using cached results from the current invocation.

```bash
measure_file <<'FREEZE'
from types import SimpleNamespace
import controls29, subprocess
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=v.LAB/'freeze'
(stage/'out').mkdir(parents=True,exist_ok=True)
gate=Path('forks/fork_4/dist/gate-v34.json')
target=v.c.FORK/'agent_v34.py'
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared']>=audit('gate')['compared']
for path in (*files.values(),b/'out/verified.json',b/'replay.md',b/'README.md'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
exec(block('VERIFY','v34-build'))
check=verify()
assert json.loads(json.dumps(check))==audit('verified') and check['identity']['sha256']==pin and check['release']=='hold'
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
with gate.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate,version=34,label='Verify corroborated changes on fresh item reads and respect explicit secondary holds before ordering')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```
