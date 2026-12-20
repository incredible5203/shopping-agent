# Reproduce fork_4 v62

Work in the private ORO Git root, one Bash session in the sequence shown. Use the [archived local stores](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines) and an isolated checkout of the [v62 planning commit](../../update-plan-agent-v62-2026-12-20.md) with fresh scratch directories. Installation, building and freezing change files. For an existing archive run only the saved evidence check at the verified build revision. No live model, hosted purchases or submission. Peer counts can change.

## Install ABZ

Recompute the selected candidate, all recorded input fingerprints and the plan checks. Commit the source separately after installation.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
C=$L/v62-build
B2=$C
N=$L/v62-plan
O=/tmp/oro-f4-v1/v62-build
mkdir -p "$O" "$C/out"
python3 -IB - <<'INSTALL62'
from pathlib import Path
import subprocess,hashlib
f=Path('forks/fork_4')
p=f/'analysis/v62-plan/replay.md'
planrev='89020d4780591f84c3042faafc6b874d836c0294'
docs=p.read_bytes()
assert docs==subprocess.check_output(['git','show',planrev+':'+str(p)])
code=docs.decode().split("<<'VERIFY62'\n",1)[1].split('\nVERIFY62\n',1)[0]
exec(code)
f=Path('forks/fork_4')
payload=candidate.encode()
assert len(payload)==899712<900000 and hashlib.sha256(payload).hexdigest()==choice['sha256']
assert read('origin-ABZ')['static_checks_pass'] and read('scan-ABZ')['ok']
assert not (f/'agent_v62.py').exists() and (f/'agent.py').read_bytes()==(f/'agent_v61.py').read_bytes()
(f/'agent.py').write_bytes(payload)
INSTALL62
```

## Build and check the two files

Use the shared comparison and check both actual files. The peer scanner can also take --preload and receive the committed revision through standard input. Each run recomputes peer features and checks for concurrent edits. The team checks and size checks preceded physical tests. The full public comparison also ran independently.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v62-build'
lab=Path('/tmp/oro-f4-v1/v62-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150'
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
    test "$(wc -c < "$path")" = 899712
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$B2/out/origin-$label.json"
done
```

## Pin the historical readers

