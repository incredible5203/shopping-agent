# Build and verify fork_4 v94

Run from the private repository root in order. Use a fresh scratch directory for each independent reproduction. Keep prior releases at their recorded revisions.

## Installation

```bash
set -euo pipefail
mkdir -p forks/fork_4/analysis/v94-build/out /tmp/oro-f4-v1/v94-build/log
python3 -IB - install <<'INSTALL94'
from pathlib import Path
import re,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v94-plan/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','3a54534b555997b128dc1e0c3fff9588b5412d46:'+str(p)])
r94=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.S|re.M))
exec(r94['common'])
file=root/'agent.py'
assert file.read_bytes()==v93
blob=propose94('SP')
assert len(blob.decode('utf-8').encode())==899923 and sha(blob)=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da'
assert sha(blob)==get(root/'analysis/v94-plan/out/verified.json')['candidate']['sha']
file.write_bytes(blob)
print(len(blob),sha(blob))
INSTALL94
python3 -IB forks/fork_4/analysis/v1-build/originality.py forks/fork_4/agent.py --workers 4 --cache /tmp/oro-f4-v1/v6-peer > forks/fork_4/analysis/v94-build/out/origin-source.json
python3 -IB - <<'IDENTITY'
import json
d=json.load(open('forks/fork_4/analysis/v94-build/out/origin-source.json'))
assert d['static_checks_pass'] and d['bytes']==899923 and d['sha256']=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da' and not d['team']['unique_unexplained_matches']
print(d['team']['comparisons'],d['team']['distinct_peer_hashes'])
IDENTITY
```

Commit the verified source before preparing the distribution.

```bash
mkdir -p forks/fork_4/analysis/v94-build/out
set -euo pipefail
F=forks/fork_4
A=$F/agent.py
L=$F/analysis
B=$L/v94-build
test "$(sha256sum "$A" | cut -d' ' -f1)" = 22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da
test "$(sha256sum "$F/dist/agent.py"|cut -d' ' -f1)" = f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d
cp "$A" "$F/dist/agent.py"
ids=()
for label in distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899923
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 4 --cache /tmp/oro-f4-v1/v6-peer > "$B/out/origin-$label.json" &
    ids+=("$!")
done
for pid in "${ids[@]}";do wait "$pid";done
python3 -IB - <<'PY'
import json
from pathlib import Path
w=Path('forks/fork_4/analysis/v94-build/out')
for key in ('source','distribution'):
 d=json.loads((w/f'origin-{key}.json').read_bytes());t=d['team']
 assert d['static_checks_pass'] and d['bytes']==899923 and d['sha256']=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da' and t['comparisons']>=224 and not t['unique_unexplained_matches']
 print(key,t['comparisons'],t['distinct_peer_hashes'])
PY
```

## Two independent comparisons

Run sequentially. Both invocations of the shared builder write the same distribution before reading it back. Starting them together can expose an empty file between truncation and the write. Use an exclusive checkout for this stage. Prepare a distinct peer pool per comparison.

```bash
set -euo pipefail
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v94-build'
lab=Path('/tmp/oro-f4-v1/v94-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
import marshal,tempfile
from concurrent.futures import ProcessPoolExecutor
def store_features(path):
    import gc
    gc.disable()
    try:before,fp=controls29.stable_peer(path)
    finally:gc.enable()
    gc.collect(2)
    buf=marshal.dumps(fp)
    assert marshal.loads(buf)==fp
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
        f.write(buf)
        digest=hashlib.sha256(buf).digest()
        with Path(f.name+'.record').open('w') as log:
            log.write(json.dumps([str(path),before.hex(),digest.hex()]))
        return before,Path(f.name),digest
class Stored:
    def __init__(self,future):self.future=future
    def result(self):
        before,path,digest=self.future.result()
        buf=path.read_bytes()
        assert hashlib.sha256(buf).digest()==digest
        import gc
        was=gc.isenabled()
        gc.disable()
        try:return before,marshal.loads(buf)
        finally:
            if was:gc.enable()
class Pool(ProcessPoolExecutor):
    def __init__(self,max_workers):super().__init__(max_workers=10)
    def submit(self,fn,*args,**kw):
        assert fn is controls29.stable_peer
        return Stored(super().submit(store_features,*args,**kw))
with tempfile.TemporaryDirectory(dir=stage) as cache,patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer,ProcessPoolExecutor=Pool):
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

X=/tmp/oro-f4-v1/v94-build
python3 -IB -c "$program" freeze > "$X/log/scan2" 2>&1
python3 -IB -c "$program" build > "$X/log/scan1" 2>&1
cmp "$X/build/out/build.json" "$X/freeze/out/build.json"
```

