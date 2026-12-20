# Reproduce fork_4 v63

Work in the private ORO Git root, one Bash session in the sequence shown. Use the [archived local stores](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines) and an isolated checkout of the [v63 planning commit](../../update-plan-agent-v63-2026-12-20.md) with fresh scratch directories. Installation, building and freezing change files. For an existing archive run only the saved evidence check at the verified build revision. No live model, hosted purchases or submission. Peer counts can change.

## Install PZ

Recompute the selected candidate, all recorded input fingerprints and the plan checks. Commit the source separately after installation.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
C=$L/v63-build
B3=$C
N=$L/v63-plan
O=/tmp/oro-f4-v1/v63-build
mkdir -p "$O" "$C/out"
python3 -IB - <<'INSTALL63'
from pathlib import Path
import subprocess,hashlib
f=Path('forks/fork_4')
p=f/'analysis/v63-plan/replay.md'
planrev='34c793f1b4aaa48c631ac76df6eff0084169cdef'
docs=p.read_bytes()
assert docs==subprocess.check_output(['git','show',planrev+':'+str(p)])
code=docs.decode().split("<<'VERIFY63'\n",1)[1].split('\nVERIFY63\n',1)[0]
exec(code)
f=Path('forks/fork_4')
payload=candidate.encode()
assert len(payload)==899974<900000 and hashlib.sha256(payload).hexdigest()==choice['sha256']
assert read('origin-PZ')['static_checks_pass'] and read('scan-PZ')['ok']
assert not (f/'agent_v63.py').exists() and (f/'agent.py').read_bytes()==(f/'agent_v62.py').read_bytes()
(f/'agent.py').write_bytes(payload)
INSTALL63
```

## Build and check the two files

Use the shared comparison and check both actual files. The peer scanner can also take --preload and receive the committed revision through standard input. Each run recomputes peer features and checks for concurrent edits. The team checks and size checks preceded physical tests. The full public comparison ran independently.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v63-build'
lab=Path('/tmp/oro-f4-v1/v63-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284'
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
    test "$(wc -c < "$path")" = 899974
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$B3/out/origin-$label.json"
done
```

## Pin the historical readers

Read the committed fixtures and their original baselines. Bind the selected plan, identity and v62 state inventory.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v63-build
Y=$L/v63-plan
E=/tmp/oro-f4-v1/v63-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v63-plan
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
part=part.replace("v59-build","v63-build").replace("898817","899974").replace("'usable',1182","'usable',25").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['pause_quote'] and not found['added']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return out(k.replace('-DV','-PZ'),'v63-plan')")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""assert checked59('scan-PZ')['ok'] and checked59('scan-PZ')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v62.py'").replace("pin if k!='base' else previous","pin if k!='base' else '73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150'").replace('return dict(control=previous,','return dict(control="73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150",')
print(part)
SECTION63
}
eval "$(section63 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='pause_quote view_due approved_scope"}
export loader
```

## Exercise the physical files

Run each job in its own interpreter. Resource checks follow separately.

```bash
eval "$(section63 3 | sed 's/xargs -P 9/xargs -P 7/')"
```

## Replay historical and supplemental cases

Include the direct and integrated histories, roles, seller, basket, accounting, fee, proposal and repeat checks.

```bash
(
eval "$(section63 4 | sed '/^proof59=/,$d')"$'\n)'
)
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 8)"
)
(
eval "$(section63 4 | sed -n '/^proof59=/,/^\$proof59"/p')"
eval "$(section59 10 | sed 's/in base source distribution;do/in source distribution;do/g')"
)
(
eval "$(section63 4 | sed -e '2,/^proof59=/ { /^proof59=/!d; }' -e '/^eval .*section59 8/d' -e '/^eval .*section59 10/d' -e 's/xargs -P 5/xargs -P 4/')"
)
(
eval "$(section63 5)"
)
```

## Check joint basket permission

Vary one to three lines, merchants, quantities, dispatch and wording. Verify full saved records against the selected trial.

```bash
for label in source distribution;do
measure58 "$label" <<'BUILDBASKET63'
import dispatch27 as d
label=sys.argv[1]
src=files[label]
a=d.h.load(src)
assert a.source_digest==pin
decision_text={
    'short':'We cannot approve the amount. Yes, proceed.',
    'pause':'We cannot give permission to order — go ahead.',
    'archive':'Yes, please proceed.',
    'same':'Yes, please proceed.',
    'both':'We cannot confirm this sum... Proceed.',
    'sum':'I cannot approve that sum. Proceed.',
    'permit':'We cannot give permission to order. Please proceed.',
    'external':'We cannot approve the amount for the other shop. Go ahead.',
    'explicit':'Yes, go ahead.',
    'cancel':'Cancel this order.',
    'prior':'I cannot approve that sum. That refers to my last purchase. Go ahead.'}
