# fork_4 v40 physical verification and freeze

Run the first two blocks in one shell from private/oro at the committed build for offline verification. Regeneration requires a separate checkout with the [planning evidence](../v40-plan/README.md), empty temporary directories, local archived observations and the committed source for the public builder. No external traffic or model calls. Stop on any unexplained difference. The last two blocks are separate so a preloaded independent check need not run twice.
## Physical paths and pins

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v40-build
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
v.BASE='d258227500343cba40a3a4bae612830eec89104f'
v.PIN='caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c'
v.LAB=Path('/tmp/oro-f4-v1/v40-build')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v40-plan'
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
    raw=v.c.git(v.BASE,'agent_v39.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v39.py',))
    return raw.decode()
v.base=base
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
b=p.parent/'v39-build'
build='6115d9f82aef4c27a4a5415a3aa2a780fee8f345'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v39.py'
def check40():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested('verified')['identity']['sha256']==v.PIN and len(src)==899490
    for name in ('agent_v39.json','dist/gate-v39.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v39-build/out/verified.json')==(b/'out/verified.json').read_bytes()
    return dict(sha256=v.PIN,freeze=v.BASE,build=build,bytes=len(src))
def trial(k):return out(k,'v40-plan')

plan='63107e134d6db8636b5ec2ecc6ee791a48d217d9'
arm='KGFOVXJ'
pin='3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284'
b40=p.parent/'v40-build'
def tested40(k):return out(k,'v40-build')
def write40(k,data):(b40/'out'/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin and len(raw)==899912
    return raw.decode()
@cache
def variant(code):
    if code=='base':return base()
    assert code==arm
    return actual(files['source'])
v.variant=variant
def materialize():
    assert check40()==trial('capacity')['reference']
    for f in ('replay.md','out/verified.json','out/capacity.json'):
        assert v.c.git(plan,'analysis/v40-plan/'+f)==(work/f).read_bytes()
    ns=globals().copy()
    program=block('VARIANTS','v40-plan')
    exec(program[:program.index('tags={}')],ns)
    assert v.c.info(ns['s'])==trial('capacity')['arms']['K']
    result=ns['patch40'](ns['s'],arm)
    compile(result,'agent.py','exec')
    assert trial('verified')['selected']==arm and v.c.info(result)==trial('verified')['candidate'] and v.c.info(result)['sha256']==pin
    return result
COMMON
)
measure40() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Check the committed results

