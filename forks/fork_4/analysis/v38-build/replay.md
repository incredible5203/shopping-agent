# fork_4 v38 physical verification and freeze

Run the first two blocks in one shell from private/oro at the committed build to verify stored evidence. Use a disposable checkout, a fresh lab and the [study inputs](../v38-plan/README.md) for reproduction. Keep assertions enabled and examine any divergence. Never reuse a receipt after the first changed request. All traffic stays local.
## Paths, pins and helpers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v38-build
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
v.LAB=Path('/tmp/oro-f4-v1/v38-build')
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

b=p.parent/'v38-build'
plan='a3d833caae0c98317c1f7105a144416fe93cea94'
pin='84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143'
arm='PO'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def write38(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v38-build')
def actual(path):
    raw=Path(path).read_bytes()
    assert len(raw)==899856 and hashlib.sha256(raw).hexdigest()==pin and raw==variant(arm).encode()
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
```

## Verify the checked-in record

```bash
measure38 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def verify_fresh(label):
    rec=tested('fresh-'+label)
    assert rec['label']==label and rec['pin']==pin and rec['hits']['path'] and len(rec['cases'])==570
    counts=defaultdict(Counter)
    for k,pair in rec['cases'].items():
        lang,width,delta,case,fault=k.split('/')
        x,y=pair['base'],pair[arm]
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
source='94b48b185450ad6ddb77adb2c33759be8ec55ddc'
def verify38build():
    pinned()
    g=tested('gate')
    assert g['ok'] and g['compared']>=453 and g['source_bytes']==g['artifact_bytes']==899856<g['limit_bytes']==900000
    assert g['artifact_sha256']==pin and g['artifact']=='forks/fork_4/dist/agent.py'
    assert g['agent_main'] and g['similarity_ok'] and g['size_ok'] and not any(g[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    assert v.c.git(source,'agent.py')==actual(files['source']).encode()==actual(files['distribution']).encode()
    versions=sorted(int(t.stem[7:]) for t in v.c.FORK.glob('agent_v*.py') if int(t.stem[7:])<38)
    assert len(versions)==33 and versions[-1]==37
    priorfiles=[str(v.c.FORK/file) for n in versions for file in (f'agent_v{n}.py',f'agent_v{n}.json',f'dist/gate-v{n}.json')]
    subprocess.run(['git','diff','--exit-code',plan,'--',str(work),*priorfiles],check=True)
    stats={};timed={}
    reference=review('replay-'+arm)
    for label in files:
        rr=tested('jobs-'+label);ctrl=tested('controls-'+label)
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
            elif kind in ('audit:timing','check:limits'):
                row=data if kind=='audit:timing' else data['result']
                exp=reference['controls'][kind]
                assert data['sha256']==pin and not row['needs_review'] and (row['digests']==exp['digests'] if kind=='audit:timing' else row['results']==exp['result']['results'])
            else:assert data==reference['controls'][kind],kind
        check_kept(ctrl)
        timed[label]=dict(deltas=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'])
        extra={}
        for job in 'GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES FINISH NOTICES'.split():
            obj=tested('extra-'+label+'-'+job)
            assert obj['pin']==pin and obj['hits']['path'] and obj['file']==label and obj['job']==job and obj['proof']
            if job not in ('GRID','SPECIFICT','RACE','SHAPES','FINISH','NOTICES'):
                for k,content in obj['proof'].items():assert digest(review(k))==content
            extra[job]=obj['proof']
        extra['fresh']=verify_fresh(label)
        repeat=tested('stability-'+label)
        assert repeat['label']==label and repeat['pin']==pin and len(repeat['runs'])==3
        assert all(r==repeat['runs'][0] and r['full']==ctrl['matrix:kept-challenge']['observed'] and r['n']==153 for r in repeat['runs'])
        extra['stability']=repeat['runs']
        stats[label]=dict(jobs=len(rr),families=146,rows=18328,inherited=34,controls=11,extra=extra,
            observed={k:x['digest'] for k,x in rr.items() if k not in ('audit:timing','check:limits','check:static')})
    assert stats['source']==stats['distribution']
    return dict(identity=dict(**profile(arm),arm=arm,source=source,previous=versions,base=v.PIN,plan=plan,compared=g['compared']),
        paths=stats,resources=timed,release='hold',paid=False,submitted=False,
        evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b/'out').glob('*.json')) if f.stem!='verified'})
if not set(sys.argv[1:])&{'--write','--freeze'}:
    assert norm35(verify38build())==tested('verified')
    print('verified',pin)
VERIFY
```

## Apply exactly the selected trial on a copy of the pre-build checkout

```bash
measure38 <<'INSTALL'
pinned()
assert files['source'].read_bytes()==files['distribution'].read_bytes()==base().encode()
assert review('dispatch')['changed'][arm]==['CartGate.same_variant']
import ast
def without(text):
    x=ast.parse(text)
    fn=next(m for c in x.body if isinstance(c,ast.ClassDef) and c.name=='CartGate' for m in c.body if isinstance(m,ast.FunctionDef) and m.name=='same_variant')
    fn.body=[]
    return ast.dump(x)
assert without(base())==without(variant(arm))
files['source'].write_bytes(variant(arm).encode())
print(profile(arm))
INSTALL
```

## Run the standard builder at the committed source

```bash
measure38 <<'BUILD'
assert v.c.git('94b48b185450ad6ddb77adb2c33759be8ec55ddc','agent.py')==actual(files['source']).encode()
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
write38('gate',check)
print(check['ok'],check['compared'],check['similarity_worst_unpublished'])
BUILD
```

## Run each physical file through the retained families and controls

```bash
joblist=$(measure38 <<'JOBS'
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
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v37')").replace("extra='revised_fields","extra='rejected_variant revised_fields").replace("methods='amend","methods='grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=review('replay-'+arm)['controls'][kind]
        if kind in ('audit:timing','check:limits'):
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
run_physical38() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v38-build/$1-$2.log"
  measure38 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure38 run_physical38
export common loader

for label in source distribution;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | xargs -P 5 -n1 bash -c 'run_physical38 "$0" "$1"' "$label"
done
```

## Exercise product, history, receipt and action probes

Older labels inside fixture bodies refer to their selected slots. Resolve each to the physical PO path. For allocation, reconstruct the expected 10,016 masks under the new slot name.

```bash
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
    local log="/tmp/oro-f4-v1/v38-build/$1-more-$2.log"
    measure38 "$1" "more:$2" <<<"$extra" >"$log" 2>&1 || { echo failed "$1" "$2"; tail -9 "$log"; return 1; }
}
export -f measure38 run_more38
export common extra
for label in source distribution;do
    printf '%s\n' GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES FINISH NOTICES | xargs -P 4 -n1 bash -c 'run_more38 "$0" "$1"' "$label"
done
```

## New cart and delivery stress cases on physical files

```bash
for label in source distribution;do
measure38 "$label" new:independent <<'INDEPENDENT'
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
INDEPENDENT
done
```

## Isolate timing-sensitive challenge observations without changing the loader or expected digest

```bash
for label in source distribution;do
measure38 "$label" <<'STABILITY'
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
STABILITY
done
```

## Collect all jobs including resource controls

```bash
for label in source distribution; do
    run_physical38 "$label" audit:timing
    run_physical38 "$label" check:limits
done
measure38 <<'COLLECT'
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
    write38('jobs-'+label,records)
    write38('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Regenerate the build manifest

```bash
measure38 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v38-build'))
x=verify38build()
write38('verified',x)
print(x['identity'],x['resources'])
SEAL
```

## Authorized one-time freeze after the committed build

Requires absent archive and gate files. Independent peer checks can start before reading the committed revision. Every changed input is recomputed.

```bash
measure38 <<'FREEZE'
pinned()
from types import SimpleNamespace
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=v.LAB/'freeze'
(stage/'out').mkdir(parents=True,exist_ok=True)
gate_path=Path('forks/fork_4/dist/gate-v38.json')
target=v.c.FORK/'agent_v38.py'
def available():
    assert not any(f.exists() for f in (gate_path,target,target.with_suffix('.json')))
available()
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
gate_file=stage/'out/build.json'
data=v.c.read(gate_file)
assert data['ok'] and data['artifact_sha256']==pin and data['artifact']=='forks/fork_4/dist/agent.py'
assert data['compared']>=tested('gate')['compared']
for path in (*files.values(),b/'out/verified.json',b/'replay.md',b/'README.md'):
    assert prior.committed('HEAD',path)==path.read_bytes()
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
sys.argv[1:]=['--freeze']
exec(block('VERIFY','v38-build'))
check=verify38build()
assert norm35(check)==tested('verified') and check['identity']['sha256']==pin and check['release']=='hold'
available()
with gate_path.open('xb') as f:f.write(gate_file.read_bytes())
args=SimpleNamespace(json=gate_path,version=38,label='Keep rejected variant checks across price changes on unconfigured baskets')
prior.builder.freeze(data,args)
assert target.read_bytes()==files['source'].read_bytes()
print(data['compared'],data['similarity_worst_unpublished'])
FREEZE
```
