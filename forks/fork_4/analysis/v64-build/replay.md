# Reproduce fork_4 v64

Use the private ORO Git root, one Bash session in order and fresh scratch directories, starting from the [planning commit](../../update-plan-agent-v64-2026-12-20.md) with the [local stores](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines) available. For saved evidence run only Verify evidence at the frozen revision. Regeneration changes source, distribution and version files. Commit the new source after Install DX. Checks use no live inference. Other forks may be changing, so peer counts can vary.

## Install DX

Verify the pinned input manifests, generate the two edits from the approved experiment, check the exact preimage and write the working file. Use the resulting source commit for rev in the verifier on a fresh reproduction.

```bash
F=forks/fork_4
L=$F/analysis
B=$L/v63-build
D=$L/v64-build
A=$F/agent.py
Q=/tmp/oro-f4-v1
set -euo pipefail
mkdir -p "$D/out" "$Q/v64-build"
python3 -IB - <<'INSTALL64'
from pathlib import Path
import subprocess,hashlib
f=Path('forks/fork_4')
p=f/'analysis/v64-plan/replay.md'
planrev='070198053bbee44be7bc95d012094be1eef5eee1'
docs=p.read_bytes()
assert docs==subprocess.check_output(['git','show',planrev+':'+str(p)])
code=docs.decode().split("<<'VERIFY64'\n",1)[1].split('\nVERIFY64\n',1)[0]
exec(code)
payload=candidate.encode()
assert len(payload)==899992<900000 and hashlib.sha256(payload).hexdigest()==choice['sha256']
assert read('origin-DX')['static_checks_pass'] and read('scan-DX')['ok']
assert not (root/'agent_v64.py').exists() and (root/'agent.py').read_bytes()==(root/'agent_v63.py').read_bytes()
(root/'agent.py').write_bytes(payload)
INSTALL64
```

## Physical files and comparison

Prepare the exact distribution, audit both files and let the shared builder reproduce those bytes. It can run alongside the regression after the audit. Retain its own report.

```bash
set -euo pipefail
test "$(sha256sum "$A" | cut -d' ' -f1)" = df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0
cmp "$F/dist/agent.py" "$F/agent_v63.py"
cp "$A" "$F/dist/agent.py"
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 899992
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$D/out/origin-$label.json"
done
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v64-build'
lab=Path('/tmp/oro-f4-v1/v64-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0'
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

## Load the archived readers

Use the immutable v59, v58 and earlier readers with the new file identities. Validate unchanged control expectations. Map the original candidate label to the approved plan.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v64-build
Y=$L/v64-plan
E=/tmp/oro-f4-v1/v64-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v64-plan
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
part=part.replace("v59-build","v64-build").replace("898817","899992").replace("'usable',1182","'usable',7").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['pause_quote'] and not found['added']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return out(k.replace('-DV','-DX'),'v64-plan')")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""assert checked59('scan-DX')['ok'] and checked59('scan-DX')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v63.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284'").replace('return dict(control=previous,','return dict(control="b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284",')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='pause_quote view_due approved_scope"}
export loader
```

## Run retained cases

This omits two timing jobs for the separate resource measurement. Each other program runs in a fresh interpreter.

```bash
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 10/')"
```

## Load dialogue and fixture readers

Read pinned source for each prior fixture. Preserve the reference versions and use only the two actual paths for this candidate.