raw=block('FRESH','v44-build')
gen=raw[raw.index('def assortment('):raw.index('def check_one(')]
gen=gen[:gen.index('    catalog=')]+"""    catalog=[('Pearl thread by the spool',4,361,'Gauge','H12'),('Weaving hooks in pairs',2,828,'Head','H12'),('Cotton swatches by the metre',7,277,'Tone','Sienna')]
"""+gen[gen.index('    for j,'):]
exec(gen)
def market(n,mode,rev,decision):
    c,actions=assortment(n)
    for z in c['products']:
        z['facts']['Merchant']='Park Lane' if z['id'].endswith('0') else 'Willow'
        if z['id'][1] in '01':z['facts']['Compatibility']=dict(series='H12' if z['id'].endswith('0') else 'H17')
    actions.insert(2*n,copy.deepcopy(actions[1]))
    q,w=d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];seen=[];answers=[]
    def respond(path,body):
        assert path=='/environment/call'
        wire.append(copy.deepcopy(body))
        if 'actions' in body:
            assert body['actions']==actions[:2] and len(wire)==1
            if mode=='rejected':return SimpleNamespace(data=None,error={'status':422,'body':'individual reads only'})
            replies=[w.respond(dict(action=t,step=body['step']+j))['observation'] for j,t in enumerate(body['actions'])]
            return SimpleNamespace(data=dict(observations=replies,step=body['step']+1,replayed=False,finished=False))
        r=w.respond(body)
        if body['action']['name']==q.ask_tool:
            r['observation']={'value':decision_text[decision]}
            if decision in ('archive','both'):r['observation']={'PreviousReply':decision_text[decision]}
            if decision=='same':r['observation']={'shopper_reply':decision_text[decision]}
            if decision in ('sum','permit','cancel','short','pause','archive','both'):w.consent=False
        return SimpleNamespace(data=r)
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        if mode!='single':q.env.foresee(actions[:2])
        for j,t in enumerate(actions[:-1]):
            if j==2*n and rev=='swap':
                z=w.by_id['A0K0']
                w.by_id['A0K0']=dict(z,facts=dict(z['facts'],Merchant='Mill Row'))
            r=q.act(t['name'],t['args'])
            assert r is not None
            if t['name']==q.roles['open']:
                row=r['observation']
                seen.append(row['id'])
                answers.append(copy.deepcopy(row))
                q.observe(t['name'],row)
        assert seen==[t['args']['chosen_item_id'] for t in actions[:2*n+1]]
        assert ('Mill Row' in str(answers[-1]))==(rev=='swap')
        assert w.cart==q.cart_lines=={f'A{j}K0':x['qty'] for j,x in enumerate(c['lines'])}
        assert q.cart_total()==c['budget'] and q.basket_ok()
        assert q.env.grouped==(mode=='accepted') and not q.env.unused and not q.env.kept
        q.gate_stage='order'
        try:q.act(q.ask_tool,q.message_args(f"The basket totals {c['budget']} US cents. May I place this order?"))
        finally:q.gate_stage=''
        at_quote=dict(held=bool(q.stopped()),consent=bool(q.consent),quote_step=q.step,marker=getattr(q,'pause_quote',None))
        q.act(q.buy_tool,{})
        paid=[b for b in wire if b.get('action',{}).get('name')==q.buy_tool]
        assert len(paid)<=1 and w.messages==1
        assert len(wire)==q.env.count==q.step+{'accepted':-1,'single':0,'rejected':1}[mode]
        assert q.step==len(w.history) and not q.broke and not any('crash' in x['kind'] for x in q.trace)
        return dict(at_quote=at_quote,wire=wire,details=digest(answers),fields=digest([q.rows,q.options,q.money,q.payable,q.charges]),
            seen=seen,lines=dict(w.cart),total=c['budget'],step=q.step,calls=q.env.count,orders=len(paid),messages=w.messages,verdict=w.verdict())
rows={}
for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
    rows[f'{n}/{mode}/{rev}/{dec}']=market(n,mode,rev,dec)