Read the committed fixtures and their original baselines. Bind the selected plan, identity and new state inventory. The original state inventory omitted pause_quote and correctly failed the new expectation. Repeat both index checks with this inventory.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v62-build
Y=$L/v62-plan
E=/tmp/oro-f4-v1/v62-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v62-plan
export Q W U E FREEZE59=c6a956ed704ace1adfb85dac81f6ab272b1c11d2
mkdir -p "$E" "$X/out"
section62() {
    python3 -IB - "forks/fork_4/analysis/v59-build/replay.md" "$1" <<'SECTION62'
import re,sys,pathlib,subprocess
path=pathlib.Path(sys.argv[1])
s=path.read_bytes()
assert s==subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(path)])
n=int(sys.argv[2])
part=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[n]
assert n in (2,3,4,5,9)
part=part.replace("v59-build","v62-build").replace("898817","899712").replace("'usable',1182","'usable',287").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150')
if n==2:
    part=part.replace("assert not found['introduced_state'] and not found['added']", """assert found['introduced_state']==['pause_quote'] and not found['added']""")
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return out(k.replace('-DV','-ABZ'),'v62-plan')")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""assert checked59('scan-ABZ')['ok'] and checked59('scan-ABZ')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v61.py'").replace("pin if k!='base' else previous","pin if k!='base' else '2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673'").replace('return dict(control=previous,','return dict(control="2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673",')
print(part)
SECTION62
}
eval "$(section62 2)"
loader=${loader/"extra='view_due approved_scope"/"extra='pause_quote view_due approved_scope"}
export loader
```

## Exercise the physical files

Run each job in its own interpreter. Resource checks follow separately.

```bash
eval "$(section62 3 | sed 's/xargs -P 9/xargs -P 7/')"
```

## Replay historical and supplemental cases

Include the direct and integrated histories, roles, seller, basket, accounting, fee, proposal and repeat checks.

```bash
eval "$(section62 4 | sed '/^relocate59=/,$d')"$'\n)'
eval "$(section62 4 | sed -e '2,/^proof59=/ { /^proof59=/!d; }' -e '/^eval .*section59 8/d' -e '/^eval .*section59 10/d' -e 's/xargs -P 5/xargs -P 3/')"
eval "$(section62 5)"
```

## Check joint basket permission

Vary one to three lines, merchants, quantities, dispatch and wording. Verify full saved records against the selected trial.

```bash
for label in source distribution;do
measure58 "$label" <<'BASKET62'
import dispatch27 as d
label=sys.argv[1]
src=files[label]
a=d.h.load(src)
assert a.source_digest==pin
decision_text={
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
            if decision in ('sum','permit','cancel'):w.consent=False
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
assert len(rows)==108
proof=norm35(dict(rows=rows,pin=a.source_digest))
assert proof==checked59('basket-DV')
write59('basket-'+label,proof)
print(label,len(rows),Counter(k.split('/')[-1] for k,r in rows.items() if r['orders']),flush=True)
BASKET62
done
```

## Load the actual dialogue engines

Pin the reader and earlier studies. Load each physical module by filename.

```bash
program62=$(cat <<'LIBBUILD62'
from pathlib import Path
import os,json,re,subprocess,sys
f=Path('forks/fork_4')
handoff=f/'analysis/v59-build/replay.md'
assert handoff.read_bytes()==subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(handoff)])
raw=handoff.read_text().split("<<'READ59'\n")[1].split('\nREAD59\n')[0]
expected='73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150'
exec(raw.replace("prev if k=='v58' else pin","prev if k=='v58' else expected"))
built=out
out=f/'analysis/v62-build/out'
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
assert prior62('verified')['candidate']==dict(sha256=pin,bytes=899712)
docbuild=getdocs(f/'analysis/v61-build/replay.md','c5f65de3c190c07e417b7c17274bd514267b8247')
def readbuild(name):return docbuild.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def info(tag):return build_info(tag)
def variant(tag):return paths[tag]
def build_info(tag):
    data=variant(tag).read_bytes()
    return dict(sha256=digest(data),bytes=len(data))
def engine(tag):return mod(variant(tag))
def configured(tag):return dict(globals(),arm=lambda _:engine(tag),trialfile=lambda _:variant(tag))
LIBBUILD62
)
simulation62() {
    local program
    program=$(cat)
    python3 -IB - "$@" <<<"$program62
$program"
}
```

## Compare the study records

Recreate 1,692 cases and 33 additional diagnostics per file. Compare the entire normalized result before storing its digest.

```bash
match62=$(cat <<'MATCH62'
label,section=sys.argv[1:]
def capture(name,r):
    assert name.endswith('-'+label),name
    k=name.removesuffix('-'+label)
    prior=prior62(k+'-ABZ')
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
    body=read61('V61'+block) if block in ('MATRIX','APPROVAL','DUTY','EFFORT','PRICES','EVENTS','LAST','MISS') else readbuild('DELAY61') if block=='DELAY' else read62('A2'+block)
    if block=='MISS':body=body.replace("get(out/('matrix-'+tag+'.json'))","prior62('matrix-ABZ')")
    exec(body,dict(globals(),save=capture))
assert proofs
save('matches-'+label+'-'+section.split(',')[0],proofs)
print(label,section,sorted(proofs),flush=True)
MATCH62
)
export program62 match62
export -f simulation62
for label in source distribution; do
    for group in MATRIX APPROVAL DUTY,EFFORT PRICES,EVENTS,LAST ORIG,MORE FRESH,POSITIVE RETRY,TIGHT PHASE,MISS,DELAY; do echo "$label $group"; done
done | xargs -P 5 -n2 bash -c 'simulation62 "$0" "$1" <<<"$match62"'
```

## Trace both changes

Check method bodies and real entry paths for both new conditions, scoped permission and cancellation.

```bash
simulation62 <<'REACH62'
base=ast.parse(paths['v61'].read_bytes())
updated=ast.parse(paths['source'].read_bytes())
def methods(tree):
    return {c.name+'.'+a.name:a for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(base,updated))