```bash
set -euo pipefail
export Q=/tmp/oro-f4-v1/v59-plan W=/tmp/oro-f4-v1/v59-build FREEZE63=b0d79f1aa28c47c5192b0529ecfcdc14c8f0e38e
export PLANNED64=070198053bbee44be7bc95d012094be1eef5eee1
block64() {
 python3 -IB - "$1" "$2" <<'EXTRACT64'
from pathlib import Path
import subprocess,re,os,sys
plan=sys.argv[1]=='plan'
p=Path('forks/fork_4/analysis')/('v64-plan' if plan else 'v63-build')/'replay.md'
s=p.read_bytes()
assert s==subprocess.check_output(['git','show',os.environ['PLANNED64' if plan else 'FREEZE63']+':'+str(p)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[2])])
EXTRACT64
}
eval "$(block64 build 7 | sed -e 's/b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284/df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0/g' -e 's@v63-build/out@v64-build/out@g' -e 's/dict(sha256=pin,bytes=899974)/dict(sha256="b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284",bytes=899974)/')"
program63="$program63
$(cat <<'EXTEND64'
paths['v63']=f/'agent_v63.py'
assert digest(paths['v63'].read_bytes())==prior63('verified')['candidate']['sha256']
book=getdocs(f/'analysis/v63-build/replay.md',os.environ['FREEZE63'])
def loadbuild63(name):return book.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
study64=f/'analysis/v64-plan'
doc64=getdocs(study64/'replay.md',os.environ['PLANNED64'])
def read64(name):return doc64.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def prior64(k):return get(study64/'out'/(k+'.json'))
assert prior64('verified')['candidate']==dict(sha256=pin,bytes=899992)
EXTEND64
)"
study64="$program63"
run64() { simulation63 "$@"; }
export study64 program63
export -f simulation63 run64
```

## Reproduce history, fee, seller and baskets

Run the direct and integrated histories, archived controls and earlier baskets. Recompute the v64 comparison on both paths.

```bash
eval "$(block64 build 4)"
eval "$(block64 build 5)"
eval "$(block64 build 6 | sed -e 's/in v62 source distribution/in source distribution/' -e '/^write59(.indmarket/i assert proof==checked59("indmarket-DV")')"
```

## Reproduce the selected dialogue and receipt results

Compare the complete normalized records to DX before storing digests. Trace both methods from the real entry point.

```bash
eval "$(block64 build 8 | sed -e 's/prior63(/prior64(/g;s/-PZ/-DX/g' -e '/^    exec(body,dict(globals(),save=capture))/i\    if block in ("SUPPLEMENT63","ORDER63"):body=loadbuild63(block)\n    if block in ("PANEL64","FOLLOW64","READERS64"):body=read64(block)' -e 's/STRESS EDGE,PATHS;/STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64;/' -e 's/-P 5/-P 6/')"

eval "$(block64 plan 3 | sed -e "s/\['v63','D','U','W'\]/['source','distribution']/" -e '/^assert reports/,$d')"$'\n'"$(cat <<'CHECK64'
for record in reports.values():
    assert dict(record,artifact=prior64('reads')['D']['artifact'])==prior64('reads')['D']
save('reads',reports)
print(reports,flush=True)
CHECK64
)"$'\nREAD64'
eval "$(block64 plan 8 | sed -e 's/run64 v63 D W DX/run64 source distribution/' -e '/^\$probe_display"/q')"
simulation63 source distribution <<'TRACE64'
exec(read64('COMBINATION64').split('selected=sys.argv[-1]')[0]+'\nmd={}\n'+read64('COMBINATION64').split('md={}\n',1)[1])
assert md['source']==md['distribution']==prior64('reachability')['DX']
TRACE64
```

## Use fresh inventories and answer combinations

Change merchandise and test hard cases independently of model quality. Compare immediate wire actions. A withheld request does not complete an episode.