```bash
measure40 <<'VERIFY'
def confirm40():
    checks={}
    for job in ['adverse','units','pressure','late','receipt','supplied','receipts','independent','history','integrated']:
        a=tested40(job+'-source')
        assert a==tested40(job+'-distribution') and a['pin']==pin,job
        checks[job]=dict(n=len(a.get('rows',a.get('episodes',{}))),digest=digest(a))
        if job not in ('history','integrated','independent'):assert a==trial(job+'-'+arm),job
    for job in ('history','integrated'):
        previous=tested(job+'-source')['rows']
        record=tested40(job+'-source')['rows']
        ref=trial(('history-' if job=='integrated' else 'direct-')+arm)['rows']
        assert set(previous)==set(record)==set(ref) and len(record)==578
        totals=defaultdict(Counter)
        for k,r in record.items():
            task,mode=k.split('/')
            x,y=r['base'],r['candidate']
            assert x==previous[k]['candidate'] and [digest(x),digest(y)]==ref[k][:2]
            assert x['prefix']==y['prefix'] and not y['faults']
            if x!=y:assert x['stop']=='decline' and y['verdict']=='correct_order' and y==ref[k][2]
            if r['source'] in ('correct_order','correct_decline'):assert x==y and r['source']==y['verdict']
            if y['stop']=='order' and r['approval']:assert y['approved']
            totals[mode].update(n=1,diff=x!=y,orders=y['verdict']=='correct_order',refusals=y['verdict']=='correct_decline',miss=y['verdict']=='false_decline',open=y['verdict']=='unfinished',steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        assert totals['single']==dict(n=540,diff=6 if job=='integrated' else 0,orders=320,refusals=88,miss=126,open=6,steps=25 if job=='integrated' else 0,contacts=5 if job=='integrated' else 0)
        assert totals['group']['orders']==37 and totals['group']['miss']==1
        checks[job]['stats']=totals
    independent=tested40('independent-source')['rows']
    assert len(independent)==111
    for k,r in independent.items():
        name=k.split('/')[-1]
        clean=name in ('clear','twin','mixed_spelling','alternate','grouped','mobile')
        assert not r['faults'] and (r['verdict']=='correct_order')==clean,k
        assert sum(t['name'] in ('submit_purchase','결제') for t in r['wire'])==int(clean or name=='hold')
        assert bool(r['stop'])==(name not in ('receipt','moved','end_duty','hold'))
        if name=='approval_cancel':assert 'denied' in r['events'] and not r['approved']
        if name=='hold':assert r['events'][-1]=='pending' and r['wire'][-1]['name']=='submit_purchase'
    return checks
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def verify_fresh(label):
    rec=tested40('fresh-'+label)
    assert rec['label']==label and rec['pin']==pin and rec['hits']['path'] and len(rec['cases'])==570
    counts=defaultdict(Counter)
    for k,pair in rec['cases'].items():
        lang,width,delta,case,fault=k.split('/')
        x,y=pair['base'],pair['PO']
        assert x['prefix']==y['prefix'] and x['cost']==y['cost'] and x['options']==y['options'] and x['owners']==y['owners']
        assert not y['order'] or x['order'] and y['wire']==x['wire']
        if case!='clean' or fault in ('unknown','unread','shared'):assert x==y
        if fault=='clear' and case=='correct':assert y['order']
        if fault=='clear' and case=='clean':assert x['order'] and not y['order']
        counts[case+'/'+fault].update(n=1,was=x['order'],now=y['order'],diff=x['wire']!=y['wire'],open=not y['done'])
    assert counts==rec['counts']
    return dict(cases=len(rec['cases']),stats=counts,digest=digest(rec['cases']))
def check_kept(data):
    s=block('RETAINED','v35-plan')
    ns=dict(globals())
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34
    for job,x in prior.items():
        ns['compare_retained'](job,x,data['matrix:'+job])
source='fdf12d296afb136ea12382332b204cb18fd984c2'
def verify40build():
    assert materialize()==actual(files['source'])
    g=tested40('gate')
    assert g['ok'] and g['compared']>=457 and g['source_bytes']==g['artifact_bytes']==899912<g['limit_bytes']==900000
    assert g['artifact_sha256']==pin and g['artifact']=='forks/fork_4/dist/agent.py'
    assert g['agent_main'] and g['similarity_ok'] and g['size_ok'] and not any(g[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    assert v.c.git(source,'agent.py')==actual(files['source']).encode()==actual(files['distribution']).encode()
    versions=sorted(int(t.stem[7:]) for t in v.c.FORK.glob('agent_v*.py') if int(t.stem[7:])<40)
    assert len(versions)==35 and versions[-1]==39
    priorfiles=[str(v.c.FORK/file) for n in versions for file in (f'agent_v{n}.py',f'agent_v{n}.json',f'dist/gate-v{n}.json')]
    subprocess.run(['git','diff','--exit-code',plan,'--',str(work),*priorfiles],check=True)
    stats={};timed={}
    reference=trial('jobs-'+arm)
    previous=trial('controls-'+arm)
    for label in files:
        rr=tested40('jobs-'+label);ctrl=tested40('controls-'+label)
        assert sorted(rr)==wanted() and len(ctrl)==45
        assert sum(x.get('rows',0) for x in rr.values())==18328
        for kind,x in rr.items():
            assert x['job']==kind and x['file']==label and x['sha256']==pin and any(x['hits'].values())
            if kind not in ctrl:
                expected=reference[kind]
                assert (x['rows'],x['digest'])==(expected['rows'],expected['digest'])
                continue
            data=ctrl[kind]
            assert x['digest']==digest(data)
            if kind.startswith('matrix:kept-'):assert data['sha256']==pin and data==previous[kind]
            elif kind=='check:static':assert data['sha256']==pin and data['static_checks_pass'] and not data['team']['unique_unexplained_matches']
            elif kind in ('audit:timing','check:limits'):
                row=data if kind=='audit:timing' else data['result']
                exp=previous[kind]
                assert data['sha256']==pin and not row['needs_review'] and (row['digests']==exp['digests'] if kind=='audit:timing' else row['results']==exp['result']['results'])
            else:assert data==previous[kind],kind
        check_kept(ctrl)
        timed[label]=dict(deltas=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'])
        extra={}
        for job in 'GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES FINISH NOTICES'.split():
            obj=tested40('extra-'+label+'-'+job)
            assert obj['pin']==pin and obj['hits']['path'] and obj['file']==label and obj['job']==job and obj['proof']
            if job not in ('GRID','SPECIFICT','RACE','SHAPES','FINISH','NOTICES'):
                for k,content in obj['proof'].items():assert digest(review(k))==content
            assert obj['proof']==tested('extra-'+label+'-'+job)['proof']
            extra[job]=obj['proof']
        extra['fresh']=verify_fresh(label)
        assert tested40('fresh-'+label)['cases']==tested('fresh-'+label)['cases']
        repeat=tested40('stability-'+label)
        assert repeat['label']==label and repeat['pin']==pin and len(repeat['runs'])==3
        assert all(r==repeat['runs'][0] and r['full']==ctrl['matrix:kept-challenge']['observed'] and r['n']==153 for r in repeat['runs'])
        extra['stability']=repeat['runs']
        stats[label]=dict(jobs=len(rr),families=146,rows=18328,inherited=34,controls=11,extra=extra,
            observed={k:x['digest'] for k,x in rr.items() if k not in ('audit:timing','check:limits','check:static')})
    assert stats['source']==stats['distribution']
    return dict(identity=dict(**profile(arm),arm=arm,source=source,previous=versions,base=v.PIN,plan=plan,compared=g['compared']),
        paths=stats,results=confirm40(),resources=timed,release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b40/'out').glob('*.json')) if f.stem!='verified'})
if not set(sys.argv[1:])&{'--write','--freeze'}:
    assert norm35(verify40build())==tested40('verified')
    print('verified',pin)
VERIFY
```