## Historical environment

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v94-build
Y=$L/v68-plan
E=/tmp/oro-f4-v1/v94-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v68-plan
export Q W U E FREEZE59=c6a956ed704ace1adfb85dac81f6ab272b1c11d2
mkdir -p "$E" "$X/out"
section63() {
    python3 -IB - "forks/fork_4/analysis/v59-build/replay.md" "$1" <<'SECTION63'
import re,sys,pathlib,subprocess
path=pathlib.Path(sys.argv[1])
s=path.read_bytes()
assert s==subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(path)])
n=int(sys.argv[2])
part=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[n]
assert n in (2,3,4,5,9)
part=part.replace("v59-build","v94-build").replace("898817","899923").replace("'usable',1182","'usable',76").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['line_hold','paid_at','paid_echo','paid_now','pause_quote','pause_subject','sale_ok'] and found['added']==['CartGate.single_duty']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return rebind69(out(k.replace('-DV','-DOS'),'v68-plan'))")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""def rebind69(x):
    if type(x)==list:return [rebind69(r) for r in x]
    if type(x)==dict:
        u={k:rebind69(r) for k,r in x.items()}
        if u.get('sha256')==pin and u.get('bytes')==899991:u['bytes']=899923
        return u
    return pin if x=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce' else x
assert out('origin-SP','v94-plan')['static_checks_pass'] and out('origin-SP','v94-plan')['sha256']=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da'
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v93.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'").replace('return dict(control=previous,','return dict(control="f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d",')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='line_hold paid_at paid_echo paid_now pause_quote pause_subject sale_ok view_due approved_scope"}
export loader
```

## Historical controls

```bash
hist_pids=()
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 10 | sed 's/^for job in .*;do/for job in RECEIPTS SEQUENCE28;do/;s/in base source distribution;do/in source distribution;do/g')"
) &
hist_pids+=("$!")
(
eval "$(section63 4 | sed '/^proof59=/,$d')"$'\n)'
) &
hist_pids+=("$!")
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 8)"
) &
hist_pids+=("$!")
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 5/')"
for pid in "${hist_pids[@]}";do wait "$pid";done
eval "$(section63 9 | sed -n '30,99p')"
rebuild_kept=$(cat <<'MATRIX69'
def retained69(rows,base_records,previous,pin,read22,hash_row):
    import copy
    rows=copy.deepcopy(rows)
    def tagged(x,old,new,size):
        if type(x)==list:return [tagged(v,old,new,size) for v in x]
        if type(x)==dict:
            r={tagged(k,old,new,size):tagged(v,old,new,size) for k,v in x.items()}
            if x.get('sha256')==old:
                for k,n in [('bytes',size),('usable',899999-size)]:
                    if k in r:r[k]=n
            return r
        if x==old:return new
        return 'F' if x=='OTPRADLHVY' else x
    assert len(rows)==180
    proofs={}
    for key,r in rows.items():
        if not key.startswith('matrix:kept-'):continue
        original=base_records[key]
        assert original['sha256']==previous and hash_row(original)==r['digest']
        wanted=tagged(original,previous,pin,899923)
        if 'result_sha256' in wanted:
            if wanted['identical']:
                template=read22(key.split(':kept-')[1])
                before=tagged(template,wanted['control'],previous,899991)
                after=tagged(template,wanted['control'],pin,899923)
            else:
                before,after=original['trial'],wanted['trial']
            assert hash_row(before)==original['result_sha256'],key
            wanted['result_sha256']=hash_row(after)
        proofs[key]=wanted
        r['digest']=hash_row(wanted)
    assert len(proofs)==34
    return rows,proofs
prior59=checked59
def checked59(k):
    if k!='retained-DV':return prior59(k)
    if not hasattr(checked59,'bound'):
        past=out('controls-source','v76-build')
        old='b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb'
        keys=set(prior59(k))
        rows,proofs=retained69({key:r for key,r in out('jobs-source','v76-build').items() if key in keys},past,old,pin,lambda name:out(name,'v22-plan'),digest)
        for label in files:
            for job,record in proofs.items():
                assert json.loads((v.LAB/label/job/'evidence.json').read_bytes())==record,(label,job)
        checked59.bound=rows
    return checked59.bound
MATRIX69
)
common="$common
$rebuild_kept"
export common
eval "$(section63 9 | sed -n '1,28p')"
eval "$(section63 9 | sed -n '/^measure58 .*COUNTS59/,$p')"
```

## Additional checks

Run [physical tests](properties.md), [new shops and state tests](challenge.md) and [the decision comparison and collector](decision.md). Keep full assertion checking. The two independent comparisons must complete before recording the build.

## Read-only verification

At the initial build only, pass --write after the dash to create the manifest. For subsequent checks use the command as printed. A later checkout should restore this build revision to recover mutable paths.

```bash
python3 -IB - <<'VERIFY94'
from pathlib import Path
import json,sys,hashlib,subprocess,csv
from statistics import median
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
b=root/'analysis/v94-build'
z=b/'out'
p=root/'analysis/v91-plan'
source='6914ec8d568617b4c0b8932cd48e4a01ea272c8d'
prior='98637ee609ec88fbeaef7ceccfa4e6a72e22f715'
decision='0fb9bcd88b3d3577048f364499940a36a65d5af3'
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def get(n):return json.loads((z/(n+'.json')).read_bytes())
def git(rev,f):return subprocess.check_output(['git','show',rev+':'+str(f)])
def canonical(x):return sha(json.dumps(x,sort_keys=True,default=sorted).encode())
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()==git(source,root/'agent.py')
pin=sha(raw)
assert pin=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da' and len(raw)==899923
old=(root/'agent_v93.py').read_bytes()
assert old==git(prior,root/'agent_v93.py') and sha(old)=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
spec=json.loads(git(decision,p/'out/verified.json'))
assert spec['candidate']==dict(sha='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff',size=899998,usable=1)
revision='3a54534b555997b128dc1e0c3fff9588b5412d46'
study=root/'analysis/v94-plan'
ref=json.loads(git(revision,study/'out/verified.json'))
assert ref==json.loads((study/'out/verified.json').read_bytes()) and ref['selected']=='SP' and ref['archive']==prior
assert sha((study/'replay.md').read_bytes())==ref['recipe']
assert len(ref['evidence'])==44
for name,h in ref['evidence'].items():assert sha((study/'out'/name).read_bytes())==h,name
assert spec['trial']=='KSP' and sha((p/'replay.md').read_bytes())==spec['recipe']
assert spec==json.loads((p/'out/verified.json').read_bytes())
for name,h in spec['evidence'].items():assert sha((p/'out'/name).read_bytes())==h,name
assert len(spec['jobs'])==72 and len(spec['evidence'])==94
if (root/'agent_v94.py').exists():
    assert (root/'agent_v94.py').read_bytes()==raw
    record=json.loads((root/'agent_v94.json').read_bytes())
    second=json.loads((root/'dist/gate-v94.json').read_bytes())
    assert record['artifact']==dict(bytes=len(raw),sha256=pin)and record['version']==94 and not record['paid_evaluations'] and not record['submissions']
    assert raw==git(record['build_commit'],root/'dist/agent.py')
    assert second['ok'] and second['artifact_sha256']==pin and second['compared']>=get('gate')['compared']
