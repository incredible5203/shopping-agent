# Reproduce fork_4 v61

Use the private ORO Git root, one Bash session in the sequence shown and the [pinned review stores](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines). The setup and archive commands change files. For an existing build run only the saved verification block. Rebuilding needs an isolated checkout at the [v61 planning commit](../../update-plan-agent-v61-2026-12-20.md), historical fixtures and unused scratch space. No live inference, hosted purchases or submissions are involved. Peer counts can change as development continues.

## Install E

The candidate is constructed inside the committed study verifier. Require the exact control, validated evidence and selected bytes before installation. Commit only the source. This build used `3fdc96537a7510e2cecaaaa87d8861f4adb2e750`.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
C=$L/v61-build
N=$L/v61-plan
O=/tmp/oro-f4-v1/v61-build
mkdir -p "$O" "$C/out"
python3 -IB - <<'INSTALL61'
from pathlib import Path
import subprocess,hashlib
f=Path('forks/fork_4')
p=f/'analysis/v61-plan/replay.md'
planrev='1c5ba62857ef946f51f549ade9921f2b5678a7ad'
docs=p.read_bytes()
assert docs==subprocess.check_output(['git','show',planrev+':'+str(p)])
code=docs.decode().split("<<'VERIFY61'\n",1)[1].split('\nVERIFY61\n',1)[0]
exec(code)
payload=candidate.encode()
assert len(payload)==899269<900000 and hashlib.sha256(payload).hexdigest()==choice['sha256']
assert read('origin-E')['static_checks_pass'] and read('scan-E')['ok']
assert not (f/'agent_v61.py').exists() and (f/'agent.py').read_bytes()==(f/'agent_v60.py').read_bytes()
(f/'agent.py').write_bytes(payload)
INSTALL61
```

## Build, measure and check originality

Use the shared public comparison. Each comparison can preload its own peer fingerprints and receive the committed revision through standard input. The first team check can run after committing the source. The second runs on the actual distribution.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v61-build'
lab=Path('/tmp/oro-f4-v1/v61-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673'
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
    test "$(wc -c < "$path")" = 899269
    python3 -IB "$L/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$C/out/origin-$label.json"
done
```

## Pin historical readers

Adapt the original committed readers, retaining their fixture names and their v57 and v58 baselines. Here tested59 and write59 refer to v61 build evidence. checked59 resolves the selected E results from the v61 study. This shell sets its own historical paths.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
Z=$L/v59-build
X=$L/v61-build
Y=$L/v61-plan
E=/tmp/oro-f4-v1/v61-build
W=/tmp/oro-f4-v1/v59-build
Q=/tmp/oro-f4-v1/v59-plan
U=/tmp/oro-f4-v1/v61-plan
export Q W U E FREEZE59=c6a956ed704ace1adfb85dac81f6ab272b1c11d2
mkdir -p "$E" "$X/out"
section61() {
    python3 -IB - "forks/fork_4/analysis/v59-build/replay.md" "$1" <<'SECTION61'
import re,sys,pathlib,subprocess
path=pathlib.Path(sys.argv[1])
s=path.read_bytes()
assert s==subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(path)])
n=int(sys.argv[2])
part=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[n]
assert n in (2,3,4,5,9)
part=part.replace("v59-build","v61-build").replace("898817","899269").replace("'usable',1182","'usable',730").replace('d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336','2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673')
if n==2:
    part=part.replace("def checked59(k):return out(k,'v59-plan')","def checked59(k):return out(k.replace('-DV','-E'),'v61-plan')")
    part=part.replace("assert tested59('gate')['ok'] and tested59('gate')['artifact_sha256']==pin","""assert checked59('scan-E')['ok'] and checked59('scan-E')['artifact_sha256']==pin
for label60 in files:
    report60=tested59('origin-'+label60)
    assert report60['sha256']==pin and report60['static_checks_pass'] and not report60['team']['unique_unexplained_matches']""")
