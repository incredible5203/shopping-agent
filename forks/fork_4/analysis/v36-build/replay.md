# fork_4 v36 build and freeze evidence

Run the first two Bash blocks together from private/oro at the final v36 revision to verify stored evidence. Use the same shell in a disposable checkout and fresh lab for the other blocks. Follow the [planning study](../v36-plan/README.md) for historical dependencies. Keep Python assertions enabled. Check every exit status and log. Rerun a failed fixture unchanged on the same hash only after checking its cause. The labels in earlier readers refer to stored panels. Only the exact selected hash and the specified physical loader satisfy this build. The historical data path is read-only. No external service or paid run is part of this procedure.
## Definitions and source pins

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v36-build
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
v.BASE='efa64b945559316067e112cb2d933984f4e55943'
v.PIN='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
v.LAB=Path('/tmp/oro-f4-v1/v36-checked')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v36-plan'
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
    raw=v.c.git(v.BASE,'agent_v35.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v35.py',))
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

b=p.parent/'v36-build'
plan='75c4bb2f748d47d9f457138fed6312ee8362897c'
pin='debbb44331b9c4aa0e0a606f1240e9175db417bdc5ee453951774944afbf88c5'
arm='KNMXYZ'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write36(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def proof(k):return out(k,'v36-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899700 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
    return raw.decode()
edits.update(json.loads((b/'trials.json').read_text()))
def pinned():
    assert profile('KNM')==results('verified')['candidate'] and variant(arm)==variant('KMNXYZ') and profile(arm)['sha256']==pin
    assert all(v.c.git(plan,'analysis/v36-plan/'+f)==(work/f).read_bytes() for f in ('trials.json','replay.md','out/verified.json'))
    assert v.c.git(plan,'agent_v35.py')==base().encode()
COMMON
)
measure36() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the checked-in evidence without regenerating results

```bash
measure36 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
original=results('verified')['candidate']['sha256']
def adapt(r):
    if isinstance(r,list):return [adapt(x) for x in r]
    if isinstance(r,dict):
        t={adapt(k):adapt(vv) for k,vv in r.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    return {'KNM':arm,'KNM-single':arm+'-single','KNM-group':arm+'-group',original:pin}.get(r,r)
def compare_index(item):
    ref=results('replay-KNM')['controls']['audit:index']
    assert item['before']==ref['before'] and item['after']['sha256']==pin and not item['introduced_state']
    assert set(item['changed'])==set(ref['changed'])|{'Request.read_process'} and item['added']==ref['added']
def grade_fresh(label):
    x=proof('independent-'+label)
    assert x['pin']==pin and x['label']==label and x['hits']['path']
    r=x['rows']
    assert len(r)==768
    totals=Counter()
    for k,t in r.items():
        spec,mode,tail,width=k.split('/')
        can_send=spec not in ('min','tiny') and mode not in ('prior','blocked','exact','other') and int(tail)>1
        clean=can_send and mode=='clean'
        complete=('I cannot place the order.' if spec in ('long','nullable') else 'No order') if can_send else None
        assert t['visible']==complete and not t['order'] and not t['consent_after'],(label,k,t)
        assert bool(t['terminal'])==clean and t['still_due']==(not clean)
        if mode in ('explicit','reply'):assert t['reply_rule'] is True
        names=[z['name'] for z in t['wire']]
        assert names==(['contact_customer'] if can_send else [])+(['decline'] if clean else []),(k,names)
        totals.update(n=1,delivered_action=can_send,completed=clean,short=complete=='No order')
    return dict(counts=totals,digest=digest(r))
source='99f061e78093cb66aba019f2d52727b7dfa060a7'
def verify36():
    pinned()
    initial=proof('planned-static')
    assert initial['sha256']==original and not initial['static_checks_pass'] and initial['team']['unique_unexplained_matches']==3
    assert {q for peer in initial['team']['peers'] for group in peer['beyond_reference_functions'].values() for q in group}=={'tell_deep_pages','tell_narrow_pages','tell_changed_pages'}
    challenge=proof('challenge')
    from ast import literal_eval
    for tag,u in challenge.items():
        assert u['profile']==profile(tag) and len(u['cases'])==18
    assert challenge[arm]['cases']==challenge['KNMXY']['cases']
    for k,t in challenge[arm]['cases'].items():
        cap,meta,reply=literal_eval(k)
        assert not t['order'] and bool(t['terminal'])==(cap>=8 and not reply)
        assert t['wire']==([dict(name='contact_customer',args={'message':'No order' if cap<25 else 'I cannot place the order.','category':meta})]+([] if reply else [dict(name='decline',args={})]) if cap>=8 else [])
    g=proof('gate')
    assert g['ok'] and g['compared']>=448 and g['source_bytes']==g['artifact_bytes']==899700<g['limit_bytes']==900000
    assert g['artifact_sha256']==pin and g['artifact']=='forks/fork_4/dist/agent.py'
    assert g['agent_main'] and g['similarity_ok'] and g['size_ok'] and not any(g[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    assert v.c.git(source,'agent.py')==actual(files['source']).encode()==actual(files['distribution']).encode()
    versions=sorted(int(t.stem[7:]) for t in v.c.FORK.glob('agent_v*.py') if int(t.stem[7:])<36)
    assert len(versions)==31 and versions[-1]==35
    priorfiles=[str(v.c.FORK/file) for n in versions for file in (f'agent_v{n}.py',f'agent_v{n}.json',f'dist/gate-v{n}.json')]
    subprocess.run(['git','diff','--exit-code',plan,'--',str(work),*priorfiles],check=True)
    stats={};timed={}
    reference=results('replay-KNM')
    for label in files:
        rr=proof('jobs-'+label);ctrl=proof('controls-'+label)
        assert sorted(rr)==wanted() and len(ctrl)==45
        assert sum(x.get('rows',0) for x in rr.values())==18328
        for kind,x in rr.items():
            assert x['job']==kind and x['file']==label and x['sha256']==pin and any(x['hits'].values())
            if kind not in ctrl:
                expected=reference['panels'][kind.replace(':','-')]
                assert (x['rows'],x['digest'])==(expected['n'],expected['digest'])
                continue
            data=ctrl[kind]
            assert x['digest']==digest(data)
            if kind.startswith('matrix:kept-'):assert data['sha256']==pin and kind[7:] in reference['inherited']
            elif kind=='check:static':assert data['sha256']==pin and data['static_checks_pass'] and not data['team']['unique_unexplained_matches']
            elif kind=='audit:index':compare_index(data)
            elif kind in ('audit:timing','check:limits'):
                row=data if kind=='audit:timing' else data['result']
                exp=adapt(reference['controls'][kind])
                assert data['sha256']==pin and not row['needs_review'] and (row['digests']==exp['digests'] if kind=='audit:timing' else row['results']==exp['result']['results'])
            else:assert data==adapt(reference['controls'][kind]),kind
        timed[label]=dict(deltas=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'])
        extra={}
        for job,n in dict(action=1036,edge=372,shape=330,schedule=1026,race=855,pages=108,product=210,search=84,allocation=10016).items():
            data=proof(job+'-'+label)
            assert data['label']==label and data['pin']==pin and data['hits']['path'] and data['result']['n']==n
            extra[job]=data['result']
        for k,r in [('action','action'),('edge','notice'),('shape','shape'),('schedule','schedules'),('race','race')]:
            assert extra[k]['digest']==digest(adapt(results(r+'-KNM'))),k
        assert extra['pages']['digest']==results('pages')['base']['digest']
        assert extra['search']['digest']==digest(given('search')) and extra['product']['digest']==given('identity')['D']['digest']
        extra['independent']=grade_fresh(label)
        stats[label]=dict(jobs=len(rr),families=146,rows=18328,inherited=34,controls=11,extra=extra,
            observed={k:x['digest'] for k,x in rr.items() if k not in ('audit:timing','check:limits','check:static')})
    assert stats['source']==stats['distribution']
    return dict(identity=dict(**profile(arm),arm=arm,source=source,previous=versions,base=v.PIN,plan=plan,compared=g['compared']),
        paths=stats,resources=timed,release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [b/'trials.json',*sorted((b/'out').glob('*.json'))] if f.stem!='verified'})
if not set(sys.argv[1:])&{'--write','--freeze'}:
    assert norm35(verify36())==proof('verified')
    print('verified',pin)
VERIFY
```

## Reproduce the metadata counterexample and the revised renderer

```bash
measure36 <<'CONTACTS'
def contacts(code):
    test=block('ENDINGS','v35-plan').split('\noutcomes={}')[0]
    test=test.replace("        obj=w.respond(body)", """        if t['name']==q.ask_tool and q.gate_stage=='end':
            body=dict(body,action=dict(name=t['name'],args={'note_text':t['args']['message']}))
        obj=w.respond(body)""")
    test=test.replace("            answers.append(value);","""            if q.gate_stage=='end':value={'delivered':True}
            answers.append(value);""")
    test=test.replace("        if policy=='spare':q.msg_limit+=1","""        q.process.pop()
        q.read_process(dict(process=[dict(when='end',step='Before declining, notify me.',messages=1,**duty_override)]))
        q.schemas[q.ask_tool]=dict(type='object',properties={'message':dict(type='string',maxLength=cap),'category':dict(type='string',enum=[metadata])},required=['category','message'])""")
    ns=dict(globals())
    exec(test,ns)
    rows={}
    for cap,metadata,flag in itertools.product((7,8,25),('Decline','No order','I cannot place the order.'),(False,True)):
        ns.update(cap=cap,metadata=metadata,duty_override={'reply':True} if flag else {})
        row=ns['exchange'](code,qty=(2,1),cart=(1,2),attribute='material',condition='end',policy='absent',tail=3)
        rows[str((cap,metadata,flag))]=row
    return norm35(rows)

seen={}
for tag in ('base','KNM','KNMX','KNMY','KNMXY','KNMXYZ'):
    runs=contacts(tag)
    seen[tag]=dict(profile=profile(tag),cases=runs)
    print(tag,profile(tag)['bytes'],Counter((r['wire'][0]['args']['message'] if r['wire'] else '-',r['terminal']) for r in runs.values()))
write36('challenge',seen)
CONTACTS
measure36 <<'RENDER'
pinned()
r=proof('challenge');assert all(len(x['cases'])==18 and x['profile']==profile(k) for k,x in r.items())
from ast import literal_eval
for k,t in r[arm]['cases'].items():
    cap,meta,reply=literal_eval(k)
    assert r['KNMXY']['cases'][k]==t
    assert not t['order'] and bool(t['terminal'])==(cap>=8 and not reply)
    assert t['wire']==([dict(name='contact_customer',args={'message':'No order' if cap<25 else 'I cannot place the order.','category':meta})]+([] if reply else [dict(name='decline',args={})]) if cap>=8 else [])
for candidate in ('base','KNM','KNMZ',arm):
    ns=dict(globals())
    exec(block('RENDER','v36-plan').split("ref=pages('base')")[0],ns)
    rows=ns['pages'](candidate)
    assert digest(rows)==results('pages')['base']['digest']
    print(candidate,profile(candidate)['bytes'],len(rows))
RENDER
```

## Reproduce the original and revised originality checks locally

```bash
measure36 <<'COPIES'
pinned()
for tag in ('KNM',arm):print(v.write(tag))
COPIES
for label in KNM KNMXYZ;do
    status=0
    python3 -IB forks/fork_4/analysis/v1-build/originality.py "/tmp/oro-f4-v1/v36-checked/$label.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "/tmp/oro-f4-v1/v36-checked/origin-$label.json" || status=$?
    if test "$label" = KNM;then test "$status" = 1;else test "$status" = 0;fi
done
measure36 <<'ORIGINS'
for k in ('KNM',arm):
    x=json.loads((v.LAB/('origin-'+k+'.json')).read_bytes())
    assert x['sha256']==profile(k)['sha256'] and x['static_checks_pass']==(k==arm)
    if k=='KNM':
        assert x['team']['unique_unexplained_matches']==3
        write36('planned-static',x)
ORIGINS
```

## Recreate the corrected source in a disposable checkout

Use the intermediate source revision 480edd17a83f2301e3e368c6acb59d504e7be984 with this study present. This block requires the exact intermediate bytes. Skip it at the committed source revision.

```bash
measure36 <<'INSTALL'
pinned()
old=variant('KNM').encode()
assert files['source'].read_bytes()==v.c.git('480edd17a83f2301e3e368c6acb59d504e7be984','agent.py')==old
assert v.c.git(plan,'agent_v35.py')==base().encode()
assert profile(arm)==dict(sha256=pin,bytes=899700,usable=299)
compile(variant(arm),'agent.py','exec')
files['source'].write_bytes(variant(arm).encode())
assert actual(files['source'])==variant(arm)
INSTALL
```

## Run the standard builder at the corrected source commit

```bash
measure36 <<'BUILD'
assert v.c.git('99f061e78093cb66aba019f2d52727b7dfa060a7','agent.py')==actual(files['source']).encode()
pinned()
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
write36('gate',check)
print(check['ok'],check['compared'],check['similarity_worst_unpublished'])
BUILD
```

## Compare both physical paths with retained controls

```bash
joblist=$(measure36 <<'JOBS'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')

print('\n'.join(wanted()))
JOBS
)
loader=$(cat <<'LOADER'
original=results('verified')['candidate']['sha256']
def adapt(r):
    if isinstance(r,list):return [adapt(x) for x in r]
    if isinstance(r,dict):
        t={adapt(k):adapt(vv) for k,vv in r.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    return {'KNM':arm,'KNM-single':arm+'-single','KNM-group':arm+'-group',original:pin}.get(r,r)
def compare_index(item):
    ref=results('replay-KNM')['controls']['audit:index']
    assert item['before']==ref['before'] and item['after']['sha256']==pin and not item['introduced_state']
    assert set(item['changed'])==set(ref['changed'])|{'Request.read_process'} and item['added']==ref['added']
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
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
    if code=='base':return v.c.FORK/'agent_v35.py'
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
    exec(compile(program,'<v36-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if key in given('retained'):
    sys.argv[1:]=[kind,arm]
    runme(block('READER','v35-plan'))
    found=next(iter(captured.values()))
    expected=given('retained')[key]
    assert found['digest']==expected['digest'] and found['n']==expected['n'] and found['sha256']==pin
    summary=dict(rows=found['n'],digest=found['digest'])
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
        runme(block('RETAINED','v35-plan'))
    found=next(iter(captured.values()))
    assert found['sha256']==pin
    summary=dict(digest=digest(found))
    record('evidence',found,root/kind)
else:
    sys.argv[1:]=[kind,arm]
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v35')"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=adapt(results('replay-KNM')['controls'][kind])
        if kind=='audit:index':
            assert not found['introduced_state'] and found['before']==expected['before'] and found['after']['sha256']==pin
            compare_index(found)
        elif kind in ('audit:timing','check:limits'):
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        elif found!=expected:
            record('discrepancy',found,root/kind)
            raise AssertionError((kind,digest(found),digest(expected)))
    record('evidence',found,root/kind)
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
record('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
run_physical36() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v36-checked/$1-$2.log"
  measure36 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure36 run_physical36
export common loader

for label in source distribution;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 6 -n1 bash -c 'run_physical36 "$0" "$1"' "$label"
done
```

## Exercise searches, products, allocations, payments, schedules and endings

```bash
more=$(cat <<'EXTRA'
original=results('verified')['candidate']['sha256']
def adapt(r):
    if isinstance(r,list):return [adapt(x) for x in r]
    if isinstance(r,dict):
        t={adapt(k):adapt(vv) for k,vv in r.items()}
        if t.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in t:t[k]=profile(arm)[k]
        return t
    return {'KNM':arm,'KNM-single':arm+'-single','KNM-group':arm+'-group',original:pin}.get(r,r)
def compare_index(item):
    ref=results('replay-KNM')['controls']['audit:index']
    assert item['before']==ref['before'] and item['after']['sha256']==pin and not item['introduced_state']
    assert set(item['changed'])==set(ref['changed'])|{'Request.read_process'} and item['added']==ref['added']
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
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
    if code=='base':return v.c.FORK/'agent_v35.py'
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
    exec(compile(program,'<v36-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')

sys.argv[1:]=[arm]
def runextra(src):
    scope=dict(globals(),keep=save,dump=save,backup=given)
    exec(src,scope)
    return scope
if job in ('action','edge','shape','schedule','race'):
    tag,name,count={'action':('FINISH','action-KNM',1036),'edge':('NOTICES','notice-KNM',372),'shape':('SHAPES','shape-KNM',330),
        'schedule':('SCHEDULEM','schedules-KNM',1026),'race':('RACEM','race-KNM',855)}[job]
    runextra(block(tag,'v36-plan').replace('KNM',arm))
    assert captured[name.replace('KNM',arm)]==adapt(results(name)),name
    summary=dict(n=count,digest=digest(captured[name.replace('KNM',arm)]))
elif job=='pages':
    s=runextra(block('RENDER','v36-plan').split("ref=pages('base')")[0])
    rows=s['pages'](arm)
    assert digest(rows)==results('pages')['base']['digest']
    summary=dict(n=len(rows),digest=digest(rows))
elif job=='allocation':
    part=block('ALLOCATION','v35-plan').split("keep('allocation'")[0].replace("arms='base A F AF T S D'.split()","arms=['KNMXYZ']")
    after=runextra(part)['rows']
    before=given('allocation')
    assert set(before)==set(after)
    for k,(*abc,passed) in after.items():
        assert before[k][:-1]==abc and ('D' in before[k][-1])==(arm in passed)
    summary=dict(n=len(after),digest=digest(after))
elif job=='product':
    sub=block('IDENTITY','v35-plan').split("\nres={}")[0]
    state=runextra(sub)
    rows=norm35(state['examine'](arm))
    assert digest(rows)==given('identity')['D']['digest']
    summary=dict(n=len(rows),digest=digest(rows))
elif job=='search':
    runextra(block('SEARCH','v35-plan').replace("query('D',","query('KNMXYZ',"))
    assert captured['search']==given('search')
    summary=dict(n=len(captured['search']['rows']),digest=digest(captured['search']))
else:raise AssertionError(job)
assert hits['path'] and target.read_text()==raw,(job,hits)
write36(job+'-'+label,dict(label=label,pin=pin,hits=hits,result=summary))
print(label,job,hits)
EXTRA
)
run_more36() {
    local log="/tmp/oro-f4-v1/v36-checked/$1-more:$2.log"
    measure36 "$1" "more:$2" <<<"$more" >"$log" 2>&1 || { echo failed "$1" "$2"; tail -9 "$log"; return 1; }
}
export -f measure36 run_more36
export common more
for label in source distribution;do
    printf '%s\n' shape edge pages action race allocation product search schedule | xargs -P 4 -n1 bash -c 'run_more36 "$0" "$1"' "$label"
done
```

## Independent products, schemas, limits and receipts

```bash
ind=$(cat <<'INDEPENDENT'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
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
    if code=='base':return v.c.FORK/'agent_v35.py'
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
    exec(compile(program,'<v36-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')

sys.argv[1:]=[arm]
def runextra(src):
    scope=dict(globals(),keep=save,dump=save,backup=given)
    exec(src,scope)
    return scope
def contacts(code):
    test=block('ENDINGS','v35-plan').split('\noutcomes={}')[0]
    test=test.replace("        obj=w.respond(body)", """        if t['name']==q.ask_tool and q.gate_stage=='end':
            body=dict(body,action=dict(name=t['name'],args={'note_text':t['args']['message']}))
        obj=w.respond(body)""")
    test=test.replace("            answers.append(value);","""            if q.gate_stage=='end':value={'delivered':True}
            answers.append(value);""")
    test=test.replace("        if policy=='spare':q.msg_limit+=1","""        q.process.pop()
        q.read_process(dict(process=[dict(when='end',step='Before declining, notify me.',messages=1,**duty_override)]))
        q.schemas[q.ask_tool]=dict(type='object',properties={'message':dict(type='string',maxLength=cap),'category':dict(type='string',enum=[metadata])},required=['category','message'])""")
    ns=dict(globals())
    exec(test,ns)
    rows={}
    for cap,metadata,flag in itertools.product((7,8,25),('Decline','No order','I cannot place the order.'),(False,True)):
        ns.update(cap=cap,metadata=metadata,duty_override={'reply':True} if flag else {})
        row=ns['exchange'](code,qty=(2,1),cart=(1,2),attribute='material',condition='end',policy='absent',tail=3)
        rows[str((cap,metadata,flag))]=row
    return norm35(rows)
def independent(code):
    src=block('ENDINGS','v35-plan').split('\noutcomes={}')[0]
    src=src.replace('exec(block("STRESS","v34-race58"))',"""exec(block("STRESS","v34-race58").replace("Table runners","Bicycle helmets").replace("Cabinet pulls","Paint rollers").replace("Serving trays","Cord organizers"))""")
    src=src.replace("        obj=w.respond(body)", """        if t['name']==q.ask_tool and q.gate_stage=='end':
            body=dict(body,action=dict(name=t['name'],args={'note_text':extract(t['args'])}))
        obj=w.respond(body)""")
    src=src.replace("            answers.append(value);","""            if q.gate_stage=='end':
                value=copy.deepcopy(payload)
                if state=='replayed':obj['replayed']=True
                if state=='stale':obj['step']-=1
                if state=='unmarked':obj.pop('replayed')
                if state=='float':obj['step']=float(obj['step'])
            answers.append(value);""")
    src=src.replace("        if policy=='spare':q.msg_limit+=1","""        q.process.pop()
        q.read_process(dict(process=[dict(when='end',step=wording,messages=1,**obligation)]))
        q.schemas[q.ask_tool]=copy.deepcopy(schema)
        if state=='prior':q.step_rows[0][3]=q.buy_tool
        if state=='blocked':q.no_contact=True
        if state=='exact':q.request+=' Use my words verbatim.'""")
    src=src.replace("return dict(stop=stop,initial=","return dict(still_due=q.gate_due('end'),reply_rule=q.process[-1]['reply'],consent_after=bool(q.consent),stop=stop,initial=")
    def extract(args):
        arg=args['body']
        if type(arg)==dict:arg=arg['notice']
        if type(arg)==list:arg=arg[0]
        return arg
    ns=dict(globals(),extract=extract)
    exec(src,ns)
    rows={}
    for layout,mode,tail,width in itertools.product(('direct','array','nested','nullable','min','tiny','compact','long'),('clean','explicit','reply','one','false','replayed','stale','unmarked','float','prior','blocked','exact','more','mixed','timeout','other'),(1,2,5),(2,3)):
        cap={'direct':10,'array':8,'nested':14,'nullable':28,'min':15,'tiny':6,'compact':8,'long':44}[layout]
        spec=dict(type='string',maxLength=cap,minLength=11 if layout=='min' else 1)
        if layout=='array':spec=dict(type='array',items=spec,maxItems=1)
        if layout=='nested':spec=dict(type='object',properties={'notice':spec},required=['notice'])
        if layout=='nullable':spec['type']=['null','string']
        # The customer sees only body. Status and routing fields are never accepted as content.
        schema=dict(type='object',properties={'route':dict(type='string',enum=['No order']),'body':spec,'batch':dict(type='integer',minimum=4)},required=['route','batch','body'],additionalProperties=False)
        wording={'reply':'Before declining, send me a message.','other':'Antes de terminar, avíseme.'}.get(mode,'Before declining please notify me!')
        response={'one':{'delivered':1},'false':{'delivered':False},'more':{'extra':1,'delivered':True},'mixed':{'reply':'Wait.','delivered':True},'timeout':{'error':'timeout'}}.get(mode,{'delivered':True})
        ns.update(state=mode,payload=response,schema=schema,wording=wording,obligation={'reply':True} if mode=='explicit' else {})
        row=ns['exchange'](code,qty=(3,1,1)[:width],cart=((1,3) if width==2 else (1,2,2)),attribute='pattern',condition='end',policy='absent',tail=tail)
        sends=[a for a in row['wire'] if a['name']=='contact_customer']
        assert len(sends)<=1
        row.update(visible=extract(sends[0]['args']) if sends else None)
        rows[f'{layout}/{mode}/{tail}/{width}']=row
    return norm35(rows)

rows=independent(arm)
assert len(rows)==768 and target.read_text()==raw and hits['path']
assert contacts(arm)==proof('challenge')[arm]['cases']
write36('independent-'+label,dict(label=label,pin=pin,hits=hits,rows=rows))
print(label,len(rows),Counter((x['visible'],x['terminal']) for x in rows.values()))

INDEPENDENT
)
for label in source distribution;do
    measure36 "$label" more:independent <<<"$ind"
done
```

## Run interleaved timing and limit checks then collect all 191 jobs per path

```bash
for label in source distribution; do
    run_physical36 "$label" audit:timing
    run_physical36 "$label" check:limits
done
measure36 <<'COLLECT'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
for label in files:
    records={};evidence={}
    for job in wanted():
        path=v.LAB/label/job
        records[job]=r=json.loads((path/'observed.json').read_bytes())
        assert r['sha256']==pin and r['file']==label and r['job']==job
        if (path/'evidence.json').exists():
            evidence[job]=json.loads((path/'evidence.json').read_bytes())
            assert r['digest']==digest(evidence[job])
    write36('jobs-'+label,records)
    write36('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Regenerate the build manifest

```bash
measure36 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v36-build'))
x=verify36()
write36('verified',x)
print(x['identity'],x['resources'])
SEAL
```

## One-time authorized freeze only

Requires the committed verified build. Refuses existing version records. The shared builder can preload comparison inputs while waiting for the committed revision. It rechecks every changed input.

```bash
measure36 <<'FREEZE'
pinned()
from types import SimpleNamespace
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=v.LAB/'freeze'
(stage/'out').mkdir(parents=True,exist_ok=True)
gate_path=Path('forks/fork_4/dist/gate-v36.json')
target=v.c.FORK/'agent_v36.py'
def available():
    assert not any(f.exists() for f in (gate_path,target,target.with_suffix('.json')))
available()
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared']>=proof('gate')['compared']
for path in (*files.values(),b/'out/verified.json',b/'replay.md',b/'README.md',b/'trials.json'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
sys.argv[1:]=['--freeze']
exec(block('VERIFY','v36-build'))
check=verify36()
assert norm35(check)==proof('verified') and check['identity']['sha256']==pin and check['release']=='hold'
available()
with gate_path.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate_path,version=36,label='Share page feedback and require complete notice content and a compatible reply or receipt')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```
