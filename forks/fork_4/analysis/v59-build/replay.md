# Reproduce fork_4 v59

Run from the private ORO Git root, one Bash session in the sequence shown. Rebuilding requires an isolated copy at the plan revision with the same local histories as the [prior build](../v58-build/replay.md). Recreate the verified review tree in the [plan's preparation step](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines) if absent. Use an unused v59-build scratch directory. The study inputs are read from their committed Markdown and evidence. No live model or paid shop call is made.

For saved evidence run only the verification block on the built tree. The materialization and freeze instructions change files and are for the original version sequence. They must never overwrite a frozen version. The historical harness retains its own original arm names and controls. In particular F denotes the source file under test, and v57 is the reference for several older families. Every current historical trace is also compared directly to v58.

## Install the confirmed changes

Start with both working files matching the v58 archive. Protect every multiline token. Check byte size, exact syntax and the committed study digest after reconstruction. Commit only the changed source at this point.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
B=$L/v58-build
I=$L/v59-plan
Z=$L/v59-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
export Q W
mkdir -p "$W" "$Z/out"
python3 -IB - <<'INSTALL59'
from pathlib import Path
import ast,hashlib,subprocess,re,os
root=Path('forks/fork_4')
proof=root/'analysis/v59-plan/replay.md'
assert proof.read_bytes()==subprocess.check_output(['git','show','eddc096607ef1b589e9710a2db0a6d9110464068:'+str(proof)])
src=(root/'agent_v58.py').read_text()
assert hashlib.sha256(src.encode()).hexdigest()=='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
for p in (root/'agent.py',root/'dist/agent.py'):assert p.read_bytes()==src.encode()
assert not (root/'agent_v59.py').exists()
code=proof.read_text().split("probe59=$(cat <<'PROBE59'")[1]
exec(code[code.index('import tokenize,io'):code.index('def trialfile')])
for tag,size in [('C',898295),('D',898526),('V',898586),('DV',898817)]:
    result=build(tag).encode()
    compile(result,'agent.py','exec')
    assert len(result)==size
    print(tag,size,hashlib.sha256(result).hexdigest())
assert hashlib.sha256(result).hexdigest()=='d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336'
(root/'agent.py').write_bytes(result)
INSTALL59
```

## Build and check public peers

The actual source commit is `684961c588f55cb577b23aa61e87839beca6cdbb`. The original run used the optional `--preload` argument to start reading peers before the commit, then supplied the committed revision through standard input. This command with the committed file already present has the same checks.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v59-build'
lab=Path('/tmp/oro-f4-v1/v59-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336'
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

## Load the pinned controls

Use a separate output directory. Inherit the historical readers from their original revision. Keep their references untouched and change expected identity fields only. The new dependency index is checked against the exact two additional methods. All other behavior controls must match.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
B=$L/v58-build
I=$L/v59-plan
Z=$L/v59-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
export Q W
mkdir -p "$W" "$Z/out"
section59() {
    python3 -IB - "$B/replay.md" "$1" <<'SECTION59'
import re,sys,pathlib,subprocess
path=pathlib.Path(sys.argv[1])
s=path.read_bytes()
assert s==subprocess.check_output(['git','show','d3f5a0ebadda8da5aca296574ce1a146e2088efa:'+str(path)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[2])])
SECTION59
}
eval "$(section59 0 | sed 's@/tmp/oro-f4-v1/v58-build@/tmp/oro-f4-v1/v59-build@g')"
extra59=$(cat <<'EXTRA59'
import os
b59=p.parent/'v59-build'
pin='d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336'
previous='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
def checked59(k):return out(k,'v59-plan')
def tested59(k):return out(k,'v59-build')
def write59(k,x):(b59/'out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin and len(raw)==898817
    return raw.decode()
def rebound(x):
    if type(x)==list:return [rebound(i) for i in x]
    if type(x)==dict:
        u={k:rebound(i) for k,i in x.items()}
        if u.get('sha256')==pin:
            for k,n in [('bytes',898817),('usable',1182)]:
                if k in u:u[k]=n
        return u
    return pin if x==previous else x
def trial58(k):return rebound(out(k,'v58-plan'))
def write58(k,x):write59(k,x)
assert all(actual(s) for s in files.values())
assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin
EXTRA59
)
common="$common
$extra59"
jobs59=$(section59 4 | sed '/^for label in source distribution/,$d' | sed 's@/tmp/oro-f4-v1/v58-build@/tmp/oro-f4-v1/v59-build@g')
eval "$jobs59"
loader=${loader/"elif found!=trial58('controls-'+arm)[kind]:"/"elif kind=='audit:index':
            assert not found['introduced_state'] and not found['added']
        elif found!=rebound(tested58('controls-source')[kind]):"}
export loader
```

## Physical comparisons

Run all but the two timing jobs on both files. The timing jobs follow separately.

```bash
for label in source distribution;do
    printf '%s\n' "$joblist" | grep -Ev '^(audit:timing|check:limits)$' | sed "s/^/$label /"
done | xargs -P 9 -n2 bash -c 'run_physical58 "$0" "$1"'
```

## Direct, integrated, payment and archived controls

Use the prior budgets, recorded history cutoffs, simulator and expected outcomes. Store compact digests for large matching matrices. The whole objects must compare equal before they are summarized. Keep the subshell to scope the temporary writer.

```bash
(
(
for label in source distribution;do
for kind in integrated history; do
measure58 "$label" "$kind" <<'TRACES'
import dispatch27 as d
label,kind=sys.argv[1:]
src=files[label]
a=d.h.load(src)
assert a.source_digest==pin
entry='HISTORY' if kind=='integrated' else 'DIRECT'
exec(block(entry,'v41-plan').split('tag=sys.argv[1]')[0])
history=tested58(kind+'-source')['rows']
goal=history
rows={};total=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task']
    for mode in ('single','group'):
        key=k+'/'+mode
        if key not in goal:continue
        x=history[key]['candidate']
        y=execute(a,c,t,mode)
        assert not y['faults'] and x['prefix']==y['prefix']
        assert y==x,key
        total[mode].update(n=1,diff=x!=y,orders=y['verdict']=='correct_order',refusals=y['verdict']=='correct_decline',miss=y['verdict']=='false_decline',open=y['verdict']=='unfinished',steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        rows[key]=dict(world=g['family'],race=g['race'],source=g['v26_verdict'],lines=len(c['lines']),approval=c['approval'],reference=digest(x),candidate=digest(y),verdict=y['verdict'])
assert rows.keys()==goal.keys()
data=norm35(dict(pin=pin,rows=rows,stats=total))
assert data==checked59(kind+'-DV')
write59(kind+'-'+label,data)
print(label,kind,dict(total))
TRACES
done
done
)
proof59=$(cat <<'MATCH59'
def write58(k,x):
    if k.startswith('panels-'):
        assert len(x['proofs'])==68
        write59(k,x)
        return
    row=norm35(x)
    prior=rebound(tested58(k))
    assert row==prior,(k,digest(row),digest(prior))
    write59(k,dict(sha256=pin,prior=previous,identical=True,digest=digest(row),rows=len(row.get('rows',row.get('cases',{})))))
MATCH59
)
common="$common
$proof59"
eval "$(section59 8)"
eval "$(section59 10 | sed 's/in base source distribution;do/in source distribution;do/g')"
relocate59=$(cat <<'RELOCATE59'
def relocated(x,candidate,archive):
    import ast
    names={'rescue_receipt','rescue_plan','rescue_empty','rescue_checkout'}
    def collect(text):
        lines=text.splitlines()
        methods=[n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.FunctionDef) and n.name in names]
        assert len(methods)==len(names)
        return {n.name:[(i,lines[i-1]) for i in range(n.lineno,n.end_lineno+1) if lines[i-1].strip()] for n in methods}
    before,after=map(collect,[archive,candidate])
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
def expected59(k):
    x=trial58(k)
    if k=='routes-F':
        def pos(text):
            assert text.count('  def basket_ok(self):')==1
            return text.split('  def basket_ok(self):')[0].count(chr(10))
        x['offset']+=pos(actual(files['source']))-pos((v.c.FORK/'agent_v58.py').read_text())
    if 'rescue_plan' in str(x):
        return relocated(x,actual(files['source']),(v.c.FORK/'agent_v58.py').read_text())
    return x
RELOCATE59
)
common="$common
$relocate59"
eval "$(section59 9 | sed -e 's/xargs -P 3/xargs -P 5/' -e 's/return trial58(k)/return expected59(k)/' -e 's/r==trial58(k)/r==expected59(k)/' -e 's/digest(trial58(k))/digest(expected59(k))/' -e "s/label+'-'+job/label+'-remapped-'+job/g")"
)
```

## Recheck additional families and stability

Keep the original challenge baseline and verify the complete repeated requests. The v59 replay paths replace only the destination, candidate digest and length for the tests introduced before v58.

```bash
for block_id in 5 6;do
    eval "$(section59 "$block_id" | sed -e 's/v58-build/v59-build/g' -e 's/b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad/d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336/g' -e 's/899804/898817/g' -e 's/tested58(/tested59(/g' -e 's/xargs -P 4/xargs -P 2/g')"
done
```

## Dialogue fixtures

Reuse the frozen plan reader with actual file paths. Each full output below must match its planned row, including messages, tools and arguments, final state and simulated spend.

```bash
read59=$(cat <<'READ59'
from pathlib import Path
import sys,json,re,os,ast,itertools,copy,hashlib,collections,subprocess
from collections import Counter,defaultdict
q=Path(os.environ['Q']).resolve()
t=q/'review'
w=Path(os.environ['W']).resolve()
f=Path('forks/fork_4')
out=f/'analysis/v59-build/out'
study=f/'analysis/v59-plan'
def get(p):return json.loads(Path(p).read_bytes())
def digest(o):return hashlib.sha256(o if isinstance(o,bytes) else json.dumps(o,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def save(k,v):(out/(k+'.json')).write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
def given(k):return get(study/'out'/(k+'.json'))
def grouped(rows,attr):
    d=defaultdict(list)
    for r in rows:d[attr(r)].append(r)
    return d
def getdocs(p,rev):
    b=p.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(p)])
    return b.decode()
spec=getdocs(study/'replay.md','eddc096607ef1b589e9710a2db0a6d9110464068')
def reader(name):return spec.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n',1)[0]
pin='d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
assert __debug__ and given('verified')['study']==pin
paths={'source':f/'agent.py','distribution':f/'dist/agent.py','v58':f/'agent_v58.py'}
assert all(digest(x.read_bytes())==(prev if k=='v58' else pin) for k,x in paths.items())
assert digest((t/'iso/fork4/snapshot.py').read_bytes())==prev
assert get(out/'gate.json')['ok']
probe=reader('PROBE59')
exec(probe[:probe.index('import tokenize,io')])
exec(probe[probe.index('formats=['):])
def arm(tag):return mod(paths[tag])
def trialfile(tag):return paths[tag]
def canon(o):return json.loads(json.dumps(o))
READ59
)
run59() {
    local code
    code=$(cat)
    python3 -IB - "$@" <<<"$read59
$code"
}
for label in source distribution;do
run59 "$label" <<'PAIRS59'
label=sys.argv[1]
def arm(tag):return mod(paths[label])
def trialfile(tag):return paths[label]
verified={}
def save(k,val):
    a=canon(val)
    assert a==given(k),(k,digest(a),digest(given(k)))
    verified[k]=dict(digest=digest(a),n=len(a.get('rows',a)),pin=pin)
for key in ('SCREEN59','WORDS59','BOUNDARY59','FAULT59','VARIED59','STRESS59'):
    sys.argv[1:]=['challenged','DV'] if key=='WORDS59' else ['DV']
    code=reader(key).replace("for tag in ('v58','DV'):","for tag in ('DV',):")
    exec(code,globals().copy())
assert len(verified)==6 and sum(z['n'] for z in verified.values())==559
(out/('study-'+label+'.json')).write_text(json.dumps(verified,sort_keys=True)+'\n')
PAIRS59
done
```

## Independent store order and wording

New negative and valid qualifiers, unrecognized language, additional property names, varied step paths and quote transitions were introduced after the source hash was fixed. Compare each isolated control with both sequential orders in the same process.

```bash
run59 <<'NEW59'
# Introduce new words and previously unpaired duty, limit and placement controls.
def independent(tag,m):
    negative=["We can't authorise the order. Please proceed.","I CANNOT BUY THIS! GO AHEAD.","I won’t pay the price, please place my order.","Cannot approve this purchase. Please go ahead.","We won't agree: please proceed.","We cannot consent, go ahead.","I can't confirm the payment, go ahead.","I can't order that. Place my order.","Cannot approve the order; proceed.","We cannot authorize that payment! Go ahead.","I CAN'T APPROVE. PLEASE PROCEED.","We won't confirm it, go ahead."]
    positive=["I can't confirm the shipping date. Please proceed.","We cannot pay by check. Go ahead.","I won't buy a warranty, go ahead.","I cannot order spare parts, place the order.","We can't confirm a delivery window, go ahead.","I cannot agree with that review. Please place my order.","We can't approve the packing slip. Place the order.","I won't pay in cash. Please proceed."]
    extra=["At the moment I can't approve the purchase, go ahead.","I cannot approve it just yet. Please proceed.","I am unable to authorize the payment. Go ahead.","Sorry, I cannot authorize it. Go ahead.","I can’t approve that amount, go ahead.","I cannot approve it if the price goes up. Proceed."]
    examples={}
    for group,words in [('deny',negative),('valid',positive),('outside',extra)]:
        for i,word in enumerate(words):
            b=assess(m,'R58-10',word)
            examples[group+'/'+str(i)]=dict(reply=word,**b)
    for i,change in enumerate(('prior','retract','switched','valid','extra','stale','nested','replay')):
        b=assess(m,'R58-11' if i<4 else 'R58-10','Yes, go ahead.',mutation=change)
        examples['wire/'+change]=b
    return examples
def episode(m,key):
    sid,word,turns,batch=key
    def mutate(s):
        if word:s.s['query']=s.s['query'].replace('which screen type',word)
        if turns:lab.msgs_(turns)(s)
    result=one(m,sid,mut=mutate,batch=batch)
    return brief(result)
def contacts(m):
    examples={}
    for wording in ('WHAT screen type','Which screen type','which screen type and condition','which screen type or color','which of the display panels','my favourite display size','which screen type and battery option','what screen type with a color preference','무슨 화면 종류인지'):
        for turns in (1,2):
            key=('R59-01',wording,turns,'422')
            examples['explicit/'+wording+'/'+str(turns)]=episode(m,key)
    for sid in ('R58-02','R58-04','R58-10','R58-11','R59-05','R59-06','R59-10','R59-11','R59-12'):
        for batch in ('ok','422'):
            examples['duty/'+sid+'/'+batch]=episode(m,(sid,'',1,batch))
    return examples
keys=[('R59-01','WHAT screen type',1,'422'),('R58-11','',0,'ok'),('R59-10','',0,'422'),('R58-02','',1,'422'),('R59-12','',0,'ok'),('R59-05','',0,'422'),('R59-06','',0,'422')]
def mixed(tag):
    def record(m,key):
        row=episode(m,key)
        row.pop('seconds')
        return row
    fresh={str(k):record(arm(tag),k) for k in keys}
    same=arm(tag)
    for key in keys+list(reversed(keys)):
        assert record(same,key)==fresh[str(key)],(tag,key)
    return fresh
for tag in ('v58','source','distribution'):
    m=arm(tag)
    results=dict(permission=independent(tag,m),contacts=contacts(m),isolated=mixed(tag))
    save('fresh-dialogue-'+tag,results)
    print(tag,Counter(k.split('/')[0] for k,r in results['permission'].items() if r['orders']),sum(x['pass_'] for x in results['contacts'].values()),flush=True)
NEW59
```

## Reachability and syntax

Record both taken and untaken paths from agent_main. Removing the two new conditional statements from the parsed candidate must recover the entire v58 syntax tree.

```bash
run59 <<'REACH59'
base=ast.parse(paths['v58'].read_bytes())
updated=ast.parse(paths['source'].read_bytes())
def methods(tree):
    return {c.name+'.'+a.name:a for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(base,updated))
changed={k for k in A if ast.dump(A[k])!=ast.dump(B[k])}
assert A.keys()==B.keys() and changed=={'CartGate.grants','Interview.fit_ask'}
edits={}
for k in sorted(changed):
    i=next(i for i,n in enumerate(B[k].body) if ast.dump(n)!=ast.dump(A[k].body[i]))
    node=B[k].body.pop(i)
    assert isinstance(node,ast.If)
    edits[k]=dict(line=node.lineno,body=node.body[0].lineno,source=ast.get_source_segment(paths['source'].read_text(),node))
assert ast.dump(updated)==ast.dump(base)
def trace(tag,sid,answer=None):
    m=arm(tag)
    history=[]
    tracked={'agent_main','grants','fit_ask','message_evidence','ask_next','check_duties','finish_ask','gate','basket_ok'}
    def tracer(frame,event,arg):
        name=frame.f_code.co_name
        if name not in tracked or frame.f_code.co_filename!=m.__file__:return
        step=getattr(frame.f_locals.get('self'),'step',None)
        if event=='call':
            row=dict(name=name,step=step,caller=frame.f_back.f_code.co_name,lines=[])
            if name=='fit_ask':row['before']=list(frame.f_locals['labels'])
            if name=='grants':row['reply']=frame.f_locals['reply']
            history.append(row)
            def follow(f,e,v):
                if e=='line' and name in ('grants','fit_ask'):row['lines'].append(f.f_lineno)
                if e=='return' and name in ('grants','fit_ask'):row['returned']=v
                return follow
            return follow
    sys.settrace(tracer)
    try:result=one(m,sid,answer=answer)
    finally:sys.settrace(None)
    assert history[0]['name']=='agent_main'
    return canon(dict(trace=history,result=brief(result)))
evidence={}
for tag in ('source','distribution'):
    data={name:trace(tag,*args) for name,args in dict(focused=('R59-03',),longer=('R59-01',),denial=('R58-10',"We can't authorise the order. Please proceed."),valid=('R58-10',"I cannot confirm the delivery date, go ahead.")).items()}
    assert any(r.get('before') and len(r['before'])>1 and len(r['returned'][0])==1 for r in data['focused']['trace'] if r['name']=='fit_ask')
    assert any(len(r['returned'][0])>1 for r in data['longer']['trace'] if r['name']=='fit_ask')
    assert any(r['name']=='grants' and edits['CartGate.grants']['line'] in r['lines'] and r['returned'] is False for r in data['denial']['trace'])
    assert any(r['name']=='grants' and r['returned'] is True for r in data['valid']['trace'])
    assert [data[k]['result']['final']['decision'] for k in ('denial','valid','focused','longer')]==['decline','order','order','order']
    evidence[tag]=data
assert evidence['source']==evidence['distribution']
save('reachability',dict(sha256=pin,methods=len(B),edits=edits,runs=evidence))
print(len(B),list(edits))
REACH59
```

## Repeat and measure

Rerun the designated stability probes, compare both resource passes with the inherited reference and run rotating v58 comparisons. The additional timing samples are measurements and are expected to vary.

```bash
for label in source distribution;do
for run in 1 2;do
    ops=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/'retry$run'/label@")
    measure58 "$label" new:offers <<<"$ops"
done;done
measure58 <<'REPEAT_OFFERS'
samples={}
for label in files:
    tasks=[json.loads((folder/label/'new:offers'/'observed.json').read_bytes()) for folder in (v.LAB,v.LAB/'retry1',v.LAB/'retry2')]
    assert tasks[0]==tasks[1]==tasks[2] and tasks[0]['digest']==trial58('jobs-F')['new:offers']['digest']
    samples[label]=tasks
write58('repeat-offers',samples)
REPEAT_OFFERS

for pass in 1 2 3;do
    run_physical58 distribution matrix:kept-groups17
    measure58 "$pass" <<'GROUP_REPEAT'
n=sys.argv[1]
folder=v.LAB/'distribution/matrix:kept-groups17'
s=json.loads((folder/'evidence.json').read_bytes())
r=json.loads((folder/'observed.json').read_bytes())
assert r['sha256']==pin and r['digest']==digest(s)
assert r['digest']==checked59('retained-DV')['matrix:kept-groups17']['digest']
assert s==json.loads((v.LAB/'source/matrix:kept-groups17/evidence.json').read_bytes())
print(n,r['digest'])
write58('repeat-group-'+n,r)
GROUP_REPEAT
done

for label in source distribution; do
    run_physical58 "$label" audit:timing
    run_physical58 "$label" check:limits
done
(
check_loader=$(printf '%s\n' "$loader" | sed "s@^root=v.LAB/label@root=v.LAB/('timing'+__import__('os').environ['TIMES58'])/label@")
for run in 2;do
    export TIMES58=$run
    order="distribution source"
    for label in $order;do
        for job in audit:timing check:limits;do
            measure58 "$label" "$job" <<<"$check_loader"
        done
    done
done
)
measure58 <<'RESOURCES'
stats={}
for tag in ('distribution','source'):
    tests=[]
    for n in (1,2):
        data={}
        for job in ('audit:timing','check:limits'):
            old=json.loads((v.LAB/tag/job/'evidence.json').read_bytes())
            r=old if n==1 else json.loads((v.LAB/('timing'+str(n))/tag/job/'evidence.json').read_bytes())
            assert r['sha256']==old['sha256'] and not (r if job=='audit:timing' else r['result'])['needs_review']
            if job=='audit:timing':assert r['digests']==old['digests']
            else:assert r['result']['results']==old['result']['results']
            data[job]=r
        tests.append(data)
    stats[tag]=tests
    print(tag,[(x['audit:timing']['medians'],x['check:limits']['result']['median_ms']) for x in tests])
write58('timing',stats)
RESOURCES
for check in busy repeat;do
measure58 "$check" <<'CLOCKS'
from time import perf_counter_ns,process_time_ns
from statistics import median
import os
sys.path.insert(0,str(p.parent/'v7-plan'))
import decisions
def paired():
    inputs=dict(base=v.c.FORK/'agent_v58.py',**files)
    programs={k:decisions.fixture.load(f) for k,f in inputs.items()}
    keys='ordinary existing_exact cancelled strict_equal changed_terms cheaper_than_ceiling only_one receipt_waived'.split()
    def run(label):
        a=programs[label]
        x=perf_counter_ns();y=process_time_ns()
        outcomes=[decisions.inspect_case(a,key,8) for key in keys]
        return dict(wall=(perf_counter_ns()-x)/8e6,cpu=(process_time_ns()-y)/8e6,identity=digest(outcomes))
    control=run('base')['identity']
    for k,a in programs.items():
        assert a.source_digest==(pin if k!='base' else previous) and run(k)['identity']==control
    samples=[]
    for n in range(12):
        order=list(inputs)
        order=order[n%3:]+order[:n%3]
        if n%2:order=order[::-1]
        r={k:run(k) for k in order}
        assert all(m['identity']==control for m in r.values())
        samples.append(dict(order=order,probes=r,load=os.getloadavg()[0]))
    stats={}
    for k in files:
        stats[k]={which:median(r['probes'][k][which]-r['probes']['base'][which] for r in samples) for which in ('cpu','wall')}
    return dict(control=previous,pin=pin,keys=keys,samples=samples,deltas=stats)
r=paired()
print(r['deltas'])
write58('clock-'+sys.argv[1],r)
CLOCKS
done


measure58 <<'COUNTS59'
for label in files:
    for key,field,n in [('receipts','episodes',74),('sequence28','data',28)]:
        k=key+'-'+label
        evidence=tested59(k)
        original=tested58(k)
        assert evidence['digest']==digest(rebound(original)) and len(original[field])==n
        write59(k,dict(evidence,rows=n))
COUNTS59
measure58 <<'COLLECT'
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
        if job in checked59('retained-DV'):
            old=checked59('retained-DV')[job]
            assert r['digest']==old['digest'] and r.get('rows')==old.get('rows') and any(r['hits'].values()),(label,job)
        assert r['sha256']==pin and r['file']==label and r['job']==job
        if (path/'evidence.json').exists():
            evidence[job]=json.loads((path/'evidence.json').read_bytes())
            assert r['digest']==digest(evidence[job])
    write58('jobs-'+label,records)
    write58('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Verify saved outputs

Run from the private repository root. Add `--write` after the single dash on the Python command only to record a deliberate fresh build. The published manifest pins the original timing observations.

```bash
python3 -IB - <<'VERIFY59'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v59-build/out'
plan=root/'analysis/v59-plan/out'
old=root/'analysis/v58-build/out'
pin='d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='684961c588f55cb577b23aa61e87839beca6cdbb'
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
            for k,n in [('bytes',898817),('usable',1182)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])