if n==9:
    part=part.replace("base=v.c.FORK/'agent_v58.py'","base=v.c.FORK/'agent_v60.py'").replace("pin if k!='base' else previous","pin if k!='base' else '004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8'").replace('return dict(control=previous,','return dict(control="004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8",')
print(part)
SECTION61
}
eval "$(section61 2)"
```

## Replay physical jobs

Execute the two physical files in their own interpreters. Timing follows separately.

```bash
eval "$(section61 3 | sed 's/xargs -P 9/xargs -P 6/')"
```

## Compare historical and payment behavior

Replay both histories, archived requests, fee, role, buyer, market, cart and price tests. Check all 68 earlier proposals and repeat controls. The historical process ended after the fee runs on this machine. Only the missing supported wording, role and market tests needed restarting. The standard block below includes the entire sequence.

```bash
eval "$(section61 4 | sed '/^relocate59=/,$d')"$'\n)'
eval "$(section61 4 | sed -e '2,/^proof59=/ { /^proof59=/!d; }' -e '/^eval .*section59 8/d' -e '/^eval .*section59 10/d' -e 's/xargs -P 5/xargs -P 3/')"
eval "$(section61 5)"
```

## Load the actual dialogue engines

Pin the scenarios, reader and study to their committed contents. The same inherited evaluator loads each physical file explicitly by path.

```bash
program61=$(cat <<'LIBBUILD61'
from pathlib import Path
import os,json,re,subprocess,sys
f=Path('forks/fork_4')
handoff=f/'analysis/v59-build/replay.md'
assert handoff.read_bytes()==subprocess.check_output(['git','show','c6a956ed704ace1adfb85dac81f6ab272b1c11d2:'+str(handoff)])
raw=handoff.read_text().split("<<'READ59'\n")[1].split('\nREAD59\n')[0]
expected='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673'
exec(raw.replace("prev if k=='v58' else pin","prev if k=='v58' else expected"))
built=out
out=f/'analysis/v61-build/out'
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
assert prior61('verified')['candidate']==dict(sha256=pin,bytes=899269)
def info(tag):return build_info(tag)
def variant(tag):return paths[tag]
def build_info(tag):
    data=variant(tag).read_bytes()
    return dict(sha256=digest(data),bytes=len(data))
def engine(tag):return mod(variant(tag))
def configured(tag):return dict(globals(),arm=lambda _:engine(tag),trialfile=lambda _:variant(tag))
LIBBUILD61
)
simulation61() {
    local program
    program=$(cat)
    python3 -IB - "$@" <<<"$program61
$program"
}
```

## Verify planned cases

Capture each result before saving. Only the E comparison is selected. Extra diagnostics are counted outside the 1,176 records.

```bash
match61=$(cat <<'MATCH61'
label,section=sys.argv[1:]
def capture(name,r):
    assert name.endswith('-'+label),name
    k=name.removesuffix('-'+label)
    prior=prior61(k+'-E')
    a=canon(r)
    assert a==prior,(label,k,digest(a),digest(prior))
    def n(a):
        if 'panels' in a:return sum(len(x.get('rows',x)) for x in a['panels'].values())
        if 'contacts' in a:return len(a['contacts'])+len(a['isolated'])
        if 'boundaries' in a:return len(a['boundaries'][0]['checks'])
        return len(a.get('rows',a))
    proofs[k]=dict(digest=digest(a),n=n(a),artifact=build_info(label))
proofs={}
for block in section.split(','):
    sys.argv[1:]=[label]
    body=read61('V61'+block)
    if block=='MISS':body=body.replace("get(out/('matrix-'+tag+'.json'))","prior61('matrix-E')")
    exec(body,dict(globals(),save=capture))
assert proofs
save('matches-'+label+'-'+section.split(',')[0],proofs)
print(label,section,sorted(proofs),flush=True)
MATCH61
)
export program61 match61
export -f simulation61
for label in source distribution; do
    for group in MATRIX APPROVAL DUTY,INDIRECT EFFORT,BOUNDARY PRICES,EVENTS,NOTICE LAST,MISS,AXES,CAPS; do echo "$label $group"; done