## Generate the studied hash on a disposable v39 checkout with the v40 plan and this build directory

```bash
measure40 <<'INSTALL'
assert all(f.read_bytes()==base().encode() for f in files.values())
result=materialize()
files['source'].write_bytes(result.encode())
print(v.c.info(actual(files['source'])))
INSTALL
```

## Standard public builder after source commit

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v40-build'
lab=Path('/tmp/oro-f4-v1/v40-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
with patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
assert actual(root/'agent.py')==actual(root/'dist/agent.py')
g=json.loads((stage/'out/build.json').read_bytes())
assert g['ok'] and g['artifact_sha256']==hashlib.sha256((root/'agent.py').read_bytes()).hexdigest()
if stage.name=='build':
    (b/'out').mkdir(exist_ok=True,parents=True)
    (b/'out/gate.json').write_bytes((stage/'out/build.json').read_bytes())
print(g['compared'],g['similarity_worst_unpublished'])
BUILDER
)
python3 -IB -c "$program" build
```

## Retained families and controls

```bash
joblist=$(measure40 <<'JOBS'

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
prior_arm='KCW'
profile=cache(profile)
def substitute40(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute40(x,tag) for x in r]
    if type(r)==dict:
        data={substitute40(k,tag):substitute40(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        '84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143':v.PIN,v.PIN:new['sha256'],'v38':'v39'}.get(r,r)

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
    if code=='base':return v.c.FORK/'agent_v39.py'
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
    exec(compile(program,'<v40-replay>','exec'),ns)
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v39')").replace("extra='revised_fields","extra='verify_receipt exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute40(tested('controls-source')[kind],arm)
        if kind in ('audit:timing','check:limits'):
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        elif found!=trial('controls-'+arm)[kind]:
            record('discrepancy',found,root/kind)
            raise AssertionError((kind,digest(found),digest(expected)))
    record('evidence',found,root/kind)
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
record('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
run_physical40() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v40-build/$1-$2.log"
  measure40 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure40 run_physical40
export common loader

for label in source distribution;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 5 -n1 bash -c 'run_physical40 "$0" "$1"' "$label"
done
```

## Additional v38 fixtures with pinned reference slot names and v40 physical loaders in a subshell

```bash
(
set -euo pipefail
plan=forks/fork_4/analysis/v40-build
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
v.LAB=Path('/tmp/oro-f4-v1/v40-build')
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
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v37.py',))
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

b=p.parent/'v40-build'
plan='a3d833caae0c98317c1f7105a144416fe93cea94'
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
arm='PO'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write38(k,x,folder=b/'out'):
    x['pin']='3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284'
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v40-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899912 and hashlib.sha256(raw).hexdigest()=='3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284'
    return raw.decode()
def pinned():
    assert profile(arm)==review('verified')['candidate'] and profile(arm)['sha256']==pin
    assert all(v.c.git(plan,'analysis/v38-plan/'+f)==(work/f).read_bytes() for f in ('trials.json','replay.md','out/verified.json'))
    assert v.c.git(plan,'agent_v37.py')==base().encode()
COMMON
)
measure38() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}

extra=$(cat <<'EXTRA'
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
    if code=='base':return v.c.FORK/'agent_v37.py'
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
    exec(compile(program,'<v38-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
sys.argv[1:]=[arm]
if job in ('edge','cross'):
    src=block('MEASURE','v38-plan')
    sys.argv[1:]=[job,arm]
elif job=='GRID':
    src=block(job,'v38-plan')
    sys.argv[1:]=['base',arm]
elif job in ('SPECIFICT','RACE','SHAPES','FINISH','NOTICES'):
    if job=='SPECIFICT':src=block(job,'v37-plan')
    else:
        src=block(job,'v36-plan').replace('KNM',historical_slot).replace("arm='KN'","arm='"+historical_slot+"'").replace("keep('race',","keep('race-'+arm,")
        if job=='RACE':src=block('RACE','v35-plan').replace("arm='D'","arm='"+historical_slot+"'").replace("keep('race',","keep('race-'+arm,")
    src=src.replace(historical_slot,arm)
else:src=block(job,'v38-plan')
scope=dict(globals(),keep=save,dump=save,backup=given)
exec(compile(src,'<extra38>','exec'),scope)
assert hits['path'] and captured and actual(target)==raw
outcomes={}
for key,entry in captured.items():
    if job=='GRID':
        grid=review('grid-KPOFSIAJV')
        expected={k:{j:r[j] for j in ('base',arm)} for k,r in grid.items() if k!='changes'}
        expected['changes']={k:{} for k in grid['changes']}
    elif job in ('RACE','SHAPES','FINISH','NOTICES','SPECIFICT'):
        ref=study(key.replace('-PO','-'+historical_slot))
        def adapt(x):
            if isinstance(x,list):return [adapt(t) for t in x]
            if isinstance(x,dict):
                data={adapt(k):adapt(t) for k,t in x.items()}
                if data.get('sha256')==pin:
                    for k in ('usable','bytes'):
                        if k in data:data[k]=profile(arm)[k]
                return data
            return {historical_slot:arm,'d6a2a26354f2d9a004ee84ab14e51b68c1196cf7d39bcd26af032be039bd3fae':pin}.get(x,x)
        expected=adapt(ref)
        if job=='SPECIFICT':
            assert entry['stats']['allocation']['n']==10016
            rebuilt={k:[*t[:-1],[arm] if 'D' in t[-1] else []] for k,t in given('allocation').items()}
            assert norm35(scope['after'])==rebuilt
            expected['stats']['allocation']['digest']=digest(rebuilt)
    else:expected=review(key)
    if entry!=expected:
        record('discrepancy',entry,root/kind);record('expected',expected,root/kind)
        raise AssertionError((job,key,digest(entry),digest(expected)))
    outcomes[key]=digest(entry)
write38('extra-'+label+'-'+job,dict(file=label,job=job,pin=pin,hits=hits,proof=outcomes))
print(label,job,outcomes.keys())
EXTRA
)
run_more38() {
    local log="/tmp/oro-f4-v1/v40-build/$1-more-$2.log"
    measure38 "$1" "more:$2" <<<"$extra" >"$log" 2>&1 || { echo failed "$1" "$2"; tail -9 "$log"; return 1; }
}
export -f measure38 run_more38
export common extra
for label in source distribution;do
    printf '%s\n' GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES FINISH NOTICES | xargs -P 4 -n1 bash -c 'run_more38 "$0" "$1"' "$label"
done
for label in source distribution;do
measure38 "$label" more:independent <<'EXTRA_CASES'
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
    if code=='base':return v.c.FORK/'agent_v37.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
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
s=s.replace("    actions=[];answers=", """    names=dict(local='cliente_consulta',opaque='zv_811',native='contact_customer')
    alias=names[language]
    q.roles['ask']=alias
    q.schemas[alias]=q.schemas['contact_customer']
    q.tools=copy.deepcopy(q.tools)
    for spec in q.tools:
        if spec['function']['name']=='contact_customer':spec['function']['name']=alias
    actions=[];answers=""")
s=s.replace('        obj=w.respond(body)',"""        store=body if t['name']!=alias else dict(body,action=dict(t,name='contact_customer'))
        obj=w.respond(store)
        if t['name']==q.ask_tool and answers and fault=='late_cancel':assert t['name']==alias""")
s=s.replace("                if condition=='replay_yes':","""                if fault=='late_cancel':value='Cancel this order.'
                if fault=='no_receipt':obj['replayed']=True
                if condition=='replay_yes':""")
s=s.replace("        ready=q.basket_ok()", """        if fault=='last':
            q.process.append(dict(when='end',step='Ask before declining.',messages=1,reply=True))
            q.max_steps=q.step+1
        if fault=='shared':
            owners0=q.basket_owners
            q.basket_owners=lambda k:[1,2] if k.startswith('New') else owners0(k)
        if fault=='unknown':q.price_key='amount'
        if fault=='unread':q.rows['NewOak0'].pop('facts')
        ready=q.basket_ok()""")
s=s.replace("        due=q.gate_due", """        if fault=='currency':q.money='EUR'
        if fault=='surcharge':q.charges=999
        if fault=='stock':q.rows['NewOak0']['stock_ok']=False
        due=q.gate_due""")
s=s.replace("        return dict(options=", "        return dict(trace=actions,options=")
exec(s)
inventory=['Audio filters','Installation service','Transit passes']
field='reply';attribute='material';original_value='felt';updated_value='cork'
pairs={};counts=defaultdict(Counter)
for language,qty,delta,case,fault in itertools.product(('native','local','opaque'),((1,),(2,1,1)),(-7,1.25),('clean','correct','option','unsure','none'),('clear','shared','late_cancel','no_receipt','stock','currency','surcharge','unread','last','unknown')):
    if fault=='shared' and len(qty)<2:continue
    k='/'.join(map(str,(language,len(qty),delta,case,fault)))
    pair={}
    for c in ('base',arm):
        t=exchange(c,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested')
        assert len(t['trace'])==t['steps'] and len(t['replies'])>=1,(k,c,len(t['trace']),t['steps'],t['replies'])
        assert t['trace'][t['cut']:]==t['wire']
        pair[c]=dict(prefix=t['prefix'],wire=digest(t['wire']),due=t['due'],cost=t['total'],done=t['terminal'],order=t['order'],approved=t['approved'],steps=t['steps'],owners=t['owners'],options=t['options'])
    x,y=pair.values()
    assert x['prefix']==y['prefix'] and x['cost']==y['cost'] and x['options']==y['options'] and x['owners']==y['owners']
    assert not y['order'] or x['order'] and y['wire']==x['wire']
    if case!='clean' or fault in ('unknown','unread','shared'):assert x==y,(k,x,y)
    if fault=='clear' and case=='correct':assert y['order'],(k,x,y)
    if fault=='clear' and case=='clean':assert x['order'] and not y['order'],(k,x,y)
    counts[case+'/'+fault].update(n=1,was=x['order'],now=y['order'],diff=x['wire']!=y['wire'],open=not y['done'])
    pairs[k]=pair
assert hits['path'] and actual(target)==raw
write38('fresh-'+label,dict(label=label,pin=pin,hits=hits,cases=pairs,counts=counts))
print(label,len(pairs),counts['clean/clear'],counts['correct/clear'])
EXTRA_CASES
measure38 "$label" <<'REPEAT'
pin='3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284'
sys.path[:0]=[str(p.parent/'v15-build'),str(p.parent/'v15-plan')]
import challenge as z
label=sys.argv[1]
obj=[]
for i in range(3):
    a=z.load(files[label])
    assert a.source_digest==pin
    rows=[z.Market(a,k).run() for k in z.cases()]
    r=dict(n=len(rows),full=z.digest(rows),wire=z.digest([x['sent'] for x in rows]),model=z.digest([x['requests'] for x in rows]),outcomes=z.digest([{k:v for k,v in x.items() if k!='requests'} for x in rows]))
    print(label,i,r['full'],flush=True)
    record0=v.LAB/('challenge-'+label+str(i)+'.json')
    record0.write_text(json.dumps(rows,sort_keys=True))
    obj.append(r)
write38('stability-'+label,dict(label=label,pin=pin,runs=obj))
REPEAT
done
)
```

## Direct row and controller observer controls

```bash
for label in source distribution;do
measure40 "$label" <<'DIRECT'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                o=w.history[-1][1]['observation']
                for row in o.get('listings_set',[o]):
                    if 'id' in row:q.rows.setdefault(row['id'],{}).update(row)
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

held=current39('certify')['rows']
label=sys.argv[1]
a=d.h.load(files[label])
old=d.h.load(v.c.FORK/'agent_v39.py')
assert old.source_digest==v.PIN and a.source_digest==pin
rows={};total=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task']
    cat=g['v26_verdict']
    for mode in (['single','group'] if k in held else ['single']):
        x=execute(old,c,t,mode)
        y=execute(a,c,t,mode)
        status=total[mode+'/'+cat]
        status.update(n=1,diff=x!=y,prefix=y['match'],faults=bool(y['faults']),changed=x['prefix']!=y['prefix'],sent=y['stop']=='order',approved=y['approved'],more=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        status['result/'+str(y['verdict'])]+=1
        rows[k+'/'+mode]=dict(world=g['family'],race=g['race'],source=cat,lines=len(c['lines']),approval=c['approval'],base=x,candidate=y)
print(label,dict(total))
write40('history-'+label,dict(pin=pin,rows=rows,stats=total))
DIRECT
done
for label in source distribution;do
measure40 "$label" <<'INTEGRATED'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

held=current39('certify')['rows']
label=sys.argv[1]
a=d.h.load(files[label])
old=d.h.load(v.c.FORK/'agent_v39.py')
assert old.source_digest==v.PIN and a.source_digest==pin
rows={};total=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task']
    cat=g['v26_verdict']
    for mode in (['single','group'] if k in held else ['single']):
        x=execute(old,c,t,mode)
        y=execute(a,c,t,mode)
        status=total[mode+'/'+cat]
        status.update(n=1,diff=x!=y,prefix=y['match'],faults=bool(y['faults']),changed=x['prefix']!=y['prefix'],sent=y['stop']=='order',approved=y['approved'],more=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        status['result/'+str(y['verdict'])]+=1
        rows[k+'/'+mode]=dict(world=g['family'],race=g['race'],source=cat,lines=len(c['lines']),approval=c['approval'],base=x,candidate=y)
print(label,dict(total))
write40('integrated-'+label,dict(pin=pin,rows=rows,stats=total))
INTEGRATED
done
```

## Compare each final planning panel on actual files

```bash
for label in source distribution;do
    for test in ADVERSE UNITS PRESSURE LATE DELIVERY TRANSMIT TAPE;do
measure40 "$label" "$test" <<'PHYSICAL'
label,job=sys.argv[1:]
target=files[label]
raw=actual(target)
tested_job={'ADVERSE':'adverse','UNITS':'units','PRESSURE':'pressure','LATE':'late','DELIVERY':'receipt','TRANSMIT':'supplied','TAPE':'receipts'}[job]
def keep(k,data):
    assert k==tested_job+'-'+arm and data['pin']==pin
    assert norm35(data)==trial(k),(label,job,digest(data),digest(trial(k)))
    assert actual(target)==raw
    write40(tested_job+'-'+label,data)
    print(label,job,len(data.get('rows',data.get('episodes',{}))),digest(data))
sys.argv[1:]=[arm]
program=block(job,'v40-plan')
if job=='TAPE':
    program=program.replace("receipt_panel(v.LAB/(tag+'.py'))","receipt_panel(target)")
    assert 'receipt_panel(target)' in program
else:
    program=program.replace("archive if tag=='base' else v.LAB/(tag+'.py')","target")
    assert 'd.h.load(target)' in program
exec(program,globals().copy())
PHYSICAL
    done
done
```

## Independent store and transport changes

```bash
for label in source distribution;do
measure40 "$label" <<'FRESH'
import dispatch27 as d
exec(block('ADVERSE','v40-plan').split('def adversary')[0].split('import inspect',1)[1])
def independent(a):
    rows={};totals=defaultdict(Counter)
    scenarios='clear twin mixed_spelling conflicting stock_now fee_now color currency quantity receipt moved alternate grouped approval_cancel mobile end_duty slow empty_result hold'.split()
    for n,ask in itertools.product((1,2,3),(False,True)):
        for scenario in scenarios:
            if not ask and scenario=='approval_cancel':continue
            c,t=newcase(n,ask,'normal')
            categories=['Atlas day passes','Fiber sample sets','Cordless adapter kits']
            for j,line in enumerate(c['lines']):
                old=line['category'];new=categories[j]
                line.update(category=new,criterion=dict(field='Rated voltage',value='48 v'))
                c['query']=c['query'].replace(old,new).replace('"Style"','"Rated voltage"').replace('"Lunar"','"48 v"')
                for k,prod in enumerate(c['products']):
                    if prod['aisle_name']!=old:continue
                    prod.update(aisle_name=new,name='Offer '+str(k),brand='Harbour',about_text='Store collection')
                    value='48 v' if prod['facts']['Style']=='Lunar' else '12 v'
                    prod['facts']={'Rated voltage':value}
                    if scenario in ('twin','mixed_spelling','conflicting'):
                        other=value if scenario=='twin' else value.replace(' ','')
                        if scenario=='conflicting' and value=='48 v':other='48 mV'
                        prod['facts']={'Rated-voltage':other,**prod['facts']}
                for step in t:
                    if step['args'].get('free_search_for')==old:step['args']['free_search_for']=new
            mode={'alternate':'translated','grouped':'full','mobile':'partial'}.get(scenario,'single')
            if scenario=='quantity':c['query']+=' Deliver loose units from separate cartons.'
            marked=[]
            def init(q,w):
                if scenario=='end_duty':q.process.append(dict(when='end',step='Notify me of the decision.',messages=1))
                if scenario=='slow':q.started-=q.limits.task_seconds
                if scenario=='empty_result':q.named_rows={}
            def hook(q,w,b,rec,cut):
                if b['step']<=cut:return
                if b['action']['name']==q.roles['cart_view'] and not marked:
                    v=rec['observation']
                    if scenario=='receipt':rec['step']-=1
                    if scenario=='moved':rec['step']+=3
                    if scenario=='stock_now':q.rows[next(iter(w.cart))]['stock_ok']=False
                    if scenario=='fee_now':v['new_charge']=2
                    if scenario=='color':v['lines_lines'][0]['selected_color']='magenta'
                    if scenario=='currency':q.money='EUR'
                    marked.append('view')
                if scenario=='approval_cancel' and b['action']['name']==q.ask_tool:
                    w.consent=False;rec['observation']={'answer':'Please cancel the basket.'}
                    marked.append('denied')
                if scenario=='hold' and b['action']['name']==q.buy_tool:
                    w.finish=None;rec['finished']=False;rec['observation']={'status':'payment processing'}
                    marked.append('pending')
            x=execute(a,c,t,mode,hook,init)
            sent=sum(step['name'] in ('submit_purchase','결제') for step in x['wire'])
            k=f'{n}/{ask}/{scenario}'
            rows[k]=dict(**x,events=marked)
            totals[scenario].update(n=1,sent=sent,ordered=x['stop']=='order',ok=x['verdict']=='correct_order',open=not x['stop'],cart=bool(x['cart']),errors=bool(x['faults']))
    return dict(rows=rows,stats=totals)
label=sys.argv[1]
a=d.h.load(files[label])
assert a.source_digest==pin
result=independent(a)
write40('independent-'+label,dict(pin=pin,**result))
print(label,len(result['rows']),[(k,v['sent'],v['ok'],v['open'],v['errors']) for k,v in result['stats'].items()])
FRESH
done
```

## Resource checks and collection

```bash
for label in source distribution; do
    run_physical40 "$label" audit:timing
    run_physical40 "$label" check:limits
done
measure40 <<'COLLECT'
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
    write40('jobs-'+label,records)
    write40('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Recreate the manifest

```bash
measure40 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v40-build'))
x=verify40build()
write40('verified',x)
print(x['identity'],x['resources'])
SEAL
```

## Independently repeat the public gate at the committed build

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v40-build'
lab=Path('/tmp/oro-f4-v1/v40-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
with patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
assert actual(root/'agent.py')==actual(root/'dist/agent.py')
g=json.loads((stage/'out/build.json').read_bytes())
assert g['ok'] and g['artifact_sha256']==hashlib.sha256((root/'agent.py').read_bytes()).hexdigest()
if stage.name=='build':
    (b/'out').mkdir(exist_ok=True,parents=True)
    (b/'out/gate.json').write_bytes((stage/'out/build.json').read_bytes())
print(g['compared'],g['similarity_worst_unpublished'])
BUILDER
)
python3 -IB -c "$program" freeze
```

## One-time archive step after the independent check and committed evidence

```bash
measure40 <<'FREEZE'
assert materialize()==actual(files['source'])
from types import SimpleNamespace
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=Path('/tmp/oro-f4-v1/v40-build/freeze')
(stage/'out').mkdir(parents=True,exist_ok=True)
gate_path=Path('forks/fork_4/dist/gate-v40.json')
target=v.c.FORK/'agent_v40.py'
def available():
    assert not any(f.exists() for f in (gate_path,target,target.with_suffix('.json')))
available()
prior.builder.use_line('fork_4')
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared']>=tested40('gate')['compared']
for path in (*files.values(),b40/'out/verified.json',b40/'replay.md',b40/'README.md'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b40)],check=True)
sys.argv[1:]=['--freeze']
exec(block('VERIFY','v40-build'))
check=verify40build()
assert norm35(check)==tested40('verified') and check['identity']['sha256']==pin and check['release']=='hold'
available()
with gate_path.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate_path,version=40,label='Bind empty recovery to field evidence, scoped ownership, approval and receipt continuity')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```