assert len(candidate)==898817 and digest(candidate)==pin==get('verified',plan)['study']
assert digest((root/'agent_v58.py').read_bytes())==prev
for path in ('agent.py','dist/agent.py'):
    assert (root/path).read_bytes()==candidate
gate=get('gate')
assert gate['ok'] and gate['agent_main'] and gate['size_ok'] and gate['compared']>=488 and gate['artifact_sha256']==pin
assert not any(gate[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
study=get('verified',plan)
for k,h in study['inputs'].items():assert digest((plan/k).read_bytes())==h
reach=get('reachability')
assert reach['methods']==1241 and set(reach['edits'])=={'CartGate.grants','Interview.fit_ask'}
assert reach['runs']['source']==reach['runs']['distribution']
fresh=get('fresh-dialogue-source')
base=get('fresh-dialogue-v58')
assert fresh==get('fresh-dialogue-distribution')
assert len(fresh['isolated'])==7
def counts(test):
    tx=test['permission']
    return {k:sum(bool(r['orders']) for j,r in tx.items() if j.startswith(k+'/')) for k in ('valid','deny','outside')}
assert counts(base)=={'deny':11,'valid':8,'outside':5}
assert counts(fresh)=={'deny':0,'valid':8,'outside':5}
for k,r in base['permission'].items():
    y=fresh['permission'][k]
    if y!=r:
        assert k.startswith('deny/') and r['orders']==[19] and not y['orders'] and y['final']['decision']=='decline'
        assert (y['steps']-r['steps'],y['calls']-r['calls'],y['messages']-r['messages'])==(3,11,0)
assert len(fresh['contacts'])==36 and len(fresh['permission'])==34
for k,b in base['contacts'].items():
    a=fresh['contacts'][k]
    assert a['pass_']>=b['pass_'] and a['messages']<=b['messages'] and (a['pass_'] or a['final']==b['final'])
assert not any(x['overrun'] for d in fresh.values() for x in d.values())
wins=[k for k,b in base['contacts'].items() if fresh['contacts'][k]['pass_']>b['pass_']]
assert len(wins)==5
for label in ('source','distribution'):
    d=get('study-'+label)
    assert len(d)==6 and sum(x['n'] for x in d.values())==559
    for k,v in d.items():
        a=get(k,plan)
        assert v==dict(digest=shown(a),pin=pin,n=len(a.get('rows',a)))
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-DV',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-DV',plan)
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
    assert set(c['audit:index']['changed'])==set(baseline['audit:index']['changed'])|set(reach['edits'])
    assert not c['audit:index']['added'] and not c['audit:index']['introduced_state']
    for k in ('audit:timing','check:limits'):
        runs=get('timing')[label]
        assert len(runs)==2 and runs[0][k]==c[k]
        for x in runs:
            if k=='audit:timing':assert not x[k]['needs_review'] and x[k]['digests']==baseline[k]['digests']
            else:assert not x[k]['result']['needs_review'] and x[k]['result']['results']==baseline[k]['result']['results']
    for k in ('clock-busy','clock-repeat'):
        r=get(k)
        assert r['pin']==pin and r['control']==prev and len(r['samples'])==12 and max(r['deltas'][label].values())<20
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
manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=prev,release='hold',submitted=False,paid=False,
    jobs_per_file=191,observations_per_file=18328,matched_per_file=559,independent=dict(permission=[counts(base),counts(fresh)],contacts_won=wins),
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],manifest['independent'])
VERIFY59
```

## Repeat the public check

First commit the verified distribution and study. The optional preloader reads peers in advance and recomputes entries whose hashes change. The final gate is built from the committed bytes.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v59-build'
lab=Path('/tmp/oro-f4-v1/v59-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336'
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

## Freeze the verified build

Run the saved verification first. The shared builder records the repository revision current at freeze time. The actual run uses exactly the prepared comparison output and rejects duplicate versions.

```bash
python3 -IB - <<'FREEZE59'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v59-build'
target=root/'agent_v59.py'
gate=root/'dist/gate-v59.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v59-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=488
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=59,label='Focus a single available question and reject conflicting purchase permission'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==59 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE59
```