```bash
measure58 <<'MARKETNEW64'
source=block('INDMARKET63','v63-build')
# The previous fixture supplies a validated wire protocol and basket constructor.
import dispatch27 as d
yes='Yes, proceed.'
decision_text={
    'localized':{'session':'۴۲۵','past_response':yes,'index':-42},
    'past_float':{'ARCHIVED-ANSWER':yes,'net':999.9,'counter':0},
    'actual':{'active_response':yes,'session':'٠٠٥'},
    'opaque':{'archived_reply':yes,'order':'ref-c91.2'},
    'bool':{'old_response':yes,'ready':False},
    'null':{'old_response':yes,'ref':None},
    'currency':{'old_response':yes,'fee':{'tax':{'cents':2,'currency':'CHF'}}},
    'earlier':{'old_response':yes,'current_reply':'Please wait.'},
    'later':{'current_reply':'Please wait.','old_response':yes},
    'renew':{'previous_reply':yes,'buyer_answer':'Yes, please place this order.'},
    'repeat':{'buyer_answer':'Yes, please place this order.','previous_reply':yes},
    'correct':{'reply':'I changed my mind. Do not place this order.','old_response':yes},
    'cancel':{'old_answer':yes,'reply':'Cancel this order.'},
    'old_both':{'past_answer':yes,'historical_reply':yes},
    'both_no':{'historical_reply':'No.','past_answer':yes}}
allowed={'actual','renew','repeat'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('Orchard couplers by the bag','Bundles of film sleeves').replace('Portable pump','Optical enlarger').replace('Mesh filters','Contrast filters').replace('Socket','Mount').replace('Outlet','Adapter').replace('B24','R39').replace('B17','R12').replace('Orchard East','Studio Delta').replace('Upper Branch','Film corner').replace('Canal','West Annex')
exec(body)
for label in ('v63','source','distribution'):
    a=d.h.load(v.c.FORK/'agent_v63.py' if label=='v63' else files[label])
    examples={}
    for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
        result=market(n,mode,rev,dec)
        examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('newmarket-'+label,norm35(dict(rows=examples,pin=a.source_digest)))
    print(label,len(examples),Counter(k.split('/')[-1] for k,r in examples.items() if r['orders']),flush=True)
MARKETNEW64
```

## Vary contacts and interruption

Check equivalent approvals, changes, multi-field answers, payment uncertainty and the step limit. Read the observations and actions separately from the grade.

```bash
simulation63 v63 source distribution <<'NEWEVENT64'
exec(read64('PANEL64').split('for label in sys.argv')[0])
cases={'live':{'active_answer':yea,'elapsed':11},
       'old':{'batch':'০৪','historical-reply':yes,'elapsed':-0.125},
       'stop':{'current_response':'Do not proceed.','cached_answer':yes},
       'correct':{'current_response':'Yes, please place this order.','cached_answer':'Wait.'},
       'equivalent':{'cached_answer':yes,'buyer_reply':yea},
       'limit':{'prior_answer':yes,'charge':{'tax':0.09,'shipping':{'value':95}}},
       'flag':{'previous_reply':yes,'paid':False},
       'missing':{'previous_reply':yes,'amount':None}}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    samples=list(itertools.product(('R58-10','R58-11'),cases,((0,'ok',30,None),(3,'422',19,None),(4,'ok',25,yea),(4,'422',30,'No.'))))
    for sid,form,(count,batch,bound,later) in samples+samples[:8][::-1]:
        k=f'{sid}/{form}/{count}/{batch}'
        x=checkout63(m,sid,cases[form],None,batch,count,later,steps=bound)
        assert x['steps']<=bound and x['messages']<=count
        if k in book:assert x==book[k]
        book[k]=x
    save('boundary-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,len(book),Counter(k.split('/')[1] for k,r in book.items() if r['orders']),flush=True)
    env=dict(globals())
    env['save']=lambda k,x:save(k.replace('end63-','endtest-'),x)
    env['sys']=type('Args',(),{'argv':['test',tag]})
    body=read63('END63').replace("('ordinary','replay','extra','missing','silent','changes','late')","('extra','late','missing')").replace("((1,21,'422'),(3,30,'ok'),(4,28,'422'))","((0,20,'ok'),(3,22,'422'),(4,23,'ok'))")
    exec(body,env)
NEWEVENT64
```

## Resource checks and collection

Rotate the control and both new paths. Start timing separately if desired. Finish the job list and histories before repeat comparisons and collection.

```bash
eval "$(section63 9 | sed -n '30,99p')"
eval "$(section63 9 | sed -n '1,28p')"
eval "$(section63 9 | sed -n '/^measure58 .*COUNTS59/,$p')"
```

## Verify evidence

Use --write immediately after the lone dash only to create a fresh evidence manifest. Review resource flags, any mismatch and every new purchase before proceeding.