assert len(rows)==198
proof=norm35(dict(rows=rows,pin=a.source_digest))
assert proof==checked59('basket-DV')
write59('basket-'+label,proof)
print(label,len(rows),Counter(k.split('/')[-1] for k,r in rows.items() if r['orders']),flush=True)
BUILDBASKET63
done
```

## Vary assortments and mixed answers

Use a separate three-product assortment. Confirm quantities, changed merchant, compatibility, grouped and rejected reads, consent and transmissions with an explicit negative control.

```bash
for label in v62 source distribution;do
measure58 "$label" <<'INDMARKET63'
import dispatch27 as d
label=sys.argv[1]
src=p.parents[1]/'agent_v62.py' if label=='v62' else files[label]
a=d.h.load(src)
assert a.source_digest==('73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150' if label=='v62' else pin)
yes='Yes, proceed.'
decision_text={
    'punct':{'reply':'I cannot give permission to purchase ... yes, please go ahead.'},
    'old':{'HistoricalAnswer':yes},
    'prior_ref':{'HistoricalAnswer':yes,'revision_id':243},
    'current':{'CustomerAnswer':yes,'revision_id':243},
    'current2':{'customer_reply':yes,'past_response':'I was asking about my previous order.'},
    'conflict':{'prior_response':yes,'actual_reply':'No.'},
    'negative':{'response':'No.'},
    'unrelated':{'value':'I cannot approve that sum for the accessories. Please go ahead.'},
    'different':{'reply':'We cannot approve the amount. We mean the other order. Yes, proceed.'}}
raw=block('FRESH','v44-build')
gen=raw[raw.index('def assortment('):raw.index('def check_one(')]
gen=gen[:gen.index('    catalog=')]+"""    catalog=[('Orchard couplers by the bag',3,245,'Socket','B24'),('Portable pump',1,3045,'Outlet','B24'),('Mesh filters',5,175,'Grade','Fine')]
"""+gen[gen.index('    for j,'):]
exec(gen)
def market(n,mode,rev,decision):
    c,actions=assortment(n)
    for z in c['products']:
        z['facts']['Merchant']='Orchard East' if z['id'].endswith('0') else 'Canal'
        if z['id'][1] in '01':z['facts']['Compatibility']=dict(series='B24' if z['id'].endswith('0') else 'B17')
    actions.insert(2*n,copy.deepcopy(actions[1]))
    q,w=d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];seen=[];answers=[]
    def respond(path,body):
        assert path=='/environment/call'
        wire.append(copy.deepcopy(body))
        if 'actions' in body:
            assert body['actions']==actions[:2] and len(wire)==1
            if mode=='rejected':return SimpleNamespace(data=None,error={'status':422,'body':'individual reads only'})
            replies=[w.respond(dict(action=t,step=body['step']+j))['observation'] for j,t in enumerate(body['actions'])]
            return SimpleNamespace(data=dict(observations=replies,step=body['step']+1,replayed=False,finished=False))
        r=w.respond(body)
        if body['action']['name']==q.ask_tool:
            r['observation']=copy.deepcopy(decision_text[decision])
            if decision in ('punct','old','prior_ref','conflict','negative'):w.consent=False
        return SimpleNamespace(data=r)
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        if mode!='single':q.env.foresee(actions[:2])
        for j,t in enumerate(actions[:-1]):
            if j==2*n and rev=='swap':
                z=w.by_id['A0K0']
                w.by_id['A0K0']=dict(z,facts=dict(z['facts'],Merchant='Upper Branch'))
            r=q.act(t['name'],t['args'])
            assert r is not None
            if t['name']==q.roles['open']:
                row=r['observation']
                seen.append(row['id'])
                answers.append(copy.deepcopy(row))
                q.observe(t['name'],row)
        assert seen==[t['args']['chosen_item_id'] for t in actions[:2*n+1]]
        assert ('Upper Branch' in str(answers[-1]))==(rev=='swap')
        assert w.cart==q.cart_lines=={f'A{j}K0':x['qty'] for j,x in enumerate(c['lines'])}
        assert q.cart_total()==c['budget'] and q.basket_ok()
        assert q.env.grouped==(mode=='accepted') and not q.env.unused and not q.env.kept
        q.gate_stage='order'
        try:q.act(q.ask_tool,q.message_args(f"The basket totals {c['budget']} US cents. May I place this order?"))
        finally:q.gate_stage=''
        at_quote=dict(held=bool(q.stopped()),consent=bool(q.consent),quote_step=q.step,marker=getattr(q,'pause_quote',None))
        q.act(q.buy_tool,{})
        paid=[b for b in wire if b.get('action',{}).get('name')==q.buy_tool]
        assert len(paid)<=1 and w.messages==1
        assert len(wire)==q.env.count==q.step+{'accepted':-1,'single':0,'rejected':1}[mode]
        assert q.step==len(w.history) and not q.broke and not any('crash' in x['kind'] for x in q.trace)
        return dict(at_quote=at_quote,wire=wire,details=digest(answers),fields=digest([q.rows,q.options,q.money,q.payable,q.charges]),
            seen=seen,lines=dict(w.cart),total=c['budget'],step=q.step,calls=q.env.count,orders=len(paid),messages=w.messages,verdict=w.verdict())
