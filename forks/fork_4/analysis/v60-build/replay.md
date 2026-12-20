# Reproduce fork_4 v60

Use the private ORO Git root, one Bash session in the sequence shown. To check a saved build, run just the saved-evidence check. Rebuilding requires an isolated copy at the [plan](../../update-plan-agent-v60-2026-12-20.md) revision, the prior historical stores and the [pinned review fixtures](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines) plus unused v60 scratch space. The installation and freeze blocks modify files. The process uses no hosted model or live order. The initial peer fingerprints and the second check are computed separately. Either can use the builder’s preload mode before entering its corresponding committed revision.

The inherited programs deliberately retain historical names. Functions named tested59 and write59 in the historical shell refer to the current v60 outputs after the adapter is installed. The baseline comparisons inside the historical suite retain the v57 and v58 archives. This version also compares directly against v59 and its selected PT trial.

## Verify the plan and install PT

Recompute the selected copy from the approved constructor and check its byte limit before installation. Commit only the changed source. The build used `c2ad204fb9f4805a20635776e743220470338200`.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Y=$L/v60-plan
X=$L/v60-build
E=/tmp/oro-f4-v1/v60-build
mkdir -p "$E" "$X/out"
python3 -IB - <<'INSTALL60'
import re,sys,hashlib,json,subprocess
from pathlib import Path
f=Path('forks/fork_4')
p=f/'analysis/v60-plan'
b=p/'replay.md'
plan='17f7e66054e4c0a1f8742130e6d5e5b218679cf1'
docs=b.read_bytes()
assert docs==subprocess.check_output(['git','show',plan+':'+str(b)])
code=docs.decode().split("<<'VERIFY60'\n",1)[1].split('\nVERIFY60\n',1)[0]
exec(code)
c=ns['change']('PT')
payload=c.encode()
assert len(payload)==898951<900000 and hashlib.sha256(payload).hexdigest()==candidate['sha256']
assert read('origin-PT')['static_checks_pass'] and read('scan-PT')['ok']
assert not (f/'agent_v60.py').exists() and (f/'agent.py').read_bytes()==(f/'agent_v59.py').read_bytes()
(f/'agent.py').write_bytes(payload)
INSTALL60
```

## Check the committed build

Generate the distribution and perform the standard comparison. The team checks use the actual paths and run after measuring the byte count on each. A peer can change between the two runs. Keep the two reports.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v60-build'
lab=Path('/tmp/oro-f4-v1/v60-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8'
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
for label in source distribution; do
    path=$F/agent.py
    if [ "$label" = distribution ]; then path=$F/dist/agent.py; fi
    test "$(wc -c < "$path")" = 898951
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$X/out/origin-$label.json"
done
```

## Pin the historical readers

The adapter loads only named blocks of the committed v59 build and switches the artifact identity, result directory and planning references. Command scheduling is separate from the comparison. Extra cases, history and the current cases can run independently.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v60-build
Y=$L/v60-plan
E=/tmp/oro-f4-v1/v60-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v60-plan
export Q W U E FREEZE59=c6a956ed704ace1adfb85dac81f6ab272b1c11d2
mkdir -p "$E" "$X/out"
section60() {
    python3 -IB - "forks/fork_4/analysis/v59-build/replay.md" "$1" <<'SECTION60'
import re,sys,pathlib,subprocess
path=pathlib.Path(sys.argv[1])
s=path.read_bytes()
assert s==subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(path)])
n=int(sys.argv[2])
part=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[n]
assert n in (2,3,4,5,9)
part=part.replace("v59-build","v60-build").replace("898817","898951").replace("'usable',1182","'usable',1048").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8')
if n==2:
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return out(k.replace('-DV','-PT'),'v60-plan')")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""assert checked59('scan-PT')['ok'] and checked59('scan-PT')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v59.py'").replace("pin if k!='base' else previous","pin if k!='base' else 'd1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336'").replace('return dict(control=previous,','return dict(control="d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336",')
print(part)
SECTION60
}
eval "$(section60 2)"
```

## Replay the retained jobs

Run both physical files in their own interpreters. Timing follows separately.

```bash
eval "$(section60 3 | sed 's/xargs -P 9/xargs -P 6/')"
```

## Historical matrices and controls

Run the direct and integrated histories, earlier adversarial tests, payments and archived request traces. Execute the 68 prior experiments and the stability and shape additions separately.

```bash
eval "$(section60 4 | sed '/^relocate59=/,$d')"$'\n)'
eval "$(section60 4 | sed -e '2,/^proof59=/ { /^proof59=/!d; }' -e '/^eval .*section59 8/d' -e '/^eval .*section59 10/d' -e 's/xargs -P 5/xargs -P 3/')"
eval "$(section60 5)"
```

## Read the dialogue simulations

The frozen v59 reader is evaluated with the new source hashes. The simulations load each physical file explicitly. They retain the same shopper and the same grading rules.

```bash
program60=$(cat <<'LIB60'
from pathlib import Path
import os,json,re,subprocess,sys
f=Path('forks/fork_4')
handoff=f/'analysis/v59-build/replay.md'
assert handoff.read_bytes()==subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(handoff)])
raw=handoff.read_text().split("<<'READ59'\n")[1].split('\nREAD59\n')[0]
expected='004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8'
exec(raw.replace("prev if k=='v58' else pin","prev if k=='v58' else expected"))
built=out
out=f/'analysis/v60-build/out'
plan60=f/'analysis/v60-plan'
pinned=getdocs(plan60/'replay.md','17f7e66054e4c0a1f8742130e6d5e5b218679cf1')
def read60(name):return pinned.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def read59(name):return handoff.read_text().split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def prior60(k):return get(plan60/'out'/(k+'.json'))
paths['v59']=f/'agent_v59.py'
assert digest(paths['v59'].read_bytes())==pin
pin=expected
for key in ('source','distribution'):
    assert digest(paths[key].read_bytes())==pin
    e=get(out/('origin-'+key+'.json'))
    assert e['sha256']==pin and e['static_checks_pass'] and not e['team']['unique_unexplained_matches']