gate=get('gate')
assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']>=536
inv=get('inventory')
assert inv['source']==pin and (inv['lines'],inv['bindings'],inv['functions'],inv['fields'],inv['accesses'],inv['dispatch'],inv['receivers'])==(16721,20741,1441,696,5331,5854,6094)
pairs=get('paired')
assert pairs['source']['index']==pairs['distribution']['index']
for k,hv in pairs['source']['index'].items():assert sha((z/k).read_bytes())==hv,k
assert pairs['dependencies']==dict(added=[],changed=[],removed=[])
assert pairs['fields']==dict(added=[],changed=[],removed=[])
assert get('timeline')['V']['n']==72 and get('timeline')['V']['sha256']==pin
def read(n):
    with (z/(n+'.csv')).open()as f:return list(csv.DictReader(f))
assert len(read('observed'))==1876 and len(read('observed_calls'))==1325
assert len(read('step-alias'))==56
from collections import Counter
assert Counter(r['local']for r in read('grant-alias'))==dict(quote=5,items=7,cart=3,rx=5,sr=4,sub=3)
assert sum(r['resolved']=='CartGate.quote_matches'for r in read('grant-alias'))==5
ops=read('line-map')
x=y=0
for row in ops:
    i,j=int(row['v93_count']),int(row['v94_count'])
    assert int(row['v93_start'])==x+1 and int(row['v94_start'])==y+1
    if row['operation']=='equal':assert old.splitlines()[x:x+i]==raw.splitlines()[y:y+j]
    else:assert i==j==1 and y+1 in (10410,10412,10414,10416)
    x+=i;y+=j