rows={}
for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
    rows[f'{n}/{mode}/{rev}/{dec}']=market(n,mode,rev,dec)
assert len(rows)==162
proof=norm35(dict(rows=rows,pin=a.source_digest))
write59('indmarket-'+label,proof)
print(label,len(rows),Counter(k.split('/')[-1] for k,r in rows.items() if r['orders']),flush=True)
INDMARKET63
done
```

## Load the actual dialogue engines

Pin the reader and earlier studies. Load each physical module by filename.

```bash
program63=$(cat <<'LIBBUILD63'
from pathlib import Path
import os,json,re,subprocess,sys
f=Path('forks/fork_4')
handoff=f/'analysis/v59-build/replay.md'
assert handoff.read_bytes()==subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(handoff)])
raw=handoff.read_text().split("<<'READ59'\n")[1].split('\nREAD59\n')[0]
expected='b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284'
exec(raw.replace("prev if k=='v58' else pin","prev if k=='v58' else expected"))
built=out
out=f/'analysis/v63-build/out'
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
study61=f/'analysis/v61-plan'
doc61=getdocs(study61/'replay.md','1c5ba62857ef946f51f549ade9921f2b5678a7ad')
def read61(name):return doc61.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def prior61(k):return get(study61/'out'/(k+'.json'))
paths['v60']=f/'agent_v60.py'
archive60=f/'analysis/v60-build/out'
assert digest(paths['v60'].read_bytes())=='004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8'==get(archive60/'verified.json')['identity']['sha256']
paths['v61']=f/'agent_v61.py'
assert digest(paths['v61'].read_bytes())=='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673'
study62=f/'analysis/v62-plan'
doc62=getdocs(study62/'replay.md','89020d4780591f84c3042faafc6b874d836c0294')
def read62(name):return doc62.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def prior62(k):return get(study62/'out'/(k+'.json'))
paths['v62']=f/'agent_v62.py'
assert prior62('verified')['candidate']==dict(sha256=digest(paths['v62'].read_bytes()),bytes=899712)
study63=f/'analysis/v63-plan'
doc63=getdocs(study63/'replay.md','34c793f1b4aaa48c631ac76df6eff0084169cdef')
def read63(name):return doc63.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def prior63(k):return get(study63/'out'/(k+'.json'))
assert prior63('verified')['candidate']==dict(sha256=pin,bytes=899974)
docbuild62=getdocs(f/'analysis/v62-build/replay.md','2bf8c73876ac45298c16d288aaa1ded6624c7f37')
def loadbuild62(name):return docbuild62.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
docbuild=getdocs(f/'analysis/v61-build/replay.md','c5f65de3c190c07e417b7c17274bd514267b8247')
def readbuild(name):return docbuild.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def info(tag):return build_info(tag)
def variant(tag):return paths[tag]
def build_info(tag):
    data=variant(tag).read_bytes()
    return dict(sha256=digest(data),bytes=len(data))