assert prior60('verified')['candidate']==dict(sha256=pin,bytes=898951)
def variant(tag):return paths[tag]
def build_info(tag):
    data=variant(tag).read_bytes()
    return dict(sha256=digest(data),bytes=len(data))
def engine(tag):return mod(variant(tag))
def configured(tag):return dict(globals(),arm=lambda _:engine(tag),trialfile=lambda _:variant(tag))
LIB60
)
simulation60() {
    local program
    program=$(cat)
    python3 -IB - "$@" <<<"$program60
$program"
}
```

## Reproduce the selected comparisons

Verify every record before retaining its digest. Changed arguments, contact history or resource usage invalidate the comparison.

```bash
match60=$(cat <<'MATCH60'
label,section=sys.argv[1:]
def capture(name,r):
    assert name.endswith('-'+label)
    k=name.removesuffix('-'+label)
    prior=prior60(k+'-PT')
    a=canon(r)
    assert a==prior,(label,k,digest(a),digest(prior))
    def n(a):
        if 'panels' in a:return sum(len(x.get('rows',x)) for x in a['panels'].values())
        if 'contacts' in a:return len(a['contacts'])+len(a['isolated'])
        return len(a.get('rows',a))
    proofs[k]=dict(digest=digest(a),n=n(a),artifact=build_info(label))
proofs={}
for block in section.split(','):
    sys.argv[1:]=[label]
    exec(read60(block),dict(globals(),save=capture))
assert proofs
save('matches-'+label+'-'+section.split(',')[0],proofs)
print(label,section,sorted(proofs),flush=True)
MATCH60
)
export program60 match60
export -f simulation60
for label in source distribution; do
    for group in STORES60 PERMISSION60 DUTIES60,CONTEXT60,REPRICE60,STATE60; do echo "$label $group"; done
done | xargs -P 4 -n2 bash -c 'simulation60 "$0" "$1" <<<"$match60"'
```

## Trace the edit and run independent cases

Exercise the predicate and surrounding call paths. Fresh wording, contact, step, transport and placement cases are defined after fixing the source. Keep earlier scenario graders even on changed inputs.

```bash
simulation60 <<'REACH59'
base=ast.parse(paths['v59'].read_bytes())
updated=ast.parse(paths['source'].read_bytes())
def methods(tree):
    return {c.name+'.'+a.name:a for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(base,updated))