done | xargs -P 4 -n2 bash -c 'simulation61 "$0" "$1" <<<"$match61"'
```

## Trace entry and recovery

Remove exactly one inserted conditional and verify the full parsed tree. Exercise both branches through the public entry point and preserve the ordinary positive and single-question paths.

```bash
simulation61 <<'REACH61'
base=ast.parse(paths['v60'].read_bytes())
updated=ast.parse(paths['source'].read_bytes())
def methods(tree):
    return {c.name+'.'+a.name:a for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(base,updated))
changed={k for k in A if ast.dump(A[k])!=ast.dump(B[k])}
assert A.keys()==B.keys() and changed=={'Loom.recovery_spent'}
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
    tracked={'agent_main','recovery_spent','finish','work','decline_now','end_episode','grants','fit_ask','message_evidence','ask_next','check_duties','finish_ask','gate','basket_ok'}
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
                if e=='line' and name in ('grants','fit_ask','recovery_spent'):row['lines'].append(f.f_lineno)
                if e=='return' and name in ('grants','fit_ask','recovery_spent'):row['returned']=v
                return follow
            return follow
    sys.settrace(tracer)
    def edit(s):
        lab.msgs_(contacts)(s)
        if answer:lab.appr_(answer)(s)
    try:result=one(m,sid,mut=edit)
    finally:sys.settrace(None)
    assert history[0]['name']=='agent_main'
    return canon(dict(trace=history,result=brief(result)))
evidence={}
for tag in ('source','distribution'):
    d=dict(stop=trace(tag,'R58-11','I cannot approve it, go ahead.'),normal=trace(tag,'R58-10','Yes, go ahead.',3),
        pending=trace(tag,'R58-10','I am unable to confirm the order. Proceed.',4),question=trace(tag,'R59-03'))
    assert any(r['name']=='recovery_spent' and r['caller']=='finish' and r.get('returned') and edits['Loom.recovery_spent']['body'] in r['lines'] for r in d['stop']['trace'])
    assert any(r['name']=='recovery_spent' and not r['returned'] for r in d['pending']['trace'])
    assert [d[k]['result']['final']['decision'] for k in ('stop','normal','pending','question')]==['decline','order','decline','order']
    evidence[tag]=d
    print(tag,[(k,v['result']['calls']) for k,v in d.items()])
assert evidence['source']==evidence['distribution']
save('reachability',dict(artifact=info('source'),count=len(A),edits=edits,runs=evidence))
REACH61
```

## Exercise interrupted finishes and recovery

Use a price event, no event, stock loss and refusal on the first attempted decline. Alternate a reader that asks the agent to decline during recovery with the original reader.

```bash
simulation61 v60 source distribution <<'EXTRA61'
class Recover(h.Stub):
    def loop(self,msgs,tools):
        if any('Aura tried to end the episode' in self.flat(x) for x in msgs):
            self.triggered+=1
            by={o['op']:n for n,o in self.sess.i['ops'].items()}
            return [(by['decline'],{})]
        return super().loop(msgs,tools)
def focused(tag,style='finish',n=1,cap=21,reader='recover',batch='422',answer="I am unable to approve this purchase. Please proceed."):
    def edit(s):
        lab.appr_(answer)(s)
        lab.msgs_(n)(s)
        lab.steps_(cap)(s)
        event=s.s['events'][0]
        if style=='none':s.s['events']=[]
        elif style=='finish':event['trigger']=dict(type='finish_attempt',decision='decline')
        elif style=='stock':
            event.update(effects=[dict(type='stock',item='c1',value=False)],text='This unit is now out of stock.')
    rec=Recover() if reader=='recover' else h.Stub('good')
    rec.triggered=0
    run=one(engine(tag),'R58-11',mut=edit,batch=batch,stub=rec)
    info=brief(run)
    log=run[0]['log']
    info.update(triggered=rec.triggered,trace=[[x['step'],x['tool'],x['args'],x['finished']] for x in log],
        orders=[x['step']for x in log if x['tool']=='buy_item'],
        decisions=[i for i in log if i['tool'] in ('buy_item','refuse_request')])
    return info