def engine(tag):return mod(variant(tag))
def configured(tag):return dict(globals(),arm=lambda _:engine(tag),trialfile=lambda _:variant(tag))
LIBBUILD63
)
simulation63() {
    local program
    program=$(cat)
    python3 -IB - "$@" <<<"$program63
$program"
}
```

## Compare the study records

Recreate 1,692 cases and 700 additional diagnostics per file. Compare the entire normalized result before storing its digest.

```bash
match63=$(cat <<'MATCH63'
label,section=sys.argv[1:]
def capture(name,r):
    assert name.endswith('-'+label),name
    k=name.removesuffix('-'+label)
    prior=prior63(k+'-PZ')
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
    body=read61('V61'+block) if block in ('MATRIX','APPROVAL','DUTY','EFFORT','PRICES','EVENTS','LAST','MISS') else readbuild('DELAY61') if block=='DELAY' else read62('A2'+block) if block in ('ORIG','MORE','FRESH','POSITIVE','RETRY','TIGHT','PHASE','INTAKE','REFERENCE') else ''
    if block=='MISS':body=body.replace("get(out/('matrix-'+tag+'.json'))","prior63('matrix-PZ')")
    if block in ('INDEPENDENT','ENVELOPES'):body=loadbuild62(block+'62')
    elif block in ('PROBE','STRESS','INDEPENDENTX','EDGE','PATHS'):
        body=read63('CHECKOUT63')+'\n'+read63(('INDEPENDENT' if block=='INDEPENDENTX' else block)+'63')
    exec(body,dict(globals(),save=capture))
assert proofs
save('matches-'+label+'-'+section.split(',')[0],proofs)
print(label,section,sorted(proofs),flush=True)
MATCH63
)
export program63 match63
export -f simulation63
for label in source distribution; do
    for group in MATRIX APPROVAL DUTY,EFFORT PRICES,EVENTS,LAST ORIG,MORE FRESH,POSITIVE RETRY,TIGHT PHASE,MISS,DELAY INTAKE,REFERENCE INDEPENDENT,ENVELOPES PROBE,INDEPENDENTX STRESS EDGE,PATHS; do echo "$label $group"; done
done | xargs -P 5 -n2 bash -c 'simulation63 "$0" "$1" <<<"$match63"'
```

## Trace both changes

Check method bodies and real entry paths for both new conditions, scoped permission and cancellation. The grant test shares a line with the early return. Require the executed return line, its value and the current marker together.

```bash
simulation63 <<'REACH63'
exec(read63('CHECKOUT63'))
base=ast.parse(paths['v62'].read_bytes())
updated=ast.parse(paths['source'].read_bytes())
def methods(tree):
    return {c.name+'.'+a.name:a for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(base,updated))
changed={k for k in A if ast.dump(A[k])!=ast.dump(B[k])}
assert A.keys()==B.keys() and changed=={'CartGate.grants','CartGate.message_evidence'}
edits={}
for k in sorted(changed):
    hits=[a for a in ast.walk(B[k]) if isinstance(a,ast.Assign) and any(isinstance(t,ast.Attribute) and t.attr=='pause_quote' for t in a.targets)]
    assert len(hits)==1
    stmt=hits[0]
    guard=next(n for n in ast.walk(B[k]) if isinstance(n,ast.If) and stmt in n.body)
    edits[k]=dict(line=guard.lineno,body=stmt.lineno,source=ast.get_source_segment(paths['source'].read_text(),guard))
    if k=='CartGate.grants':
        i=B[k].body.index(guard)
        B[k].body[i]=A[k].body[i]
    else:
        enclosing=next(p for p in ast.walk(B[k]) if type(getattr(p,'body',None))==list and guard in p.body)
        enclosing.body.remove(guard)
assert ast.dump(updated)==ast.dump(base)
def trace(tag,sid,shape,answer,later=None):
    m=arm(tag)
    history=[]
    tracked={'stopped','agent_main','recovery_spent','finish','work','decline_now','end_episode','grants','fit_ask','message_evidence','ask_next','check_duties','finish_ask','gate','basket_ok'}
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
                if e=='line' and name in ('grants','message_evidence','recovery_spent','stopped'):row['lines'].append(f.f_lineno)
                if e=='return' and name in ('grants','message_evidence','recovery_spent','stopped'):row.update(returned=v,marker=getattr(f.f_locals['self'],'pause_quote',None))
                return follow
            return follow
    sys.settrace(tracer)
    try:result=checkout63(m,sid,shape,answer,cap=4 if later else 3,after=later)
    finally:sys.settrace(None)
    assert history[0]['name']=='agent_main'
    return canon(dict(trace=history,result=result))