changed={k for k in A if ast.dump(A[k])!=ast.dump(B[k])}
assert A.keys()==B.keys() and changed=={'CartGate.grants'}
edits={}
for k in sorted(changed):
    i=next(i for i,n in enumerate(B[k].body) if ast.dump(n)!=ast.dump(A[k].body[i]))
    node=B[k].body[i]
    B[k].body[i]=A[k].body[i]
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
    data={name:trace(tag,*args) for name,args in dict(focused=('R59-03',),longer=('R59-01',),denial=('R58-10',"Sorry, we are unable to confirm this amount right now. Please proceed."),valid=('R58-10',"Sorry, I cannot confirm the delivery date, go ahead.")).items()}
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
simulation60 <<'NEW60'
replies={
'negative':["Sorry we won't approve this payment, please place the order.","At the moment I just can't authorize that order. Proceed.","I am unable to confirm this transaction right now, go ahead.","We cannot agree to it just yet, please proceed.","I just won't approve my order! Go ahead.","Sorry, we are unable to confirm this amount right now. Please proceed.","I cannot authorise the transaction. Place my order.","We just can’t agree to this. Please go ahead."],
'keep':["Sorry, I cannot confirm the delivery date, go ahead.","I cannot confirm this amount of stock, proceed.","We won't pay by bank transfer. Go ahead.","I can't approve additional quantities. Please proceed.","Sorry, I am unable to choose a courier. Go ahead.","I just can't confirm that model number. Go ahead."],
'unsupported':["Unfortunately, I cannot approve this payment. Go ahead.","I am not authorizing this transaction. Please proceed.","Sorry, I can't approve the purchase yet. Proceed.","We are unable to approve this order today. Go ahead.","Please note that I cannot authorize it. Please proceed.","결제를 승인할 수 없습니다. Please proceed.","I can't approve the quoted amount. Go ahead.","I cannot agree to the payment. Go ahead."],
'clarify':["My answer is no, do not place the order.","Yes, please place the order.","I can approve it if the seller changes. Go ahead.","Yes, go ahead.","I cannot approve it. Do not order anything."]}
def run(m,which,word,limit,turns,batch):
    def edit(s):
        lab.appr_(word)(s)
        lab.steps_(limit)(s)
        lab.msgs_(turns)(s)
    result=one(m,which,mut=edit,batch=batch)
    info=brief(result)
    info.update(reply=word,orders=[r['step'] for r in result[0]['log'] if r['tool']=='buy_item'],actions=[[r['tool'],r['args']] for r in result[0]['log']])
    return info
def exercise(tag):
    m=engine(tag)
    book={}
    for group,words in replies.items():
        for i,word in enumerate(words):
            book[group+'/'+str(i)]=run(m,'R58-10',word,30,4,'ok' if i%2 else '422')
    for s,limit,n,mode in itertools.product(('R58-10','R58-11'),(18,21,30),(0,1,2,4),('negative','keep')):
        key='/'.join(('room',s,str(limit),str(n),mode))
        book[key]=run(m,s,replies[mode][0],limit,n,'422' if n<2 else 'ok')
    for n,key in enumerate(('R58-02','R58-09','R59-01','R59-03','R59-06','R59-09','R59-10','R59-11','R59-12')):
        def altered(s):
            if key=='R59-01':
                s.s['query']=s.s['query'].replace('which screen type','which screen type and battery capacity')
        book['other/'+key]=brief(one(m,key,mut=altered,batch='ok' if n%2 else '422'))
    return book
for tag in ('v59','source','distribution'):
    book=exercise(tag)
    save('new-'+tag,book)
    print(tag,len(book),Counter(k.split('/')[0] for k,r in book.items() if r.get('orders')),flush=True)
NEW60
```

## Repeat, time and collect

Run the extra stability probes and two timing rounds. Recheck the archived counts and collect all 191 jobs on both files.

```bash
eval "$(section60 9 | sed '/^measure58 .*COUNTS59/,$d')"
eval "$(section60 9 | sed -n '/^measure58 .*COUNTS59/,$p')"
```

## Check the saved results

Run this read-only check on the verified tree. To create a manifest on a new reproduction only, put `--write` after the single dash. Measured timing values are pinned per build.

```bash
python3 -IB - <<'VERIFYBUILD60'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v60-build/out'
plan=root/'analysis/v60-plan/out'
z59=root/'analysis/v59-build/out'
control='d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336'
old=root/'analysis/v58-build/out'
pin='004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='c2ad204fb9f4805a20635776e743220470338200'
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
            for k,n in [('bytes',898951),('usable',1048)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])
assert len(candidate)==898951 and digest(candidate)==pin==get('verified',plan)['candidate']['sha256']
assert digest((root/'agent_v59.py').read_bytes())==control==get('verified',z59)['identity']['sha256']
assert digest((root/'agent_v58.py').read_bytes())==prev
for path in ('agent.py','dist/agent.py'):assert (root/path).read_bytes()==candidate
assert subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(root/'agent_v59.py')])==(root/'agent_v59.py').read_bytes()
for folder,field in [(plan,'inputs'),(z59,'evidence')]:
    for k,h in get('verified',folder)[field].items():assert digest((folder/k).read_bytes())==h