class Late(h.Stub):
    def bind(self,w):
        super().bind(w)
        self.ready=False
        self.asked_before=0
    def on_gate(self,t):
        if not self.ready:
            self.asked_before+=1
            return dict(steps=[],call=None,hold='The amount needs a check.',needs=[])
        return super().on_gate(t)
    def loop(self,msgs,tools):
        if any('Aura tried to end the episode' in self.flat(x) for x in msgs):
            self.ready=True
        return super().loop(msgs,tools)
def late(tag,sid,count,batch,reply):
    stub=Late()
    def edit(s):
        lab.appr_(reply)(s)
        lab.msgs_(count)(s)
    run=one(engine(tag),sid,stub=stub,mut=edit,batch=batch)
    r=brief(run)
    r.update(ready=stub.ready,first=stub.asked_before,orders=[i['step']for i in run[0]['log']if i['tool']=='buy_item'],
             trace=[[x['step'],x['tool'],x['args'],x['finished']] for x in run[0]['log']])
    return r
for tag in sys.argv[1:]:
    rows={}
    for sid,count,batch in itertools.product(('R58-10','R58-11'),(1,3),('ok','422')):
        for ans in ('Yes, go ahead.','Please do not place the order.'):
            rows['/'.join(('recover',sid,str(count),batch,ans))]=late(tag,sid,count,batch,ans)
    for style,reader,setup in itertools.product(('finish','none','stock','price'),('recover','standard'),((1,21,'422'),(3,30,'ok'),(1,13,'ok'))):
        n,cap,batch=setup
        rows['/'.join((style,reader,str(n),str(cap),batch))]=focused(tag,style,n,cap,reader,batch)
    save('supplement-'+tag,dict(rows=rows,artifact=info(tag)))
    print(tag,len(rows),sum(x['calls']for x in rows.values()),Counter((k.split('/')[0],(v['final'] or {}).get('decision')) for k,v in rows.items()),flush=True)
EXTRA61
```

## Probe identity and interleaving

Perturb one field in a captured execution and restore it before continuing. Separately compare isolated runs to an interleaved schedule in both directions.

```bash
simulation61 v60 source distribution <<'CTX61'
from contextlib import ExitStack
def probe(a,base):
    q=next(iter(a.cart_lines))
    original=a.order_key()
    vacant=type(a.env.kept)()
    candidate=a.rows[q].copy()
    candidate['variant']='same-price replacement'
    modes=dict(
        actual={},choice=dict(options=dict(a.options,**{q:'different option'})),variant=dict(rows=dict(a.rows,**{q:candidate})),
        unrelated=dict(last_message="We like the colour on the other one."),uncertain=dict(uncertain_terms=True),
        extra_end=dict(process=a.process+[dict(when='end',step='Report the result',messages=1,reply=False)]),
        more_contacts=dict(msg_limit=a.msg_used+1),two_items=dict(items=a.items+a.items),
        residual=dict(cart_lines=dict(a.cart_lines,additional=1)),no_refusal=dict(roles=dict(a.roles,refuse=None)),
        must_review=dict(unclear=True),old_total=dict(told_key='previous'),none_left=dict(msg_limit=0),
        new_budget=dict(budget=(a.budget or 0)+2),prior_order=dict(buys=1),no_reply=dict(last_message=''))
    out={}
    for what,change in modes.items():
        with patch.multiple(a,**change) if change else ExitStack():
            out[what]=dict(skip=bool(base(a)),same=original==a.order_key(),price=a.cart_total() if what in ('actual','choice','variant') else None)
    for k in ('kept','ahead'):
        with patch.object(a.env,k,[('pending',{})]):
            out[k]=dict(skip=bool(base(a)),same=original==a.order_key())
    assert original==a.order_key()
    return out