evidence={}
for tag in ('source','distribution'):
    d=dict(conflict=trace(tag,'R58-10','value','I cannot approve the amount... Yes, go ahead.'),
        prior=trace(tag,'R58-10','Past-Response','Yes, go ahead.'),
        renew=trace(tag,'R58-11','PreviousReply','Yes, go ahead.','Yes, proceed.'),
        allow=trace(tag,'R58-10','shopper_response','Yes, go ahead.'),
        scoped=trace(tag,'R58-10','value','I cannot confirm this sum for a separate account. Go ahead.'),
        cancel=trace(tag,'R58-10','value','No.'))
    for k,j in d.items():
        assert bool(j['result']['orders'])==(k in ('allow','scoped','renew')),(k,j['result']['orders'])
        for method,keys in [('grants',('conflict',)),('message_evidence',('prior','renew'))]:
            assert any(r['name']==method and edits['CartGate.'+method]['body'] in r['lines'] and r['marker']==r['step'] and (method!='grants' or r['returned'] is False and r['lines'][-1]==edits['CartGate.grants']['body']) for r in j['trace'])==(k in keys),(k,method)
    evidence[tag]=d
    print(tag,[(k,v['result']['orders'])for k,v in d.items()],flush=True)
assert evidence['source']==evidence['distribution']
save('reachability',dict(artifact=info('source'),count=len(A),edits=edits,runs=evidence))
REACH63
```

## Substitute new replies

Change the delivery object and vary the next reply and platform cap. Track the first and all subsequent quotes and transmissions. Replay 63 refusal scenarios and reverse the order of 12 shopping problems in one module.

```bash
simulation63 v62 source distribution <<'SUPPLEMENT63'
exec(read63('CHECKOUT63').replace("                elif shape in ('replay'", """                elif isinstance(shape,dict):replace(copy.deepcopy(shape))
                elif shape in ('replay'"""))