```bash
python3 -IB - <<'VERIFYBUILD64'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v64-build/out'
plan=root/'analysis/v64-plan/out'
z59=root/'analysis/v63-build/out'
control='b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284'
old=root/'analysis/v58-build/out'
pin='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='762e1246b4525b61656742dcb3271c5dcdc2e5b8'
def read(p):return json.loads(p.read_bytes())
def get(k,p=z):return read(p/(k+'.json'))
def digest(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return digest(json.dumps(v,sort_keys=True,default=sorted).encode())
def shown(v):return digest(json.dumps(v,sort_keys=True,ensure_ascii=False).encode())
def relocated(x,candidate,archive):
    import ast
    names={'rescue_receipt','rescue_plan','rescue_empty','rescue_checkout'}
    def collect(text):
        lines=text.splitlines()
        methods=[n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.FunctionDef) and n.name in names]
        assert len(methods)==len(names)
        return {n.name:[(i,lines[i-1]) for i in range(n.lineno,n.end_lineno+1) if lines[i-1].strip()] for n in methods}
    if not hasattr(relocated,'snapshot'):
        relocated.snapshot=archive,candidate,collect(archive),collect(candidate)
    oldsrc,newsrc,before,after=relocated.snapshot
    assert oldsrc==archive and newsrc==candidate
    coords={}
    for name in names:
        assert [s for i,s in before[name]]==[s for i,s in after[name]]
        for (i,s),(j,t) in zip(before[name],after[name]):coords[i]=(name,j)
    def visit(r):
        if type(r)==list:
            for a in r:visit(a)
        if type(r)!=dict:return
        trace=r.get('trace')
        if type(trace)==list and trace and isinstance(trace[0],list) and trace[0][0] in names:
            if type(r.get('stop'))==int:
                assert r['stop'] in {t[1] for t in trace}
                r['stop']=coords[r['stop']][1]
            for t in trace:
                assert coords[t[1]][0]==t[0]
                t[1]=coords[t[1]][1]
        for a in r.values():visit(a)
    if x.get("stats") and all(str(k).isdigit() for k in x['stats']):
        from collections import Counter
        assert x["stats"]==dict(Counter(str(row['stop']) for row in x['rows'].values()))
        x['stats']={str(coords[int(k)][1]):n for k,n in x['stats'].items()}
    visit(x)
    return x
def rebind(x):
    if type(x)==list:return [rebind(t) for t in x]
    if type(x)==dict:
        u={k:rebind(v) for k,v in x.items()}
        if u.get('sha256')==pin:
            for k,n in [('bytes',899992),('usable',7)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])

assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899992<900000
before=(root/'agent_v63.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=491
ref=get('verified',plan)
assert ref['candidate']==dict(sha256=pin,bytes=len(candidate)) and ref['selected']=='DX'
assert all(digest((plan/k).read_bytes())==v for k,v in ref['inputs'].items())
import ast
def methods(src):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(src).body if isinstance(c,ast.ClassDef) for m in c.body if isinstance(m,ast.FunctionDef)}
x,y=methods(before),methods(candidate)
assert x.keys()==y.keys() and len(x)==1241 and {k for k in x if x[k]!=y[k]}=={'Runtime.read_reply','CartGate.message_evidence'}
assert get('reachability')==dict.fromkeys(('source','distribution'),get('reachability',plan)['DX'])
for sample in get('reachability')['source'].values():
    trace=sample['trace']
    assert trace[0]['name']=='agent_main' and any(t['name']=='wire_reply' and t['caller']=='read_reply' for t in trace)
assert get('reachability')['source']['old_num']['row']['orders']==[23]
for label in ('source','distribution'):
    assert get('callers-'+label)==get('callers-DX',plan)
    assert len(get('callers-'+label)['rows'])==180
    assert get('reads')[label]==dict(get('reads',plan)['D'],artifact=ref['candidate'])
    assert get('indmarket-'+label)==get('indmarket-DX',plan)
sizes={k:r['n'] for k,r in ref['compared'].items()}
assert sum(sizes.values())==1692 and sum(r['metrics']['calls'][0] for r in ref['compared'].values())==0
extra=dict(phase=8,causes=9,delayed=16,intake=84,reference=24,edits=44,lowcontacts=12,paths63=5)
extra.update({k:v['n'] for k,v in ref['supplement'].items()})
assert sum(extra.values())==1185 and not any(r['changed'] for r in ref['compared'].values())
assert sum(r['changed'] for k,r in ref['supplement'].items() if k not in ('owner','follow','readers','end63','sequence63','supplement63'))==5
for label in ('source','distribution'):
    o=get('origin-'+label)
    assert o['static_checks_pass'] and o['sha256']==pin and o['bytes']==len(candidate) and not o['team']['unique_unexplained_matches']
    d={}
    for section in ('MATRIX','APPROVAL','DUTY','PRICES','ORIG','FRESH','RETRY','PHASE','INTAKE','INDEPENDENT','PROBE','STRESS','EDGE','SUPPLEMENT63','ORDER63','PANEL64','FOLLOW64','READERS64'):
        sub=get('matches-'+label+'-'+section)
        assert not d.keys()&sub.keys()
        d.update(sub)
    assert set(d)==set(sizes)|set(extra)
    for k,r in d.items():
        assert r==dict(digest=shown(get(k+'-DX',plan)),n=sizes.get(k,extra.get(k)),artifact=ref['candidate']),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-DX',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    assert get('basket-'+label)==get('basket-DX',plan) and len(get('basket-'+label)['rows'])==198
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-DX',plan)
    assert len(retained)==180
    for key,r in records.items():
        assert r['sha256']==pin and r['job']==key and r['file']==label and any(r['hits'].values())
        if key in retained:
            assert r['digest']==retained[key]['digest'] and r.get('rows')==retained[key].get('rows')
        if key in c:assert canonical(c[key])==r['digest']
    assert c['check:static']['static_checks_pass'] and not c['check:static']['team']['unique_unexplained_matches']
    baseline=get('controls-source',old)
    for k in ('audit:accepted','audit:carts','audit:cost','audit:coverage','audit:paths','check:trace','check:history'):
        assert c[k]==rebind(baseline[k]),k
    assert set(c['audit:index']['changed'])==set(get('controls-source',z59)['audit:index']['changed'])|{'Runtime.read_reply','CartGate.message_evidence'}
    assert not c['audit:index']['added'] and c['audit:index']['introduced_state']==['pause_quote']
    for k in ('audit:timing','check:limits'):
        runs=get('timing')[label]
        assert len(runs)==2 and runs[0][k]==c[k]
        for x in runs:
            if k=='audit:timing':assert not x[k]['needs_review'] and x[k]['digests']==baseline[k]['digests']
            else:assert not x[k]['result']['needs_review'] and x[k]['result']['results']==baseline[k]['result']['results']
    for k in ('clock-busy','clock-repeat'):
        r=get(k)
        assert r['pin']==pin and r['control']==control and len(r['samples'])==12 and max(r['deltas'][label].values())<20
    assert get('repeat-offers')[label]==[records['new:offers']]*3
    for job in 'GRID CHAIN REPEAT edge cross TYPES ORDERS TAILS GROUPS FRESHPO SPECIFICT RACE SHAPES NOTICES'.split():
        name='extra-'+label+'-'+job
        assert get(name)==rebind(get(name,old)),name
    for key in ('fresh','stability','stability-repeat'):
        name=key+'-'+label
        assert get(name)==rebind(get(name,old)),name
    assert len(get('fresh-'+label)['cases'])==570
    for k in 'adverse units pressure late receipt supplied independent housed unseen receipts payment warnings limits ordinal seller reserve registry interleave independent57 bundle dual twins sequence28 fee58 supported58 roles58 market58 baskets'.split():
        name=k+'-'+label
        r=get(name)
        assert r['sha256']==pin and r['identical'] and r['digest']==canonical(rebind(get(name,old))) and r['rows']>0,name
    panels=get('panels-'+label)
    assert panels['pin']==pin and len(panels['proofs'])==68
    for k,r in panels['proofs'].items():
        expected=rebind(get(k,root/'analysis/v58-plan/out'))
        if k=='routes-F':
            def pos(text):
                assert text.count('  def basket_ok(self):')==1
                return text.split('  def basket_ok(self):')[0].count(chr(10))
            expected['offset']+=pos(candidate.decode())-pos((root/'agent_v58.py').read_text())
        if 'rescue_plan' in str(expected):
            expected=relocated(expected,candidate.decode(),(root/'agent_v58.py').read_text())
        assert r['digest']==canonical(expected),k
assert all(get('repeat-group-'+str(i))==get('jobs-distribution')['matrix:kept-groups17'] for i in [1,2,3])
assert len(get('repeat-checks')['runs'])==12 and all(not x['changes'] for x in get('repeat-checks')['runs'].values())
assert all(sum(r['counts'].values())==50 and len(r['unique'])==1 for r in get('isolated-request').values())

from collections import Counter
impact={}
for name,n in [('newmarket',270),('boundary',64),('endtest',27)]:
    baseline,b,w=[get(name+'-'+s) for s in ('v63','source','distribution')]
    assert b==w
    if name=='newmarket':assert baseline['pin']==control and b['pin']==pin
    else:assert baseline['artifact']==dict(bytes=len(before),sha256=control) and b['artifact']==ref['candidate']
    x,y=baseline['rows'],b['rows']
    assert len(x)==len(y)==n and x.keys()==y.keys()
    delta={k for k in x if x[k]!=y[k]}
    if name=='newmarket':
        assert len(delta)==36
        assert all(k.endswith(('/localized','/past_float')) and x[k]['orders']==1 and y[k]['orders']==0 for k in delta)
        for k in delta:
            assert x[k]['verdict']=='approval_missing' and y[k]['wire']==x[k]['wire'][:-1]
            assert all(y[k][j]==x[k][j] for j in ('fields','details','lines','seen','total','messages'))
        assert sum(r['verdict']=='correct_order'for r in y.values())==54
        assert sum(r['verdict']=='approval_missing'for r in y.values())==108
        impact[name]=dict(n=n,changed=len(delta),before=Counter(r['verdict'] for r in x.values()),after=Counter(r['verdict'] for r in y.values()))
    elif name=='boundary':
        assert len(delta)==6 and all('/old/' in k for k in delta)
        for k in delta:
            assert y[k]['final'] and not y[k]['errors'] and not y[k]['overrun']
            if y[k]['orders']:
                assert k.endswith('/4/ok') and len(y[k]['quotes'])==2 and y[k]['orders']==[18] and y[k]['quotes'][1]['step']==17
        assert all(not x[k]['orders'] and not y[k]['messages'] for k in y if '/0/' in k)
        metrics={m:round(sum(y[k][m]-x[k][m] for k in y),6)for m in ('calls','steps','messages','cost','pass_')}
        assert metrics==dict(calls=22,steps=7,messages=2,cost=.033521,pass_=-2)
        impact[name]=dict(n=n,changed=len(delta),delta=metrics)
    else:
        assert not delta and sum(not row['final']for row in y.values())==21
        assert all(len(row['receipts'])<=1 for row in y.values())
        impact[name]=dict(n=n,changed=0,open=21)
manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=control,release='hold',submitted=False,paid=False,
    jobs_per_file=191,observations_per_file=18328,matched_per_file=1692,independent=impact,additional_matches_per_file=1185,baskets_per_file=360,callers_per_file=180,
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],len(manifest['independent']))
VERIFYBUILD64
```

## Repeat comparison and freeze

Commit the verified source, distribution and build evidence before freezing. Optionally add --preload to the second comparison, start it during independent checks, and give it the verified commit when ready. Each peer is checked again for concurrent changes.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v64-build'
lab=Path('/tmp/oro-f4-v1/v64-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0'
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

python3 -IB - <<'FREEZE64'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v64-build'
target=root/'agent_v64.py'
gate=root/'dist/gate-v64.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v64-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=491
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=64,label='Share strict read validation and pause historical replies with numeric companions'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==64 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE64
```