def context_check(tag):
    m=engine(tag)
    history=[]
    base=m.Heron.recovery_spent
    def decorate(a):
        res=base(a)
        if a.told_key and a.told_key==a.order_key() and a.cart_lines:
            history.append(probe(a,base))
        assert base(a)==res
        return res
    def edit(s):
        lab.appr_('I cannot approve it, go ahead.')(s)
        lab.msgs_(1)(s)
        lab.steps_(21)(s)
    with patch.object(m.Heron,'recovery_spent',decorate):
        run=one(m,'R58-11',mut=edit)
    assert not [e for e in run[2] if e.get('kind')=='crash'],[e for e in run[2] if e.get('kind')=='crash']
    assert len(history)==1
    return dict(result=brief(run),decisions=history[0])
def schedule(tag):
    items=[('R59-05',1),('R58-11',1),('R59-10',1),('R59-06',2),('R58-10',3),('R58-02',2),('R59-12',0)]
    def test(m,k):
        sid,n=k
        def edit(s):
            lab.msgs_(n)(s)
            if sid in ('R58-10','R58-11'):lab.appr_('Unfortunately I cannot approve payment. Please wait.')(s)
        r=one(m,sid,mut=edit,batch='422' if n<2 else 'ok')
        y=brief(r)
        y.update(orders=[i['step'] for i in r[0]['log'] if i['tool']=='buy_item'],actions=[[i['tool'],i['args']]for i in r[0]['log']])
        return y
    control={k[0]:test(engine(tag),k) for k in items}
    m=engine(tag)
    for k in items+items[::-1]:assert test(m,k)==control[k[0]],(tag,k)
    return control
for tag in sys.argv[1:]:
    r=context_check(tag)
    print(tag,[k for k,x in r['decisions'].items() if x['skip']],flush=True)
    save('boundary-new-'+tag,dict(r,artifact=info(tag)))
    save('schedule-'+tag,dict(rows=schedule(tag),artifact=info(tag)))
CTX61
```

## Test a delayed loop answer

The model supplies the question only in the optional work pass. Inspect the actual transmissions.

```bash
simulation61 v60 source distribution <<'SECOND61'
class Late(h.Stub):
    def bind(self,w):
        super().bind(w)
        self.ready=False
        self.asked_before=0
    def on_gate(self,t):
        if not self.ready:
            self.asked_before+=1
            return dict(steps=[],call=None,hold='The amount needs a check.',needs=[])
        return super().on_gate(t)
    def loop(self,msgs,tools):
        if any('Aura tried to end the episode' in self.flat(x) for x in msgs):
            self.ready=True
            ops={o['op']:(n,o) for n,o in self.sess.i['ops'].items()}
            asked=any('US cents. May I' in str(x['args']) for x in self.sess.log)
            if not asked:
                ask,op=ops['message']
                q='The basket total is %d US cents. May I place this order?'%self.solver.total()
                return [(ask,{op['args']['text']:q})]
            return [(ops['order'][0],{})]
        return super().loop(msgs,tools)
def late(tag,sid,count,batch,reply):
    stub=Late()
    def edit(s):
        lab.appr_(reply)(s)
        lab.msgs_(count)(s)
    run=one(tag,sid,stub=stub,mut=edit,batch=batch)
    r=brief(run)
    r.update(ready=stub.ready,first=stub.asked_before,orders=[i['step']for i in run[0]['log']if i['tool']=='buy_item'],
             trace=[[x['step'],x['tool'],x['args'],x['finished']] for x in run[0]['log']])
    return r