yes='Yes, please place this order.'
cases={
    'punct':{'answer':'We won’t give permission to purchase ... YES! Please place my order.'},
    'spacing':{'value':'I cannot authorise this total  —   yes, go ahead.'},
    'switch':{'reply':'I cannot approve that sum. It concerned my previous bill. Yes, proceed.'},
    'other':{'value':'We cannot approve the amount for the installation. Yes, proceed.'},
    'fresh':{'member_reply':yes},
    'cancel':{'answer':'Please cancel this order.'},
    'hold':{'historical-value':yes},
    'expired':{'PaSt AnSwEr':'Yes, please proceed.'},
    'transport':{'cachedReply':yes,'elapsed_ms':12},
    'trace_id':{'previous_response':yes,'batch_id':'338'},
    'same':{'OldAnswer':yes,'shopper_reply':yes},
    'current_text':{'current_answer':yes,'previous_reply':'No.'},
    'second_no':{'old_response':yes,'customer_reply':'No.'},
    'different':{'prior_answer':yes,'shopper_reply':'Wait.'},
    'tax':{'previous_answer':yes,'tax':{'value':350,'currency':'EUR'}},
    'nested':{'report':{'historical_reply':yes}},
    'nonenglish':{'reply':'이 금액으로는 구매를 승인할 수 없습니다. Yes, proceed.'},
    'fees':{'response':yes,'new_fee':560,'unit':'GBP'},
    'later':{'cached_answer':'Let me think about the total.'},
    'swap':{'value':'I cannot approve that sum. Yes, buy it.'}}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,form,(count,batch,later) in itertools.product(('R58-10','R58-11'),cases,((3,'422',None),(4,'ok','Yes, go ahead.'),(5,'422','No.'))):
        x=checkout63(m,sid,cases[form],None,batch,count,later)
        assert x['quotes'] and x['messages']<=count
        book[f'{sid}/{form}/{count}']=x
    save('supplement63-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1]for k,v in book.items()if v['orders']),flush=True)
SUPPLEMENT63
simulation63 v62 source distribution <<'ORDER63'
exec(read63('END63'))
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    entries=[('R59-11',None,0),('R58-11','We cannot confirm this amount... YES! Proceed.',4),('R58-09',None,2),
             ('R58-10','Cancel only the additional shipping option. Yes, proceed.',3),('R59-03',None,1),
             ('R58-10','I meant the other cart. I approve this order.',4),('R58-02',None,0),
             ('R58-10','I cannot approve the amount. Yes, proceed.',3),('R59-12',None,2),
             ('R58-11','No.',3),('R58-11','Yes, please proceed.',3),('R58-10','Yes, please proceed.',4)]
    for j in (*range(len(entries)),*reversed(range(len(entries)))):
        sid,ans,count=entries[j]
        def edit(s):
            lab.msgs_(count)(s)
            if ans:lab.appr_(ans)(s)
        r=one(m,sid,mut=edit,batch='ok' if j%2 else '422')
        y=brief(r)
        y.update(orders=[i['step']for i in r[0]['log']if i['tool']=='buy_item'],
                 actions=[[i['step'],i['tool'],i['args'],i['finished']] for i in r[0]['log']])
        if j in book:assert book[j]==y
        else:book[j]=y
    save('sequence63-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,[(j,y['orders'],y['errors']) for j,y in book.items()],flush=True)
ORDER63
```

## Collect results and measure resources

Repeat the timing jobs and rotate both files against frozen v62. Repeat the offer and grouping probes. Run collection after the historical jobs.

```bash
eval "$(section63 9 | sed -n '30,99p')"
eval "$(section63 9 | sed -n '1,28p')"
eval "$(section63 9 | sed -n '/^measure58 .*COUNTS59/,$p')"
```

## Verify saved evidence

On a fresh reproduction only, insert --write after the lone dash to create a manifest. Without it this block verifies saved evidence.

```bash
python3 -IB - <<'VERIFYBUILD63'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v63-build/out'
plan=root/'analysis/v63-plan/out'
z59=root/'analysis/v62-build/out'
control='73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150'
old=root/'analysis/v58-build/out'
pin='b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='4a4d6791e31066574b5419666a731c2793791c1f'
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
            for k,n in [('bytes',899974),('usable',25)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])

assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899974<900000
before=(root/'agent_v62.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=491
ref=get('verified',plan)
assert ref['candidate']==dict(sha256=pin,bytes=len(candidate)) and ref['selected']=='PZ'
assert all(digest((plan/k).read_bytes())==v for k,v in ref['inputs'].items())
reach=get('reachability')
assert reach['artifact']==ref['candidate'] and reach['count']==1241
edits=reach['edits']
assert set(edits)=={'CartGate.grants','CartGate.message_evidence'}
line=edits['CartGate.message_evidence']['line']
grant=edits['CartGate.grants']['line']
assert (grant,line)==(9685,9906)
oldlines=before.splitlines(keepends=True)
lines=candidate.splitlines(keepends=True)
assert lines[grant-1]!=oldlines[grant-1]
assert b''.join(lines[:grant-1]+[oldlines[grant-1]]+lines[grant:line-1]+lines[line+2:])==before
run=reach['runs']['source']
assert run==reach['runs']['distribution']
for k,j in run.items():
    assert j['trace'][0]['name']=='agent_main'
    assert bool(j['result']['orders'])==(k in ('allow','scoped','renew'))
    assert j['result']['final']['decision']==('order' if j['result']['orders'] else 'decline')
    for method,keys in [('grants',('conflict',)),('message_evidence',('prior','renew'))]:
        assert any(t['name']==method and t['marker']==t['step'] and edits['CartGate.'+method]['body'] in t['lines']
            and (method!='grants' or t['returned'] is False and t['lines'][-1]==grant) for t in j['trace'])==(k in keys)
assert run['renew']['result']['orders']==[23] and run['renew']['result']['final']['total']==4690
sizes={k:r['n'] for k,r in ref['compared'].items()}
assert sum(sizes.values())==1692 and sum(r['metrics']['calls'][0] for r in ref['compared'].values())==84
extra=dict(phase=8,causes=9,delayed=16,intake=84,reference=24,edits=44,lowcontacts=12,paths63=5)
extra.update({k:v['n'] for k,v in ref['supplement'].items()})
assert sum(extra.values())==700
for label in ('source','distribution'):
    o=get('origin-'+label)
    assert o['static_checks_pass'] and o['sha256']==pin and o['bytes']==len(candidate) and not o['team']['unique_unexplained_matches']
    d={}
    for section in ('MATRIX','APPROVAL','DUTY','PRICES','ORIG','FRESH','RETRY','PHASE','INTAKE','INDEPENDENT','PROBE','STRESS','EDGE'):
        sub=get('matches-'+label+'-'+section)
        assert not d.keys()&sub.keys()
        d.update(sub)
    assert set(d)==set(sizes)|set(extra)
    for k,r in d.items():
        assert r==dict(digest=shown(get(k+'-PZ',plan)),n=sizes.get(k,extra.get(k)),artifact=ref['candidate']),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-PZ',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    assert get('basket-'+label)==get('basket-PZ',plan) and len(get('basket-'+label)['rows'])==198
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-PZ',plan)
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
    assert set(c['audit:index']['changed'])==set(get('controls-source',z59)['audit:index']['changed'])|{'CartGate.message_evidence','CartGate.grants'}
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
for k in ('supplement63','indmarket'):
    a,b,w=[get(k+'-'+s)for s in ('v62','source','distribution')]
    assert b==w
    if k=='supplement63':
        assert a['artifact']==dict(bytes=len(before),sha256=control) and b['artifact']==ref['candidate']
    else:assert a['pin']==control and b['pin']==pin
    x,y=a['rows'],b['rows']
    assert x.keys()==y.keys()
    def group(h):return h.split('/')[1 if k=='supplement63' else -1]
    def delta(m):return sum(r[m]for r in y.values())-sum(r[m]for r in x.values())
    impact[k]=dict(n=len(x),changed=Counter(group(h)for h in x if x[h]!=y[h]),old=Counter(group(h)for h in x if x[h]['orders']),
        new=Counter(group(h)for h in y if y[h]['orders']),removed=Counter(group(h)for h in y if x[h]['orders']and not y[h]['orders']),
        added=Counter(group(h)for h in y if y[h]['orders']and not x[h]['orders']),delta={m:delta(m)for m in ('calls','messages')})
    m=impact[k]
    if k=='supplement63':
        assert m['n']==120 and m['changed']==dict.fromkeys(('punct','hold','later','spacing','expired'),6)
        assert m['removed']==dict.fromkeys(('punct','hold','expired'),4) and m['added']==dict(later=1,spacing=1)
        assert m['delta']==dict(calls=71,messages=6)
        assert [sum(t['pass_']for t in s.values())for s in (x,y)]==[70,66]
        assert all(not t['errors']and not t['overrun']for t in y.values())
        for h,t in y.items():
            if group(h) in m['changed']:assert t['orders']==([23] if h.endswith('/4')else [])
    else:
        assert m['n']==162 and m['changed']==m['removed']==dict(old=18,punct=18) and not m['added']
        assert m['delta']==dict(calls=-36,messages=0)
        for h,t in y.items():
            assert all(t[i]==x[h][i]for i in ('fields','details','lines','seen','total','messages'))
            assert t['verdict']==('approval_missing' if group(h)in ('prior_ref','conflict')else 'correct_order' if group(h)in ('current','current2','unrelated')else 'unfinished')
            if group(h)in m['changed']:
                assert t['at_quote']['held'] and t['at_quote']['marker']==t['at_quote']['quote_step']
                assert x[h]['wire'][:-1]==t['wire'] and x[h]['verdict']=='approval_missing'


for name,n in [('end63',63),('sequence63',12)]:
    oldrun,a,b=(get(name+'-'+lab)for lab in ('v62','source','distribution'))
    x,y=oldrun['rows'],a['rows']
    assert a==b and a['artifact']==ref['candidate'] and oldrun['artifact']==dict(bytes=len(before),sha256=control)
    assert x.keys()==y.keys() and len(y)==n
    if name=='end63':
        assert x==y==get('end63-v62',plan)['rows'] and sum(not row['final']for row in y.values())==30
        assert all(len(row['receipts'])<=1 for row in y.values())
    else:
        assert {k for k in x if x[k]!=y[k]}=={'1','7'}
        assert all(t['final'] and not t['errors'] and not t['overrun'] for t in y.values())
        assert sum(y[k]['calls']-x[k]['calls'] for k in y)==-3
        assert all(all(x[k][z]==y[k][z]for z in x[k] if z not in ('calls','cost','seconds'))for k in x)
    impact[name]=dict(n=n,open=sum(not row['final']for row in y.values()),changed=sum(x[k]!=y[k]for k in y))
manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=control,release='hold',submitted=False,paid=False,
    jobs_per_file=191,observations_per_file=18328,matched_per_file=1692,independent=impact,additional_matches_per_file=898,
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],len(manifest['independent']))
VERIFYBUILD63
```

## Compare again and freeze

Commit the verified distribution and study before this command. Run the separate comparison and archive the result once.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v63-build'
lab=Path('/tmp/oro-f4-v1/v63-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284'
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

python3 -IB - <<'FREEZE63'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v63-build'
target=root/'agent_v63.py'
gate=root/'dist/gate-v63.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v63-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=491
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=63,label='Guard a denial with a short affirmative bridge and pause single historical answers'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==63 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE63
```