assert (x,y)==(16721,16721)
for side in ('source','distribution'):
    o=get('origin-'+side)
    assert o['sha256']==pin and o['static_checks_pass'] and o['team']['comparisons']>=226 and not o['team']['unique_unexplained_matches']
    ok=get('properties')[side]
    assert ok['sha']==pin and set(ok['jobs'])==set(spec['jobs'])
    assert {k for k,x in ok['jobs'].items()if not x}=={'maps','tables','locked','terminal'}
    assert ok['checks']=={k:v for k,v in spec['evidence'].items() if k not in ('cost.json','chargecost.json','origin-KSP.json')}
    assert set(ok['observed'])==set(ok['checks']) and ok['observed']==get('properties')['source']['observed']
    assert ok['scan']['ok'] and ok['scan']['comparisons']>=226
    for k,row in get('cpu-'+side).items():
        assert row['delta']==median(row['ns']['KSP'])-median(row['ns']['V'])<20000000
        assert row['flags']==json.loads((p/'out/cost.json').read_bytes())[k]['flags']
    assert len(get('charges-'+side))==16
    for k,row in get('charges-'+side).items():
        assert row['delta']==median(row['KSP']['ns'])-median(row['V']['ns'])<20000000
        assert all(len(row[a]['ns'])==12 for a in ('V','KSP'))
    c=get('controls-'+side)
    r=get('jobs-'+side)
    assert len(c)==45 and len(r)==191 and sum(x.get('rows',0) for x in r.values())==18328
    assert sum('rows'in x for x in r.values())==146
    assert sum(k.startswith('matrix:kept-')for k in r)==34
    for k,t in r.items():
        assert t['job']==k and t['file']==side and any(t['hits'].values()) and t['sha256']==pin
        if k in c:assert t['digest']==canonical(c[k])
    assert c['check:static']['static_checks_pass'] and not c['check:static']['team']['unique_unexplained_matches']
    for n in ('integrated','history'):
        d=get(n+'-'+side)
        assert all(t['candidate']==t['reference'] for t in d['rows'].values())
        assert d['pin']==pin and dict(pin=spec['candidate']['sha'],digest=canonical(d['rows']),stats=d['stats'])==json.loads((p/'out'/(n+'.json')).read_bytes())
    for name,num in [('receipts',74),('sequence28',28)]:assert get(name+'-'+side)['rows']==num
    confirmed=get('selection')[side]
    assert len(confirmed['jobs'])==9 and len(confirmed['matched'])==11
    for name,value in confirmed['matched'].items():assert ref['evidence'][name+'.json']==value
    assert confirmed['retained']==json.loads((study/'out/retained.json').read_bytes())
    for test in confirmed['retained'].values():
        for name,value in test.items():assert ok['observed'][name]==value
    origin=json.loads((study/'out/timing.json').read_bytes())
    assert len(get('predicate-'+side))==len(origin)==24
    for k,row in get('predicate-'+side).items():
        assert row['returns']==origin[k]['returns']
        assert len(row['ns']['SP'])==len(row['ns']['V'])==12
        assert row['delta']==median(row['ns']['SP'])-median(row['ns']['V'])<20000000
    for name,n,m in [('fresh',416,232),('edge',240,120)]:
        d=get(name+'-'+side)
        assert d==get(name+'-source')
        assert len(d['base'])==n and len(d['delta'])==m
        curr=d['base']|d['delta']
        assert sha(json.dumps(curr,sort_keys=True,default=sorted,separators=(',',':')).encode())==d['digest']
        if name=='edge':
            for key,states in d['delta'].items():
                assert len(states[2]['hold'][1])==2 and bool(states[-1]['hold'])==states[-1]['unclear']==(key.split('/')[-1]not in ('exact','prior'))
            continue
        assert d['control']==dict(n=416,support=64,miss=16,repair=0,unknown=32,conflict=232,unfinished=8,calls=3160,messages=344)
        assert d['current']==dict(n=416,support=64,miss=16,repair=16,unknown=32,conflict=32,unfinished=8,calls=3968,messages=144)
        assert len(d['reversed'])==25
        for key,x in curr.items():
            a=d['base'][key]
            assert x['contacts']<=a['contacts'] and (x['closed']or not a['closed'])
            assert 'P'not in x['path']or 'P'in a['path']
            if key in d['reversed']:
                rev=d['reversed'][key]
                assert rev[:2]==x['stream'][:2][::-1] and rev[2:]==x['stream'][2:]
            if key in d['delta']:
                i=next(i for i,e in enumerate(x['wire']) if e['code']=='B')
                assert a['issued'][:3]==x['issued'][:3] and x['wire'][:i+1]==a['wire'][:i+1]