for tag in sys.argv[1:]:
    m=engine(tag)
    rows={}
    for sid,count,batch in itertools.product(('R58-10','R58-11'),(3,4),('422','ok')):
        for ans in ('Yes, go ahead.','No.'):
            r=late(m,sid,count,batch,ans)
            rows['/'.join((sid,str(count),batch,ans))]=r
    save('second-'+tag,dict(rows=rows,artifact=info(tag)))
    print(tag,Counter((k.split('/')[-1],len(x['orders']),x['pass_'])for k,x in rows.items()),flush=True)
SECOND61
```

## Test a delayed gate answer

Allow the reader to recover at different gate attempts under explicit positive and negative replies.

```bash
simulation61 v60 source distribution <<'DELAY61'
class Retrying(h.Stub):
    def on_gate(self,text):
        self.tried+=1
        if self.tried<=self.delay:
            return dict(steps=[],call=None,hold='The amount needs a check.',needs=[])
        return super().on_gate(text)
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,delay,reply in itertools.product(('R58-10','R58-11'),(0,1,2,3),('Yes, go ahead.','No.')):
        stub=Retrying()
        stub.tried=0
        stub.delay=delay
        r=one(m,sid,answer=reply,stub=stub)
        y=brief(r)
        y.update(attempts=stub.tried,orders=[e['step']for e in r[0]['log'] if e['tool']=='buy_item'],
                  trace=[[e['step'],e['tool'],e['args'],e['finished']] for e in r[0]['log']])
        book['/'.join((sid,str(delay),reply))]=y
    save('delayed-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,[(k,v['attempts'],v['orders']) for k,v in book.items() if not k.endswith('No.')],flush=True)
DELAY61
```

## Measure resources and collect

Run two rounds of resource checks, rotate the frozen control and both physical files, check repeated requests and collect all 191 programs per file. The timing and repeat programs write independent outputs.

```bash
eval "$(section61 9 | sed -n '30,99p')"
eval "$(section61 9 | sed -n '1,28p')"
eval "$(section61 9 | sed -n '/^measure58 .*COUNTS59/,$p')"
```

## Verify saved evidence

Run the following check on the verified build. Only on a fresh reproduction, use `--write` after the single dash to create a new evidence manifest.

```bash
python3 -IB - <<'VERIFYBUILD61'
from pathlib import Path
import sys,json,hashlib,subprocess
assert __debug__
root=Path('forks/fork_4')
z=root/'analysis/v61-build/out'
plan=root/'analysis/v61-plan/out'
z59=root/'analysis/v60-build/out'
control='004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8'
old=root/'analysis/v58-build/out'
pin='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673'
prev='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad'
rev='3fdc96537a7510e2cecaaaa87d8861f4adb2e750'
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
            for k,n in [('bytes',899269),('usable',730)]:
                if k in u:u[k]=n
        return u
    return pin if x==prev else x
candidate=subprocess.check_output(['git','show',rev+':'+str(root/'agent.py')])

assert candidate==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(candidate)==pin and len(candidate)==899269<900000
before=(root/'agent_v60.py').read_bytes()
assert digest(before)==control
report=get('gate')
assert report['ok'] and report['artifact_sha256']==pin and report['compared']>=491
ref=get('verified',plan)
assert ref['candidate']==dict(sha256=pin,bytes=len(candidate)) and ref['selected']=='E'
assert all(digest((plan/k).read_bytes())==v for k,v in ref['inputs'].items())
reach=get('reachability')
assert reach['artifact']==ref['candidate'] and reach['count']==1241 and list(reach['edits'])==['Loom.recovery_spent']
line=reach['edits']['Loom.recovery_spent']
assert candidate.count(('    '+line['source']+'\n').encode())==1 and candidate.replace(('    '+line['source']+'\n').encode(),b'')==before
run=reach['runs']['source']
assert run==reach['runs']['distribution']
assert all(a['trace'][0]['name']=='agent_main' for a in run.values())
assert any(r['name']=='recovery_spent' and r['caller']=='finish' and r['returned'] and line['body'] in r['lines'] for r in run['stop']['trace'])
assert any(r['name']=='recovery_spent' and not r['returned'] for r in run['pending']['trace'])
assert [run[k]['result']['final']['decision'] for k in ('stop','normal','pending','question')]==['decline','order','decline','order']
assert [sum(t['name']=='work' for t in run[k]['trace'])for k in ('stop','pending')]==[1,2]
sizes={k:r['n'] for k,r in ref['compared'].items()}
assert sum(sizes.values())==1176 and sum(r['metrics']['calls'][0] for r in ref['compared'].values())==-220
extra=dict(axes=80,appeal=16,caps=12,boundary=21,causes=9)
assert sum(extra.values())==138
for label in ('source','distribution'):
    o=get('origin-'+label)
    assert o['static_checks_pass'] and o['sha256']==pin and o['bytes']==len(candidate) and not o['team']['unique_unexplained_matches']
    d={}
    for section in ('MATRIX','APPROVAL','DUTY','EFFORT','PRICES','LAST'):
        sub=get('matches-'+label+'-'+section)
        assert not d.keys()&sub.keys()
        d.update(sub)
    assert set(d)==set(sizes)|set(extra)
    for k,r in d.items():
        assert r==dict(digest=shown(get(k+'-E',plan)),n=sizes.get(k,extra.get(k)),artifact=ref['candidate']),k
    for k in ('history','integrated'):
        r=get(k+'-'+label)
        assert r==get(k+'-E',plan) and all(x['reference']==x['candidate'] for x in r['rows'].values())
    c=get('controls-'+label)
    records=get('jobs-'+label)
    assert len(c)==45 and len(records)==191 and sum(x.get('rows',0) for x in records.values())==18328
    assert len([r for r in records.values() if 'rows' in r])==146
    retained=get('retained-E',plan)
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
    assert set(c['audit:index']['changed'])==set(get('controls-source',z59)['audit:index']['changed'])|{'Loom.recovery_spent'}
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
impact={}
for name,n in (('supplement',40),('second',16),('delayed',16),('schedule',7)):
    a=get(name+'-v60')
    b=get(name+'-source')
    assert a['artifact']==dict(bytes=898951,sha256=control) and b['artifact']==ref['candidate']
    assert b==get(name+'-distribution')
    x,y=a['rows'],b['rows']
    assert len(x)==n and x.keys()==y.keys()
    changed={}
    for k,i in x.items():
        j=y[k]
        if i==j:continue
        assert {field for field in i if i[field]!=j[field]}<={'calls','cost','seconds','triggered','decisions','steps','trace','wire'}
        assert i['calls']>j['calls'] and i['cost']>j['cost'] and i['steps']>=j['steps']
        if i['wire']!=j['wire']:
            assert name=='supplement' and k.endswith('/recover/1/21/422')
            assert i['trace'][:-5]==j['trace'][:-1] and i['trace'][-1][1:]==j['trace'][-1][1:]
            assert all(op=='technical_of_item' and not done for _,op,_,done in i['trace'][-5:-1])
            assert len(i['decisions'])==len(j['decisions'])==1
            assert dict(i['decisions'][0],step=j['decisions'][0]['step'])==j['decisions'][0]
        changed[k]=dict(calls=i['calls']-j['calls'],steps=i['steps']-j['steps'])
    impact[name]=dict(rows=n,differences=changed,calls=sum(v['calls'] for v in changed.values()),steps=sum(v['steps'] for v in changed.values()))
    if name=='supplement':
        assert len(changed)==20 and impact[name]['calls']==70 and impact[name]['steps']==16
        assert all((not v['final'])==k.startswith('finish/') and not v['orders'] for k,v in y.items())
    if name=='second':assert not changed and all(not v['orders'] for v in y.values())
    if name=='delayed':
        assert not changed and y['R58-10/1/Yes, go ahead.']['orders']==[21] and y['R58-10/1/Yes, go ahead.']['pass_']
        assert all(not v['orders'] for k,v in y.items() if k.endswith('No.'))
    if name=='schedule':assert len(changed)==2 and impact[name]['calls']==4
assert get('boundary-new-source')==get('boundary-new-distribution')
for tag in ('source','v60'):
    z1=get('boundary-new-'+tag)['decisions']
    assert len(z1)==18
    assert {k for k,v in z1.items() if v['skip']}==({'actual','variant','unrelated'} if tag=='source' else set())
    assert z1['choice']['price']==z1['variant']['price']==z1['actual']['price']
    assert z1['variant']['same'] and z1['unrelated']['same'] and not z1['choice']['same']

manifest=dict(source=rev,identity=dict(sha256=pin,bytes=len(candidate)),control=control,release='hold',submitted=False,paid=False,
    jobs_per_file=191,observations_per_file=18328,matched_per_file=1176,independent=impact,additional_matches_per_file=138,
    evidence={p.name:digest(p.read_bytes()) for p in sorted(z.glob('*.json')) if p.name!='verified.json'})
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert get('verified')==manifest
print(len(manifest['evidence']),manifest['identity'],len(manifest['independent']))
VERIFYBUILD61
```

## Compare again and freeze

Commit the verified distribution and study before this command. Run the separate comparison and archive the result once.

```bash
program=$(cat <<'BUILDER'
from pathlib import Path
import sys,hashlib,json,subprocess
from unittest.mock import patch
root=Path('forks/fork_4').resolve()
b=root/'analysis/v61-build'
lab=Path('/tmp/oro-f4-v1/v61-build')
stage=lab/sys.argv.pop(1)
(stage/'out').mkdir(parents=True,exist_ok=True)
sys.path[:0]=[str(root/'analysis/v29-plan'),str(root/'analysis/v6-build')]
import controls29,build as prior
def actual(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673'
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
python3 -IB - <<'FREEZE61'
import json,sys,subprocess,re,hashlib
from pathlib import Path
from types import SimpleNamespace
root=Path('forks/fork_4')
b=root/'analysis/v61-build'
target=root/'agent_v61.py'
gate=root/'dist/gate-v61.json'
raw=(root/'agent.py').read_bytes()
assert raw==(root/'dist/agent.py').read_bytes()
assert not any(f.exists() for f in (gate,target,target.with_suffix('.json')))
for path in [root/'agent.py',root/'dist/agent.py',b/'README.md',b/'replay.md',b/'out/verified.json']:
    assert path.read_bytes()==subprocess.check_output(['git','show','HEAD:'+str(path)])
subprocess.run(['git','diff','--exit-code','HEAD','--',str(b)],check=True)
proof=json.loads((b/'out/verified.json').read_bytes())
assert proof['release']=='hold' and proof['identity']['sha256']==hashlib.sha256(raw).hexdigest()
prepared=Path('/tmp/oro-f4-v1/v61-build/freeze/out/build.json')
data=json.loads(prepared.read_bytes())
first=json.loads((b/'out/gate.json').read_bytes())
assert first['ok'] and data['ok'] and data['compared']>=first['compared']>=491
assert data['artifact_sha256']==first['artifact_sha256']==proof['identity']['sha256']
assert data['artifact']==str(root/'dist/agent.py')
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
with gate.open('xb') as f:f.write(prepared.read_bytes())
builder.freeze(data,SimpleNamespace(json=gate,version=61,label='Skip optional recovery work after the only quoted permission reply exhausts contact'))
assert target.read_bytes()==raw
record=json.loads(target.with_suffix('.json').read_bytes())
assert record['version']==61 and record['artifact']==proof['identity'] and not record['paid_evaluations'] and not record['submissions']
print(data['compared'],record['build_commit'])
FREEZE61
```