gate=get('gate')
assert gate['ok'] and gate['agent_main'] and gate['size_ok'] and gate['similarity_ok'] and gate['compared']>=489
assert gate['artifact_sha256']==pin and gate['artifact_bytes']==len(candidate)
assert not any(gate[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
reach=get('reachability')
assert reach['methods']==1241 and set(reach['edits'])=={'CartGate.grants'}
assert reach['edits']['CartGate.grants']['line']==9684 and reach['runs']['source']==reach['runs']['distribution']
for tag,r in reach['runs'].items():
    assert all(x['trace'][0]['name']=='agent_main' for x in r.values())
    for k,want in [('denial',False),('valid',True)]:
        assert any(t['name']=='grants' and 9684 in t['lines'] and t['returned'] is want for t in r[k]['trace'])
base=get('new-v59')
fresh=get('new-source')
assert fresh==get('new-distribution') and len(base)==len(fresh)==84
impact={}
for k,b in base.items():
    a=fresh[k]
    if a==b:continue
    assert k.startswith('negative/') or k.endswith('/negative'),k
    assert not a['orders'] and not a['overrun'] and a['messages']<=b['messages'],k
    impact[k]=dict(before=b['orders'],after=a['orders'],steps=a['steps']-b['steps'],calls=a['calls']-b['calls'],messages=a['messages']-b['messages'],result=[b['final'],a['final']])
assert all(not r['orders'] for k,r in fresh.items() if k.startswith('negative/'))
assert len(impact)==26 and all(x['before'] and not x['after'] and x['messages']==0 for x in impact.values())
assert max(x['calls'] for x in impact.values())==13 and max(x['steps'] for x in impact.values())==3
assert [sum(r['pass_'] for r in data.values()) for data in (base,fresh)]==[40,26]
assert [sum(bool(r['orders']) for k,r in data.items() if k.startswith('unsupported/')) for data in (base,fresh)]==[7,7]
assert all(a['final']['decision']=='decline' and a['errors']==base[k]['errors'] for k,a in fresh.items() if k in impact)
cost=get('cost-path-source')
assert cost==get('cost-path-distribution') and len(cost)==5
for label in ('source','distribution','v59'):
    for k,item in get('cost-path-'+label).items():
        assert all(get('new-'+label)[k][field]==x for field,x in item['result'].items())
from collections import Counter
for k,n,retry in [('negative/0',9,1),('room/R58-11/21/1/negative',11,3)]:
    sample=cost[k]
    at=next(x['step'] for x in sample['events'] if x['name']=='grants')
    assert Counter(j for i,j in sample['models'] if i>=at)=={'GATE':2,'LOOP':n}
    extra=[x for x in sample['events'] if x['name']=='work'][1]
    assert extra['end']-extra['start']==retry
    assert [op for i,_,args,op in sample['transmissions'] if i>at]==['cart_set','cart_set','overview','decline']
sizes=dict(matrix=207,faults=24,stress=178,reading=40,interleaved=43,permission=180,duties=120,review=24,repriced=16,state=56)
assert sum(sizes.values())==888
for label in ('source','distribution'):
    g=get('origin-'+label)
    assert g['bytes']==len(candidate) and g['sha256']==pin and g['static_checks_pass'] and not g['team']['unique_unexplained_matches']
    d={}
    for section in ('STORES60','PERMISSION60','DUTIES60'):
        sub=get('matches-'+label+'-'+section)
        assert not d.keys()&sub.keys()
        d.update(sub)
    assert set(d)==set(sizes)
    for k,r in d.items():
        assert r==dict(digest=shown(get(k+'-PT',plan)),n=sizes[k],artifact=dict(sha256=pin,bytes=len(candidate))),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-PT',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-PT',plan)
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
    assert set(c['audit:index']['changed'])==set(get('controls-source',z59)['audit:index']['changed'])
    assert not c['audit:index']['added'] and not c['audit:index']['introduced_state']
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
manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=control,release='hold',submitted=False,paid=False,
    jobs_per_file=191,observations_per_file=18328,matched_per_file=888,independent=impact,
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],len(manifest['independent']))
VERIFYBUILD60
```

## Second comparison and archive

First commit the verified build and distribution, then run the independent peer comparison and freeze once. The shared builder records the head revision when writing the archive.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v60-build'
lab=Path('/tmp/oro-f4-v1/v60-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8'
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
python3 -IB - <<'FREEZE60'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v60-build'
target=root/'agent_v60.py'
gate=root/'dist/gate-v60.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v60-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=489
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=60,label='Withhold orders when a qualified purchase refusal conflicts with a later action'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==60 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE60
```