assert len(read('fresh-cases'))==416
assert len(read('fresh-summary'))==33
assert get('selection')['source']==get('selection')['distribution']
assert len(ops)==9 and ref['candidate']['sha']==pin and ref['candidate']['size']==len(raw)
inversion=get('natural-arrival')
left,right=inversion['source'],inversion['distribution']
assert inversion['case']=='3/both/ordinary' and left==dict(right,stream=left['stream'])
assert right['stream']==left['stream'][:2][::-1]+left['stream'][2:]
assert get('charge-alias')==dict(at=32,cv=32,pay=32,name=32,u=28,checked=32,invalid=320)
assert len(read('charge-alias'))==22
proof=dict(identity=dict(bytes=len(raw),sha256=pin),control=sha(old),source=source,archive_control=prior,legacy=decision,decision=revision,release='hold',submitted=False,paid=False,
    recipes={name:sha((b/name).read_bytes())for name in ('replay.md','properties.md','challenge.md','decision.md')},
    evidence={f.name:sha(f.read_bytes())for f in sorted(z.iterdir())if f.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
assert get('verified')==proof
print(pin,len(raw),len(proof['evidence']),gate['compared'])
VERIFY94
```

## Archive the verified local commit

Only at the original freeze, with distribution and evidence committed and both comparison outputs present, run the following once. The archive is immutable.

```bash
python3 -IB - <<'FREEZE94'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v94-build'
target=root/'agent_v94.py'
gate=root/'dist/gate-v94.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v94-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=510
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=94,label='Preserve seller and pack restrictions across incomplete cart observations'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==94 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE94
```

## Interrupted comparisons

During this build the initial concurrent attempt read a zero-byte artifact. The failed result was discarded. Only the interrupted archive comparison retained its own fingerprint buffers. The following recovery block applies only to the same incomplete archive stage. It checks each current peer and fingerprint digest, recomputes missing or changed records and runs a completely new build comparison after the archive stage finishes. For a fresh replay use the sequential commands above.

```bash
set -euo pipefail
X=/tmp/oro-f4-v1/v94-build
payload=$(cat <<'CONTINUE'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v94-build'
lab=Path('/tmp/oro-f4-v1/v94-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
import marshal
# Each terminated worker pool left its own checked buffers for this build.
folds=list(stage.glob('tmp*'))
assert len(folds)==1
directory=folds[0]
class Pending:
    def __init__(self,path,owner):
        self.path=path
        self.owner=owner
    def result(self):
        path=self.path
        o=self.owner
        if path in o.files:
            pin,raw,digest=o.files.pop(path)
            if raw.is_file()and hashlib.sha256(path.read_bytes()).digest()==pin:
                b=raw.read_bytes()
                assert hashlib.sha256(b).digest()==digest
                o.used+=1
                return pin,marshal.loads(b)
        o.new+=1
        return controls29.stable_peer(path)
class Pool:
    def __init__(self,max_workers):
        self.files={}
        self.seen=set()
        self.new=self.used=0
        self.refresh()
    def __enter__(self):return self
    def refresh(self):
        for rec in directory.glob('*.record'):
            if rec in self.seen:continue
            try:
                peer,pin,digest=json.loads(rec.read_bytes())
                raw=rec.with_suffix('')
                saved=raw
            except (FileNotFoundError,json.JSONDecodeError):continue
            self.files[Path(peer)]=(bytes.fromhex(pin),saved,bytes.fromhex(digest))
            self.seen.add(rec)
    def submit(self,fn,path):
        assert fn is controls29.stable_peer
        return Pending(path,self)
    def __exit__(self,*args):
        print(stage.name,self.used,self.new,flush=True)
with patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer,ProcessPoolExecutor=Pool):
    prior.run()
assert actual(root/'agent.py')==actual(root/'dist/agent.py')
g=json.loads((stage/'out/build.json').read_bytes())
assert g['ok'] and g['artifact_sha256']==hashlib.sha256((root/'agent.py').read_bytes()).hexdigest()
if stage.name=='build':
    (b/'out').mkdir(exist_ok=True,parents=True)
    (b/'out/gate.json').write_bytes((stage/'out/build.json').read_bytes())
print(g['compared'],g['similarity_worst_unpublished'])
CONTINUE
)
python3 -IB -c "$payload" freeze > "$X/log/freeze-resume" 2>&1
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v94-build'
lab=Path('/tmp/oro-f4-v1/v94-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da'
    assert raw==prior.committed('HEAD',root/'agent.py') and len(raw)<900000
    prior.PIN=hashlib.sha256(raw).hexdigest()
    return raw.decode()
import marshal,tempfile
from concurrent.futures import ProcessPoolExecutor
def store_features(path):
    import gc
    gc.disable()
    try:before,fp=controls29.stable_peer(path)
    finally:gc.enable()
    gc.collect(2)
    buf=marshal.dumps(fp)
    assert marshal.loads(buf)==fp
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
        f.write(buf)
        digest=hashlib.sha256(buf).digest()
        with Path(f.name+'.record').open('w') as log:
            log.write(json.dumps([str(path),before.hex(),digest.hex()]))
        return before,Path(f.name),digest
class Stored:
    def __init__(self,future):self.future=future
    def result(self):
        before,path,digest=self.future.result()
        buf=path.read_bytes()
        assert hashlib.sha256(buf).digest()==digest
        import gc
        was=gc.isenabled()
        gc.disable()
        try:return before,marshal.loads(buf)
        finally:
            if was:gc.enable()
class Pool(ProcessPoolExecutor):
    def __init__(self,max_workers):super().__init__(max_workers=10)
    def submit(self,fn,*args,**kw):
        assert fn is controls29.stable_peer
        return Stored(super().submit(store_features,*args,**kw))
with tempfile.TemporaryDirectory(dir=stage) as cache,patch.multiple(prior,HERE=stage,actual=actual,fingerprint=controls29.stable_peer,ProcessPoolExecutor=Pool):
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

X=/tmp/oro-f4-v1/v94-build

python3 -IB -c "$program" build > "$X/log/build-again" 2>&1
cmp "$X/build/out/build.json" "$X/freeze/out/build.json"
```

The physical suite also received a termination signal. Before resuming it in its own directory, check the exact inputs and marker set, then run group one in [the physical checks](properties.md) again. The final collector requires every job and every output digest.

```bash
set -euo pipefail
python3 -IB - <<'RESTART'
from pathlib import Path
import hashlib,json
root=Path('forks/fork_4')
pin='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da'
for side,f in [('source','agent.py'),('distribution','dist/agent.py')]:
    raw=(root/f).read_bytes()
    assert len(raw)==899923 and hashlib.sha256(raw).hexdigest()==pin
    w=Path('/tmp/oro-f4-v1/v94-build/physical')/side
    jobs={p.stem:json.loads(p.read_bytes()) for p in w.glob('*.ok')}
    assert set(jobs)<=set(json.loads((root/'analysis/v91-plan/out/verified.json').read_bytes())['jobs'])
    print(side,len(jobs),flush=True)
RESTART
```