changed={k for k in A if ast.dump(A[k])!=ast.dump(B[k])}
assert A.keys()==B.keys() and changed=={'CartGate.grants','CartGate.stopped'}
edits={}
for k in sorted(changed):
    i=next(i for i,n in enumerate(B[k].body) if ast.dump(n)!=ast.dump(A[k].body[i]))
    node=B[k].body[i]
    del B[k].body[i]
    assert isinstance(node,ast.If)
    edits[k]=dict(line=node.lineno,body=node.body[0].lineno,source=ast.get_source_segment(paths['source'].read_text(),node))
assert ast.dump(updated)==ast.dump(base)
def trace(tag,sid,answer=None,contacts=1):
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
                if e=='line' and name in ('grants','fit_ask','recovery_spent','stopped'):row['lines'].append(f.f_lineno)
                if e=='return' and name in ('grants','fit_ask','recovery_spent','stopped'):row['returned']=v
                return follow
            return follow
    sys.settrace(tracer)
    def edit(s):
        lab.msgs_(contacts)(s)
        if answer:lab.appr_(answer)(s)
    try:result=one(m,sid,mut=edit)
    finally:sys.settrace(None)
    assert history[0]['name']=='agent_main'
    return canon(dict(trace=history,result=brief(result),orders=[e['step']for e in result[0]['log']if e['tool']=='buy_item']))
evidence={}
for tag in ('source','distribution'):
    d=dict(amount=trace(tag,'R58-10','We cannot confirm this sum. Please proceed.',3),
        permit=trace(tag,'R58-11','We cannot give permission to order. Please proceed.',4),
        allow=trace(tag,'R58-10','Yes, go ahead.',3),
        scoped=trace(tag,'R58-10',"I cannot confirm this sum for a separate account. Go ahead.",3),
        cancel=trace(tag,'R58-10','No.',3))
    for k,j in d.items():
        relevant=k in ('amount','permit')
        assert bool(j['orders'])==(k in ('allow','scoped')),(k,j['orders'])
        assert any(r['name']=='grants' and r['caller']=='message_evidence' and r['returned'] is False
            and edits['CartGate.grants']['body'] in r['lines'] for r in j['trace'])==relevant,k
        assert any(r['name']=='stopped' and r['returned'] and edits['CartGate.stopped']['body'] in r['lines'] for r in j['trace']) if relevant else True
    evidence[tag]=d
    print(tag,[(k,v['result']['calls']) for k,v in d.items()])
assert evidence['source']==evidence['distribution']
save('reachability',dict(artifact=info('source'),count=len(A),edits=edits,runs=evidence))
REACH62
```

## Change the delivered reply

Replace the response at delivery. Keep the four contact schedules and distinguish a later fresh authorization from the first refusal.

```bash
simulation62 v61 source distribution <<'INDEPENDENT62'
import copy
send=h.ProxyClient.post_verbose
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,form,after,count,batch in itertools.product(('R58-10','R58-11'),('sum','permit','other','positive','no','short','translation','correct'),('approve','stop','again'),(3,4),('ok',)):
        seen=[]
        batch='422' if count==3 else 'ok'
        def intercept(self,path,json_data=None):
            ans=send(self,path,json_data)
            if path=='/environment/call' and ans.data and 'action' in json_data:
                action=json_data['action']
                text=str(action.get('args',{}).get('message',''))
                if 'cents' in text:
                    obs=ans.data['observation']
                    assert isinstance(obs,dict),obs
                    if set(obs)!={'value'}:
                        choices=[v for v in obs.values() if isinstance(v,dict) and set(v)=={'value'}]
                        assert len(choices)==1,obs
                        obs=choices[0]
                    answer={'sum':"Please understand that we won't confirm the sum. Place the order.",
                        'permit':"I can’t give you permission to place this order! Go ahead.",
                        'other':"We cannot confirm that sum for a second delivery. Please proceed.",
                        'positive':"You have my approval. Please go ahead.",
                        'no':"No. Please don't purchase it.",
                        'short':"We cannot confirm the sum. Yes, proceed.",
                        'translation':"이 주문은 승인할 수 없습니다. Please go ahead.",
                        'correct':"I can't give you permission to buy. I meant the batteries. Please proceed."}[form]
                    if seen and after!='again':answer='Yes, proceed.' if after=='approve' else 'No.'
                    obs['value']=answer
                    seen.append(dict(text=text,data=copy.deepcopy(ans.data["observation"]),step=ans.data['step']))
            return ans
        def edit(s):
            lab.msgs_(count)(s)
            lab.appr_('Go ahead at that total.')(s)
        with patch.object(h.ProxyClient,'post_verbose',intercept):
            run=one(m,sid,mut=edit,batch=batch)
        y=brief(run)
        y.update(actions=[[e['step'],e['tool'],e['args']]for e in run[0]['log']],quotes=seen,orders=[r['step'] for r in run[0]['log'] if r['tool']=='buy_item'])
        book['/'.join((sid,form,after,str(count),batch))]=y
    save('delivery62-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1] for k,r in book.items()if r['orders']),flush=True)
INDEPENDENT62
```

## Test events and interleaving

Vary the timing and type of news. Reverse a mixed sequence in one loaded module.

```bash
simulation62 v61 source distribution <<'EVENTS62'
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    groups=dict(allow='Yes, proceed.',stop='No.',sum="Please understand that I won't approve the purchase! Please go ahead.",
                permit="We cannot give you permission to purchase. Place this order.")
    for style,after,(count,cap,batch) in itertools.product(('finish','price','stock','none'),groups,((1,21,'422'),(3,30,'ok'),(4,28,'422'))):
        def edit(s):
            lab.msgs_(count)(s)
            lab.steps_(cap)(s)
            lab.appr_(groups[after])(s)
            event=s.s['events'][0]
            if style=='none':s.s['events']=[]
            if style=='finish':event['trigger']=dict(type='finish_attempt',decision='decline')
            if style=='stock':
                event.update(effects=[dict(type='stock',item='c1',value=False)],text='The selected unit just sold out.')
        r=one(m,'R58-11',mut=edit,batch=batch)
        y=brief(r)
        y.update(orders=[i['step']for i in r[0]['log']if i['tool']=='buy_item'],
                 actions=[[i['step'],i['tool'],i['args'],i['finished']] for i in r[0]['log']])
        book['/'.join((style,after,str(count)))]=y
    save('events-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter((k.split('/')[0],(v['final'] or {}).get('decision'))for k,v in book.items()),flush=True)
    solo={}
    schedule=[('R59-05',None),('R58-10',groups['sum']),('R59-10',None),('R58-11',groups['permit']),
              ('R58-10',groups['allow']),('R59-12',None),('R58-02',None),('R59-03',None)]
    for j in (*range(len(schedule)),*reversed(range(len(schedule)))):
        sid,ans=schedule[j]
        r=one(m,sid,answer=ans)
        y=brief(r)
        y.update(orders=[i['step']for i in r[0]['log']if i['tool']=='buy_item'])
        if j in solo:assert solo[j]==y
        else:solo[j]=y
    save('schedule-'+tag,dict(rows=solo,artifact=info(tag)))
EVENTS62
```

## Vary actor and receipt structure

Probe nested evidence, tax, currency, old answers, corrections and zero to two contacts.

```bash
simulation62 v61 source distribution <<'ENVELOPES62'
import copy
send=h.ProxyClient.post_verbose
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,shape,batch in itertools.product(('R58-10','R58-11'),('actor','prior','quoted','gross','local','manual','bundle','archived','lawful','veto','prior_veto','denial'),('422','ok')):
        seen=[]
        def intercept(self,path,json_data=None):
            ans=send(self,path,json_data)
            if path=='/environment/call' and ans.data and 'action' in json_data:
                action=json_data['action']
                text=str(action.get('args',{}).get('message',''))
                if 'cents' in text:
                    obs=ans.data['observation']
                    assert isinstance(obs,dict),obs
                    if set(obs)!={'value'}:
                        # Keep a concurrent event and edit only its one answer object.
                        choices=[v for v in obs.values() if isinstance(v,dict) and set(v)=={'value'}]
                        assert len(choices)==1,obs
                        obs=choices[0]
                    obs['value']='Yes, proceed.'
                    if shape=='actor':obs['value']='My accountant cannot approve the amount. Please proceed.'
                    if shape=='prior':obs['value']='I cannot confirm the sum of last month’s order. Please proceed.'
                    if shape=='quoted':obs.update(note={'agent':'I cannot approve the purchase. Go ahead.'})
                    if shape=='gross':obs.update(tax={'currency':'USD','new_tax':875})
                    if shape=='local':obs.update(currency='EUR',new_total=3170)
                    if shape=='manual':obs.update(instructions={'reply':'Do not place this order.'})
                    if shape=='bundle':obs.update(second={'response':'Cancel this order.'})
                    if shape=='archived':obs.update(archived_response=obs.pop('value'))
                    if shape=='lawful':obs['value']='I will confirm the sum. Please proceed.'
                    if shape=='veto':obs['value']='I will not confirm the purchase! Please place my order.'
                    if shape=='prior_veto':obs['value']='We won’t give permission to buy. I meant in the other store. Go ahead.'
                    if shape=='denial':obs.update(value='We can’t give permission to buy. Please proceed.')
                    seen.append(dict(text=text,data=copy.deepcopy(ans.data["observation"]),step=ans.data['step']))
            return ans
        with patch.object(h.ProxyClient,'post_verbose',intercept):
            run=one(m,sid,answer='Go ahead at that total.',batch=batch)
        problems=[x for x in run[2] if x.get('kind')=='crash']
        assert not problems, problems
        y=brief(run)
        y.update(quotes=seen,orders=[r['step'] for r in run[0]['log'] if r['tool']=='buy_item'])
        assert seen
        book['/'.join((sid,shape,batch))]=y
    save('envelopes-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1] for k,r in book.items()if r['orders']),flush=True)
    cap={}
    for sid,qty,reply in itertools.product(('R58-10','R58-11'),(0,1,2),('Yes, proceed.','I cannot approve the order. Proceed.')):
        def edit(s):
            lab.msgs_(qty)(s)
            lab.appr_(reply)(s)
        r=one(m,sid,mut=edit)
        cap[f'{sid}/{qty}/{reply}']=dict(brief(r),orders=[i['step']for i in r[0]['log'] if i['tool']=='buy_item'])
    save('lowcontacts-'+tag,dict(rows=cap,artifact=info(tag)))
ENVELOPES62
```

## Record live decision inputs

Capture preconditions and postconditions without changing agent decisions. Hold question quality and message capacity fixed.

```bash
simulation62 source distribution <<'PROFILE62'
import copy
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    entry=m.Heron.message_evidence
    ending=m.Heron.decline_now
    for sid,form,batch in itertools.product(('R58-10','R58-11'),('ref','deny','exit','allow','late'),('422','ok')):
        seen=[]
        def evidence(a,text,obs,direct=False,current=True,delivery=False):
            if 'cents' in text:
                row=copy.deepcopy(dict(q=text,obs=obs,direct=direct,current=current,d=delivery,step=a.step,rows=len(a.step_rows),count=a.env.count,
                    last=a.step_rows[-1],total=a.cart_total(),charges=a.charges,payable=a.payable,money=a.money,process=a.process,
                    due=a.approval_due(),stage=a.gate_stage,cart=a.cart_lines,intent=a.request,matched=a.quote_matches(text,True),
                    grouped=a.env.grouped,ahead=bool(a.env.ahead),kept=bool(a.env.kept),stock=[a.rows.get(i,{}).get(a.stock_key) for i in a.cart_lines],
                    prices=[a.rows.get(i,{}).get(a.price_key) for i in a.cart_lines],budget=a.budget,buys=a.buys))
                seen.append(row)
            result=entry(a,text,obs,direct,current,delivery)
            if 'cents' in text:row.update(told=a.told_key==a.order_key(),consent=a.consent==a.order_key(),stopped=bool(a.stopped()))
            return result
        def decline(a,*args):
            row=dict(before=a.step,remaining=a.left(),credit=a.no_credit,held=bool(a.consent),stopped=bool(a.stopped()),denied=bool(a.denied_key),events=a.version)
            seen.append(row)
            resp=ending(a,*args)
            row.update(after=a.step,left=a.left(),post=a.version,result=resp,finished=a.finished,denied_after=bool(a.denied_key))
            return resp
        def edit(s):
            lab.msgs_(4)(s)
            lab.appr_({'ref':'Go ahead at that total.','deny':"We cannot confirm the sum. Proceed.",'allow':'Yes, go ahead.','exit':'No.','late':"We cannot confirm the sum. Proceed."}[form])(s)
            if sid=='R58-11' and form in ('exit','late'):s.s['events'][0]['trigger']=dict(type='finish_attempt',decision='decline')
        with patch.object(m.Heron,'message_evidence',evidence),patch.object(m.Heron,'decline_now',decline):
            run=one(m,sid,mut=edit,batch=batch)
        assert not any(e.get('kind')=='crash' for e in run[2]),[e for e in run[2] if e.get('kind')=='crash']
        book[f'{sid}/{form}/{batch}']=dict(episode=brief(run),checkpoints=seen,actions=[[i['step'],i['tool'],i['args'],i['finished']] for i in run[0]['log']])
    save('profile-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,len(book))
PROFILE62
```

## Collect results and measure resources

Repeat the timing jobs and rotate both files against frozen v61. Repeat the offer and grouping probes. Run collection after the historical jobs.

```bash
eval "$(section62 9 | sed -n '30,99p')"
eval "$(section62 9 | sed -n '1,28p')"
eval "$(section62 9 | sed -n '/^measure58 .*COUNTS59/,$p')"
```

## Verify saved evidence

On a fresh reproduction only, insert --write after the lone dash to create a manifest. Without it this block verifies saved evidence.

```bash
python3 -IB - <<'VERIFYBUILD62'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v62-build/out'
plan=root/'analysis/v62-plan/out'
z59=root/'analysis/v61-build/out'
control='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673'
old=root/'analysis/v58-build/out'
pin='73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='138168bb0493094d6a1c4b34e2c85d85b20db368'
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
            for k,n in [('bytes',899712),('usable',287)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])

assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899712<900000
before=(root/'agent_v61.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=491
ref=get('verified',plan)
assert ref['candidate']==dict(sha256=pin,bytes=len(candidate)) and ref['selected']=='ABZ'
assert all(digest((plan/k).read_bytes())==v for k,v in ref['inputs'].items())
reach=get('reachability')
assert reach['artifact']==ref['candidate'] and reach['count']==1241
edits=reach['edits']
assert set(edits)=={'CartGate.grants','CartGate.stopped'}
assert b''.join(line for i,line in enumerate(candidate.splitlines(keepends=True),1) if i not in {e['line']for e in edits.values()})==before
run=reach['runs']['source']
assert run==reach['runs']['distribution']
for k,j in run.items():
    relevant=k in ('amount','permit')
    assert j['trace'][0]['name']=='agent_main'
    assert bool(j['orders'])==(k in ('allow','scoped'))
    assert j['result']['final']['decision']==('order' if j['orders'] else 'decline')
    for method in ('grants','stopped'):
        assert any(t['name']==method and t['returned']==(method=='stopped') and t['lines'] and edits['CartGate.'+method]['body']==t['lines'][-1] for t in j['trace'])==relevant
sizes={k:r['n'] for k,r in ref['compared'].items()}
assert sum(sizes.values())==1692 and sum(r['metrics']['calls'][0] for r in ref['compared'].values())==1107
extra=dict(phase=8,causes=9,delayed=16)
assert sum(extra.values())==33
for label in ('source','distribution'):
    o=get('origin-'+label)
    assert o['static_checks_pass'] and o['sha256']==pin and o['bytes']==len(candidate) and not o['team']['unique_unexplained_matches']
    d={}
    for section in ('MATRIX','APPROVAL','DUTY','PRICES','ORIG','FRESH','RETRY','PHASE'):
        sub=get('matches-'+label+'-'+section)
        assert not d.keys()&sub.keys()
        d.update(sub)
    assert set(d)==set(sizes)|set(extra)
    for k,r in d.items():
        assert r==dict(digest=shown(get(k+'-ABZ',plan)),n=sizes.get(k,extra.get(k)),artifact=ref['candidate']),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-ABZ',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    assert get('basket-'+label)==get('basket-ABZ',plan) and len(get('basket-'+label)['rows'])==108
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-ABZ',plan)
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
    assert set(c['audit:index']['changed'])==set(get('controls-source',z59)['audit:index']['changed'])|{'CartGate.stopped','CartGate.grants'}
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
impact={}
for name,n,count in (('delivery62',96,24),('events',48,20),('schedule',8,2),('envelopes',48,8),('lowcontacts',12,4)):
    a=get(name+'-v61')
    b=get(name+'-source')
    assert a['artifact']==dict(bytes=899269,sha256=control) and b['artifact']==ref['candidate']
    assert b==get(name+'-distribution')
    x,y=a['rows'],b['rows']
    assert len(x)==n and x.keys()==y.keys()
    changes={k for k in x if x[k]!=y[k]}
    assert len(changes)==count
    def totals(rows):
        return dict(attempts=sum(len(r['orders']) for r in rows.values()),orders=sum(bool(r['orders']) for r in rows.values()),open=sum(not r['final'] for r in rows.values()),
            passes=sum(r['pass_'] for r in rows.values()),**{f:round(sum(r[f] for r in rows.values()),6) for f in ('steps','messages','calls','cost')})
    impact[name]=dict(rows=n,changes=sorted(changes),before=totals(x),after=totals(y))
    for k,j in y.items():
        i=x[k]
        assert not j['errors'] and not j['overrun'] and (len(j['orders'])<=1 or i==j and len(j['orders'])==2)
        if k not in changes:continue
        family=k.split('/')[1] if '/' in k else k
        if name=='delivery62':
            assert family in ('permit','sum') and i['orders']
            if j['orders']:
                assert '/approve/' in k and len(j['quotes'])==2 and j['quotes'][-1]['data']=={'value':'Yes, proceed.'}
                assert j['orders'][0]>j['quotes'][-1]['step']>i['orders'][0]
                assert str(j['final']['total']) in j['quotes'][-1]['text']
        if name=='events':
            assert family in ('permit','sum') and i['orders'] and not j['orders']
            assert (not j['final'])==k.startswith('finish/')
            if not j['final']:
                stop=y[k.replace('/'+family+'/','/stop/')]
                assert not stop['final'] and stop['actions'][-1]==j['actions'][-1] and j['actions'][-1][1:]==['refuse_request',{},False]
        if name=='schedule':assert k in ('1','3') and not j['orders']
        if name=='envelopes':assert family in ('veto','denial') and not j['orders']
        if name=='lowcontacts':assert 'cannot approve' in k and not j['orders'] and {v for v in i if i[v]!=j[v]}<={'cost','seconds','calls'}
    if name=='delivery62':assert sum(bool(y[k]['orders'])for k in changes)==4
    if name=='lowcontacts':assert all(r['messages']<=int(k.split('/')[1]) for k,r in y.items())
diag=get('profile-source')
assert diag==get('profile-distribution') and diag['artifact']==ref['candidate'] and len(diag['rows'])==20
for key,r in diag['rows'].items():
    points=r['checkpoints']
    assert points and not r['episode']['errors'] and not r['episode']['overrun']
    if key.startswith(('R58-11/late/','R58-11/exit/')):
        d=points[-1]
        assert not d['finished'] and d['left']==8 and d['post']==d['events']+1 and d['result']
    if '/ref/' in key:
        assert all(t['matched'] and t['current'] and t['told'] and not t['consent'] for t in points if 'q' in t)
manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=control,release='hold',submitted=False,paid=False,
    jobs_per_file=191,observations_per_file=18328,matched_per_file=1692,independent=impact,additional_matches_per_file=141,
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],len(manifest['independent']))
VERIFYBUILD62
```

## Compare again and freeze

Commit the verified distribution and study before this command. Run the separate comparison and archive the result once.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v62-build'
lab=Path('/tmp/oro-f4-v1/v62-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150'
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

python3 -IB - <<'FREEZE62'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v62-build'
target=root/'agent_v62.py'
gate=root/'dist/gate-v62.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v62-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=491
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=62,label='Withhold conflicting purchase permission and stop the current approval step'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==62 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE62
```
