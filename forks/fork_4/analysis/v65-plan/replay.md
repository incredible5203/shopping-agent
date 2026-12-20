# Reproduce fork_4 planning after v64

Work in a disposable checkout of this repository at the planning commit. Use Bash, Python 3 and the offline tools from [v64](../v64-build/replay.md). Start with an empty scratch subdirectory at `/tmp/oro-f4-v1/v65-plan` and the existing shared fixture dependencies. This is a sequence for the repository root. Retain the same shell and use each fenced block in order. The historical commands evaluate only locally pinned fixtures. There is no network inference, submission or release step here.

The checked-in output is the observed run, including failed alternatives. Replay can replace these records in the disposable checkout. A changing peer inventory requires a separate scan record. The final block verifies the existing manifest by default. To regenerate it in a fresh checkout after inspecting any differences, insert `--write` directly after the standalone dash of that block. The archive, working source and distribution must stay at the v64 hash. Test files are outside all three paths.

## Construct trial files

A, B and D share the exact receipt predicates at separate use sites. C is A+B and M is A+B+D. The other suffixes vary the treatment of historical and possible live fields. F loads only one method in memory for isolation.

```bash
set -euo pipefail
export FREEZE64=621a50de3f583954fbd717a87f8e7b900bde1324
export T5=/tmp/oro-f4-v1/v65-plan
F=forks/fork_4
L=$F/analysis
Z5=$L/v65-plan
mkdir -p "$T5" "$Z5/out"
build64part() {
 python3 -IB - "$1" <<'B4PART'
import pathlib,sys,subprocess,re,os
p=pathlib.Path('forks/fork_4/analysis/v64-build/replay.md')
s=p.read_bytes()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE64']+':'+str(p)])
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s.decode(),re.S)[int(sys.argv[1])])
B4PART
}
eval "$(build64part 4)"
program63="$program63
$(cat <<'LIB65'
archive64=f/'analysis/v64-build'
book64=getdocs(archive64/'replay.md',os.environ['FREEZE64'])
def loadbuild64(name):return book64.split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
def built64(k):return get(archive64/'out'/(k+'.json'))
paths['v64']=f/'agent_v64.py'
src64=paths['v64'].read_text()
assert src64==paths['source'].read_text()==paths['distribution'].read_text()
assert info('v64')==get(f/'agent_v64.json')['artifact']==built64('verified')['identity']
out=f/'analysis/v65-plan/out'
lab65=Path(os.environ['T5'])
def make65(kind):
    s=src64
    def once(a,b):
        nonlocal s
        assert s.count(a)==1,a
        s=s.replace(a,b)
    if kind=='v64':return s
    stage,policy=kind[0],kind[1:]
    assert stage in ('A','B','C','D','M','F')
    if stage in 'ACM':
        once("""current=(direct or set(data)=={'step','observation','finished','replayed'} and data.get('replayed') is False
          and data['finished'] is False and type(data['step']) is int)""","current=direct or self.wire_reply(data)")
    if stage in 'BCM':
        once("""and delivery.get('replayed') is False and delivery.get('finished') is False and type(delivery.get('step'))==int
        and set(delivery)=={'step','observation','finished','replayed'} and delivery['step']==self.step""","and self.wire_reply(delivery) and delivery['step']==self.step")
    if stage in 'DM':
        once("""set(data) in({'step','observation','finished'},{'step','observation','finished','replayed'})
        and data.get('replayed',False) is False and data['finished'] is False
        and type(data['step']) is int and data['step']==self.step==len(self.step_rows)""","""(self.direct_result(data) or self.wire_reply(data)) and data['step']==self.step==len(self.step_rows)""")
    if not policy:return s
    phrase="r'(?:archived|prior|old|previous|historical|cached|past)[_ -]?(?:response|reply|answer|value)'"
    cond=s[s.index("if isinstance(obs,dict) and len(owners:="):].splitlines()[0]
    assert phrase in cond
    old=f"if isinstance(obs,dict) and (past:={{k for k in obs if re.fullmatch({phrase},k,re.I)}})"
    channel="r'(?:(?:current|actual|live|new|active|shopper|user|buyer|client|customer|member)[_ -]?)?(?:response|reply|answer|value)'"
    if policy in ('R','T'):
        channel=channel.replace('member','member|visitor|guest|purchaser|consumer')
        new=f"if isinstance(obs,dict) and any(re.fullmatch({phrase},k,re.I) for k in obs) and (\n        not (live:=[x for k,v in obs.items() if (k=='message' or re.fullmatch("+channel+",k,re.I)) for x in parts(v)])\n        or not all(isinstance(v,str) and self.grants(v,text) for v in live)):"
        if policy=='T':new+="\n          if current and delivery and(direct or self.read_reply(delivery)) and delivery['step']==self.step and any(type(v)==str and re.fullmatch(cancel_text,v.strip().replace(\"’\",\"'\"),re.I) for v in live):self.cancel_at=self.msg_used"
    elif policy=='H':new=old+':'
    else:
        test=f're.fullmatch({channel},k,re.I)'
        select='k not in past and '+test
        if policy=='S':select="k not in past and re.search('response|reply|answer|value',k,re.I)"
        if policy=='J':select="k not in past and isinstance(v,str)"
        independent="not isinstance(live[0],str) or not self.grants(live[0],text)"
        if policy=='E':independent='live[0]!=words'
        assert policy in ('S','J','E','P')
        new=old+" and (\n        len(live:=[v for k,v in obs.items() if "+select+"])!=1\n        or "+independent+"):"
    once(cond,new)
    return s
def variant(tag):
    if tag in paths:return paths[tag]
    p=lab65/('case-'+tag+'.py')
    data=make65(tag).encode()
    assert len(data)<900000
    if not p.exists():
        compile(data,str(p),'exec')
        p.write_bytes(data)
    assert p.read_bytes()==data
    return p
LIB65
)"
export program63
simulation63 <<'ARMS65'
assert all(digest((archive64/'out'/k).read_bytes())==v for k,v in built64('verified')['evidence'].items())
arms='v64 A B C CH CS CJ CE CP D M MR MT'.split()
variants={tag:info(tag) for tag in arms}
assert len({r['sha256']for r in variants.values()})==len(arms)
save('variants',variants)
print(variants)
ARMS65
setup65=$(cat <<'AT64'
from pathlib import Path
import re,sys,os,subprocess
text=Path('forks/fork_4/analysis/v64-plan/replay.md').read_bytes()
assert text==subprocess.check_output(['git','show',os.environ['PLANNED64']+':forks/fork_4/analysis/v64-plan/replay.md'])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",text.decode(),re.S)[int(sys.argv[1])]
s=s.replace("v63-build/replay.md","v64-build/replay.md").replace("os.environ['FREEZE63']","os.environ['FREEZE64']")
s=s.replace("v64-plan/out","v65-plan/out").replace("os.environ['T4']","os.environ['T5']").replace('$T4/','$T5/')
tag,sha,n=sys.argv[2:]
s=s.replace("DX",tag).replace("b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284","df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0").replace("sha256='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0',bytes=899992",f"sha256='{sha}',bytes={n}")
print(s)
AT64
)
step65() {
  local sec="$1" label="$2"
  local p="$T5/case-$label.py"
  python3 -IB -c "$setup65" "$sec" "$label" "$(sha256sum "$p"|cut -d' ' -f1)" "$(wc -c < "$p")"
}
simulation63 <<'STUDY65'
exec(read64('GRAPH64').replace('ast.parse(src63)','ast.parse(src64)').replace('[2346,2354,2360]','[2345,2353,2359]').replace("origin=info('v63')","origin=info('v64')"))
STUDY65
```

## Check both screened candidates locally

The builder uses a temporary destination. The long-lived worker process indexes peers once and checks for changes before reuse. These commands do not update a frozen archive.

```bash
python3 -IB "$L/v1-build/originality.py" "$T5/case-CP.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$Z5/out/origin-CP.json"
python3 -IB "$L/v1-build/originality.py" "$T5/case-MT.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$Z5/out/origin-MT.json"
program=$(cat <<'CHECK_PEERS'
from pathlib import Path
import runpy,sys,json,hashlib,tempfile
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
root=Path('forks/fork_4/analysis').resolve()
sys.path.insert(0,str(root/'v29-plan'))
import controls29 as c
api=runpy.run_path(str(root/'v9-plan/scan.py'))
prior=api['prior']
builder=prior.builder
setup=builder.use_line
setup('fork_4')
working=builder.SOURCE,builder.DIST
pin='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=8) as pool:
    jobs={p:pool.submit(c.stable_peer,p) for p in sorted(peers,key=lambda p:p.stat().st_size if p.is_file() else 0,reverse=True)}
    def features(path):
        if path not in jobs:return prior.features(path)
        before,fp=jobs[path].result()
        return fp if hashlib.sha256(path.read_bytes()).digest()==before else prior.features(path)
    while True:
        line=input('trial label and sha256, or done: ').strip()
        if line=='done':break
        arm,trial=line.split()
        assert arm.isalpha()
        src=Path('/tmp/oro-f4-v1/v65-plan')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v64.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v65-plan',prefix='current-scan-') as tmp:
            report=src.with_name(arm+'-gate.json')
            probe=Path(tmp)/'agent.py'
            def use_trial(label):
                setup(label)
                assert label=='fork_4'
                builder.SOURCE=src
                builder.DIST=probe
            args=[str(builder.__file__),'--line','fork_4','--all-public','--json',str(report)]
            with patch.object(builder,'use_line',use_trial),patch.object(builder,'features',features),patch.object(sys,'argv',args):
                builder.main()
            g=prior.read(report)
            assert g['ok'] and g['artifact_sha256']==trial and probe.read_bytes()==src.read_bytes()
            assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
            del g['artifact']
            g.update(disposable=True,arm=arm)
            (root/'v65-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)

python3 -IB -c "$program" <<'SCAN65'
CP 629fc824e8e288f95994f32504223ce8c70c0db56f2a5964bcc9325a43183f65
MT 6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33
done
SCAN65
```

## Receipt formulas and actual callers

Inspect the caller and the exact predicate independently. Test the order-total alias, live field review and the confirmation path. The confirmation probe sets a pre-existing key and stops before a purchase.

```bash
(
export -f build64part
export -f simulation63
simulation63 v64 A B C CP <<'ORDINAL65'
from itertools import product,combinations
def receipt_samples():
    for step,finished,replayed,obs,add in product((1,True,False,1.0,0,-1,'1',None),[False,0,None,1,True,'false'],[False,True,'false',None,0,1],[None,{}, {'item':'1'},[42]],(False,True)):
        v=dict(step=step,observation=obs,finished=finished,replayed=replayed)
        if add:v['error']=False
        yield v
    exact=dict(step=5,observation={},finished=False,replayed=False)
    for count in range(4):
        for keep in combinations(exact,count):
            yield {k:exact[k] for k in keep}
def slices(tree):
    return {c.name+'.'+a.name:a for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
reference=slices(ast.parse(src64))
methods=['Runtime.act','CartGate.message_evidence']
def check(t):
    m=engine(t)
    subject=object.__new__(m.Heron)
    subject.env=type('Stamp',(),{'step':1})()
    nodes=slices(ast.parse(variant(t).read_bytes()))
    diff={k for k in nodes if ast.dump(nodes[k])!=ast.dump(reference[k])}
    assert diff=={'v64':set(),'A':{methods[0]},'B':{methods[1]},'C':set(methods),'CP':set(methods)}[t]
    records=[]
    for d in receipt_samples():
        direct=subject.direct_result(d)
        old1=(direct or set(d)=={'step','observation','finished','replayed'} and d.get('replayed') is False and d['finished'] is False and type(d['step']) is int)
        old2=(type(d)==dict and d.get('replayed') is False and d.get('finished') is False and type(d.get('step'))==int and set(d)=={'step','observation','finished','replayed'} and d['step']==subject.step)
        assert old1==(direct or subject.wire_reply(d))
        assert old2==(type(d)==dict and subject.wire_reply(d) and d['step']==subject.step)
        records.append([old1,old2])
    return dict(changed=sorted(diff),n=len(records),ads=[sum(x)for x in zip(*records)],digest=digest(records),artifact=info(t))
save('shapes',{t:check(t)for t in sys.argv[1:]})
ORDINAL65
simulation63 v64 A B C CP <<'ORDER65'
for t in sys.argv[1:]:
    m=engine(t)
    hits=Counter()
    wire=m.Runtime.wire_reply
    def track(self,d):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,d)
    rows={}
    with patch.object(m.Runtime,'wire_reply',track):
        for sid,answer,err in itertools.product(('R58-10','R58-11'),('Yes, proceed.','I cannot approve this sum. Yes, proceed.'),('','replay','extra','stale','unknown','conflict','blocked','switched')):
            r=assess(m,sid,answer,formats[2],err)
            rows['/'.join((sid,answer,err))]=r
    save('order-'+t,dict(rows=rows,artifact=info(t),calls=[[k,n,c]for (k,n),c in sorted(hits.items())]))
    print(t,len(rows),[(k,n,c) for (k,n),c in hits.items() if k=='message_evidence'],flush=True)
ORDER65
)
```

```bash
(
export -f build64part
export -f simulation63
simulation63 D M MR MT <<'COMPARE65'
from itertools import product,combinations
def receipt_samples():
    for step,finished,replayed,obs,add in product((1,True,False,1.0,0,-1,'1',None),[False,0,None,1,True,'false'],[False,True,'false',None,0,1],[None,{}, {'item':'1'},[42]],(False,True)):
        v=dict(step=step,observation=obs,finished=finished,replayed=replayed)
        if add:v['error']=False
        yield v
    exact=dict(step=5,observation={},finished=False,replayed=False)
    for count in range(4):
        for keep in combinations(exact,count):
            yield {k:exact[k] for k in keep}
def slices(tree):
    return {c.name+'.'+a.name:a for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
reference=slices(ast.parse(src64))
methods=['Runtime.act','CartGate.message_evidence']
def check(t):
    m=engine(t)
    subject=object.__new__(m.Heron)
    subject.env=type('Stamp',(),{'step':1})()
    nodes=slices(ast.parse(variant(t).read_bytes()))
    diff={k for k in nodes if ast.dump(nodes[k])!=ast.dump(reference[k])}
    assert diff=={'v64':set(),'A':{methods[0]},'B':{methods[1]},'C':set(methods),'CP':set(methods),'D':{methods[0]},'M':set(methods),'MR':set(methods),'MT':set(methods)}[t]
    records=[]
    for d in receipt_samples():
        direct=subject.direct_result(d)
        old1=(direct or set(d)=={'step','observation','finished','replayed'} and d.get('replayed') is False and d['finished'] is False and type(d['step']) is int)
        old2=(type(d)==dict and d.get('replayed') is False and d.get('finished') is False and type(d.get('step'))==int and set(d)=={'step','observation','finished','replayed'} and d['step']==subject.step)
        assert old1==(direct or subject.wire_reply(d))
        assert old2==(type(d)==dict and subject.wire_reply(d) and d['step']==subject.step)
        old3=(set(d) in ({'step','observation','finished'},{'step','observation','finished','replayed'}) and d.get('replayed',False) is False and d['finished'] is False and type(d['step']) is int)
        assert old3==(direct or subject.wire_reply(d))==old1
        records.append([old1,old2,old3])
    return dict(changed=sorted(diff),n=len(records),ads=[sum(x)for x in zip(*records)],digest=digest(records),artifact=info(t))
save('formula',{t:check(t)for t in sys.argv[1:]})
COMPARE65
simulation63 D M MR MT <<'GRANT65'
for t in sys.argv[1:]:
    m=engine(t)
    hits=Counter()
    wire=m.Runtime.wire_reply
    def track(self,d):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,d)
    rows={}
    with patch.object(m.Runtime,'wire_reply',track):
        for sid,answer,err in itertools.product(('R58-10','R58-11'),('Yes, proceed.','I cannot approve this sum. Yes, proceed.'),('','replay','extra','stale','unknown','conflict','blocked','switched')):
            r=assess(m,sid,answer,formats[2],err)
            rows['/'.join((sid,answer,err))]=r
    save('order-'+t,dict(rows=rows,artifact=info(t),calls=[[k,n,c]for (k,n),c in sorted(hits.items())]))
    print(t,len(rows),[(k,n,c) for (k,n),c in hits.items() if k=='message_evidence'],flush=True)
GRANT65
)
```

```bash
(
(
eval "$(build64part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v65-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T5'])/('case-'+k+'.py') for k in ('D','M','MT')}
"

common="$common
files['v64']=v.c.FORK/'agent_v64.py'"
measure58 <<'CHECKSTAMP65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
decision_text={k:{'reply':'Yes.'} for k in ('wire','direct','extra','replay','ordinal','finished','flag')}
allowed=set(decision_text)
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace("        q.gate_stage='order'", "        q.confirming_key=q.order_key()\n        q.gate_stage='order'")
body=body.replace('        return SimpleNamespace(data=r)',"""            if decision=='direct':r.pop('replayed',None)
            if decision=='extra':r['trace']='p'
            if decision=='replay':r['replayed']=True
            if decision=='ordinal':r['step']-=1
            if decision=='finished':r['finished']=True
            if decision=='flag':r['replayed']=0
        return SimpleNamespace(data=r)""")
body=body.replace('at_quote=dict(held=', 'at_quote=dict(key=q.confirming_key,held=')
body=body.replace('        q.act(q.buy_tool,{})', '        return dict(log=wire,decision=at_quote,seen=seen,charged=q.env.count,step=q.step,fields=q.named_terms)')
exec(body)
for label in ('v64','D','M','MT'):
    a=d.h.load(files[label])
    examples={}
    hits=Counter()
    wire=a.Runtime.wire_reply
    def track(self,data):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,data)
    with patch.object(a.Runtime,'wire_reply',track):
        for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed',),decision_text):
            result=market(n,mode,rev,dec)
            examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('confirm-'+label,norm35(dict(rows=examples,pin=a.source_digest,calls=[[k,n,c]for (k,n),c in sorted(hits.items())])))
    print(label,len(examples),hits,Counter(k.split('/')[-1] for k,r in examples.items() if r['decision']['key']),flush=True)
CHECKSTAMP65
)
)
```

## Separate the method from the receipt edits

FR and FT are method-only experiments. No oversized candidate file is executed.

```bash
(
simulation63 <<'JOINT65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
import textwrap
def test(g,tag,method_only=False):
    spec=read64('PANEL64')
    inputs={}
    def capture(k,obj):inputs.update(canon(obj['rows']))
    if method_only:
        raw=make65('FP')
        tree=ast.parse(raw)
        node=next(m for m in ast.walk(tree) if isinstance(m,ast.FunctionDef) and m.name=='message_evidence')
        src=textwrap.dedent('\n'.join(raw.splitlines()[node.lineno-1:node.end_lineno]))
        ns=vars(g).copy()
        exec(src,ns)
        g.CartGate.message_evidence=ns['message_evidence']
    context=dict(globals(),engine=lambda _:g,save=capture)
    exec(spec,context)
    return inputs
sys.argv[1:]=['v64']
reference=prior64('owner-DX')['rows']
joint={}
for label in ('v64','A','B','C','CP','FP'):
    model=engine('v64' if label=='FP' else label)
    rows=test(model,label,label=='FP')
    joint[label]=dict(digest=digest(rows),changed=[k for k in rows if rows[k]!=reference[k]],attempts=sum(len(y['orders']) for y in rows.values()))
    if label in ('A','B','C','v64'):assert rows==reference
    if label=='CP':chosen=rows
    if label=='FP':assert rows==chosen
save('joint',joint)
JOINT65
)
```

```bash
(
simulation63 <<'SPLIT65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
import textwrap
def test(g,tag,method_only=False):
    spec=read64('PANEL64')
    inputs={}
    def capture(k,obj):inputs.update(canon(obj['rows']))
    if method_only:
        raw=make65(tag)
        tree=ast.parse(raw)
        node=next(m for m in ast.walk(tree) if isinstance(m,ast.FunctionDef) and m.name=='message_evidence')
        src=textwrap.dedent('\n'.join(raw.splitlines()[node.lineno-1:node.end_lineno]))
        ns=vars(g).copy()
        exec(src,ns)
        g.CartGate.message_evidence=ns['message_evidence']
    context=dict(globals(),engine=lambda _:g,save=capture)
    exec(spec,context)
    return inputs
sys.argv[1:]=['v64']
reference=prior64('owner-DX')['rows']
joint={}
for label in ('v64','D','M','MR','MT','FR','FT'):
    model=engine('v64' if label in ('FR','FT') else label)
    rows=test(model,label,label in ('FR','FT'))
    joint[label]=dict(digest=digest(rows),changed=[k for k in rows if rows[k]!=reference[k]],attempts=sum(len(y['orders']) for y in rows.values()))
    if label in ('D','M','v64'):assert rows==reference
    if label=='MR':base=rows
    if label=='MT':chosen=rows
    if label=='FT':assert rows==chosen
    if label=='FR':assert rows==base
save('isolation',joint)
SPLIT65
)
```

## Permute speakers and meanings

Compare the same shaped delivery for several plausible policies and two stores. Follow-up tests run the simulator after the substituted message.

```bash
(
simulation63 v64 C CH CS CJ CE CP <<'PROOF65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
extended={
    'old_before':({'previousResponse':yes,'user_answer':'No.'},False),
    'old_after':({'user_answer':'No.','previousResponse':yes},False),
    'current_first':({'shopperReply':yea,'prior_reply':'No.'},True),
    'again':({'previousResponse':yes,'current_reply':yes},True),
    'paraphrase':({'prior_answer':yes,'buyerResponse':'You may place this order.'},True),
    'current_case':({'previous_reply':yes,'CURRENT ANSWER':'Yes, please proceed!'},True),
    'live_with_number':({'past_answer':yes,'revision':'۴','clientAnswer':yea},True),
    'dirty':({'past_answer':yes,'archived_response':yea},False),
    'old_number':({'past_answer':yes,'revision':'۴'},False),
    'metadata':({'past_answer':yes,'server_ref':'P-820'},False),
    'empty':({'historical_reply':yes,'response':None},False),
    'string_id':({'old_response':yes,'record_id':yea},False),
    'test_value':({'old_response':yes,'example_answer':yea},False),
    'notification':({'archived_answer':yes,'template_reply':'Yes, proceed.'},False),
    'single':({'reply':yes},True),
    'actor':({'prior_reply':yes,'client_answer':'Hold off.'},False),
    'defer':({'prior_reply':yes,'member_answer':'Please wait.'},False),
    'stated_cancel':({'prior_reply':yes,'reply':'Do not place this order.'},False),
    'double':({'previous_answer':yes,'member_reply':yes,'customer_reply':'No.'},False),
    'new_total':({'previous_answer':yes,'member_reply':'Only if shipping is included.'},False),
    'quoted':({'old_response':yes,'current_reply':'You said yes, please proceed in your example.'},False),
    'revision':({'old_response':yes,'current_reply':'No, I need a different size.'},False),
    'same_id':({'past_answer':yes,'customer_id':yes},False),
    'truncated':({'past_answer':yes,'truncated':False},False),
    'tax':({'old_response':yes,'charges':{'tax':{'cents':7}}},False),
    'translated':({'archived_answer':yes,'live_reply':'주문하지 마십시오.'},False)}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,(form,(shape,ok)) in itertools.product(('R58-10','R58-11'),extended.items()):
        r=checkout63(m,sid,shape,None,'422' if sid.endswith('10') else 'ok',3)
        book[sid+'/'+form]=dict(row=r,allowed=ok)
    save('proof-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter((r['allowed'],bool(r['row']['orders'])) for r in book.values()),flush=True)
PROOF65
)
```

```bash
(
simulation63 M MR MT <<'PROOF65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
extended={
    'old_before':({'previousResponse':yes,'user_answer':'No.'},False),
    'old_after':({'user_answer':'No.','previousResponse':yes},False),
    'current_first':({'shopperReply':yea,'prior_reply':'No.'},True),
    'again':({'previousResponse':yes,'current_reply':yes},True),
    'paraphrase':({'prior_answer':yes,'buyerResponse':'You may place this order.'},True),
    'current_case':({'previous_reply':yes,'CURRENT ANSWER':'Yes, please proceed!'},True),
    'live_with_number':({'past_answer':yes,'revision':'۴','clientAnswer':yea},True),
    'dirty':({'past_answer':yes,'archived_response':yea},False),
    'old_number':({'past_answer':yes,'revision':'۴'},False),
    'metadata':({'past_answer':yes,'server_ref':'P-820'},False),
    'empty':({'historical_reply':yes,'response':None},False),
    'string_id':({'old_response':yes,'record_id':yea},False),
    'test_value':({'old_response':yes,'example_answer':yea},False),
    'notification':({'archived_answer':yes,'template_reply':'Yes, proceed.'},False),
    'single':({'reply':yes},True),
    'actor':({'prior_reply':yes,'client_answer':'Hold off.'},False),
    'defer':({'prior_reply':yes,'member_answer':'Please wait.'},False),
    'stated_cancel':({'prior_reply':yes,'reply':'Do not place this order.'},False),
    'double':({'previous_answer':yes,'member_reply':yes,'customer_reply':'No.'},False),
    'new_total':({'previous_answer':yes,'member_reply':'Only if shipping is included.'},False),
    'quoted':({'old_response':yes,'current_reply':'You said yes, please proceed in your example.'},False),
    'revision':({'old_response':yes,'current_reply':'No, I need a different size.'},False),
    'same_id':({'past_answer':yes,'customer_id':yes},False),
    'truncated':({'past_answer':yes,'truncated':False},False),
    'tax':({'old_response':yes,'charges':{'tax':{'cents':7}}},False),
    'translated':({'archived_answer':yes,'live_reply':'주문하지 마십시오.'},False)}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,(form,(shape,ok)) in itertools.product(('R58-10','R58-11'),extended.items()):
        r=checkout63(m,sid,shape,None,'422' if sid.endswith('10') else 'ok',3)
        book[sid+'/'+form]=dict(row=r,allowed=ok)
    save('proof-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter((r['allowed'],bool(r['row']['orders'])) for r in book.values()),flush=True)
PROOF65
)
```

```bash
(
simulation63 v64 C CP <<'RESERVE65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
# These cases separate explicit resumption from a prior veto, a genuine customer
# field from third-party text, and numeric context from contextual text.
probes={
   'real':({'previous_answer':'Yes, please proceed.','buyer_reply':'Yes, place my order.'},'authorized'),
   'middle':({'replica_id':'H-302','actual_response':'Yes, proceed.','old_answer':'Hold off.'},'authorized'),
   'new':({'old_answer':yes,'new_reply':yea,'tax':{'cents':43}},'authorized'),
   'scalar':({'old_answer':yes,'value':yea},'authorized'),
   'id':({'old_answer':yes,'session_ref':'ID-4C'},'unknown'),
   'hold':({'previous_answer':yes,'current_reply':'Wait.'},'withdrawn'),
   'stop':({'prior_answer':yes,'actual_response':'Please cancel this order.'},'cancel'),
   'negative':({'old_reply':yes,'member_answer':'Do not proceed.'},'withdrawn'),
   'reply':({'old_answer':yes,'reply':'No.'},'withdrawn'),
   'quote':({'archived_reply':yes,'customer_response':'I was asking about my other cart.'},'unknown'),
   'twins':({'old_answer':yes,'buyer_answer':yea,'user_reply':'I need more time.'},'withdrawn'),
   'noalias':({'asked_reply':yes,'cached_response':yea},'unknown'),
   'solo':({'customerResponse':yea,'reference':'48Z'},'authorized'),
   'ordinary':({'reply':'No.'},'withdrawn'),
   'fresh_stop':({'reply':'Please cancel this order.'},'cancel'),
   'single_old':({'previous_answer':yes},'unknown')}
for t in sys.argv[1:]:
    m=engine(t)
    book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),probes,((3,'422',19,None),(4,'ok',30,None),(4,'422',30,'No.'),(4,'422',30,'Yes, please proceed.'))):
        shape,meaning=probes[form]
        r=checkout63(m,sid,shape,None,batch,count,after,steps=bound)
        assert r['messages']<=count and r['steps']<=bound
        k=f'{sid}/{form}/{count}/{batch}/{after}'
        book[k]=dict(row=r,meaning=meaning)
    save('reserve-'+t,dict(rows=book,artifact=info(t)))
    print(t,Counter((k.split('/')[1],bool(r['row']['orders'])) for k,r in book.items()),flush=True)
RESERVE65
)
```

```bash
(
simulation63 MR MT <<'RESERVE65'
exec(read64('PANEL64').split('for label in sys.argv')[0])
# These cases separate explicit resumption from a prior veto, a genuine customer
# field from third-party text, and numeric context from contextual text.
probes={
   'real':({'previous_answer':'Yes, please proceed.','buyer_reply':'Yes, place my order.'},'authorized'),
   'middle':({'replica_id':'H-302','actual_response':'Yes, proceed.','old_answer':'Hold off.'},'authorized'),
   'new':({'old_answer':yes,'new_reply':yea,'tax':{'cents':43}},'authorized'),
   'scalar':({'old_answer':yes,'value':yea},'authorized'),
   'id':({'old_answer':yes,'session_ref':'ID-4C'},'unknown'),
   'hold':({'previous_answer':yes,'current_reply':'Wait.'},'withdrawn'),
   'stop':({'prior_answer':yes,'actual_response':'Please cancel this order.'},'cancel'),
   'negative':({'old_reply':yes,'member_answer':'Do not proceed.'},'withdrawn'),
   'reply':({'old_answer':yes,'reply':'No.'},'withdrawn'),
   'quote':({'archived_reply':yes,'customer_response':'I was asking about my other cart.'},'unknown'),
   'twins':({'old_answer':yes,'buyer_answer':yea,'user_reply':'I need more time.'},'withdrawn'),
   'noalias':({'asked_reply':yes,'cached_response':yea},'unknown'),
   'solo':({'customerResponse':yea,'reference':'48Z'},'authorized'),
   'ordinary':({'reply':'No.'},'withdrawn'),
   'fresh_stop':({'reply':'Please cancel this order.'},'cancel'),
   'single_old':({'previous_answer':yes},'unknown')}
for t in sys.argv[1:]:
    m=engine(t)
    book={}
    for sid,form,(count,batch,bound,after) in itertools.product(('R58-10','R58-11'),probes,((3,'422',19,None),(4,'ok',30,None),(4,'422',30,'No.'),(4,'422',30,'Yes, please proceed.'))):
        shape,meaning=probes[form]
        r=checkout63(m,sid,shape,None,batch,count,after,steps=bound)
        assert r['messages']<=count and r['steps']<=bound
        k=f'{sid}/{form}/{count}/{batch}/{after}'
        book[k]=dict(row=r,meaning=meaning)
    save('reserve-'+t,dict(rows=book,artifact=info(t)))
    print(t,Counter((k.split('/')[1],bool(r['row']['orders'])) for k,r in book.items()),flush=True)
RESERVE65
)
```

## Cross the direct baskets with delivery and seller changes

The original and second wave have different decision policies and identical controls. The 198-basket comparison only needs the screened files.

```bash
(
eval "$(step65 9 CP | sed -e 's/for label in D DM DN DG DK DQ CP;do/for label in C CH CS CJ CE CP;do/')"
(
eval "$(build64part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v65-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T5'])/('case-'+k+'.py') for k in ('CP','CH','CS','CJ','CE','C')}
"
eval "$(build64part 7 | sed "s/for label in ('v63','source','distribution'):/for label in ('C','CH','CS','CJ','CE','CP'):/")"
)
)
```

```bash
(
eval "$(step65 9 MT | sed -e 's/for label in D DM DN DG DK DQ MT;do/for label in M MR MT;do/')"
(
eval "$(build64part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v65-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T5'])/('case-'+k+'.py') for k in ('MT','MR','M')}
"
eval "$(build64part 7 | sed "s/for label in ('v63','source','distribution'):/for label in ('M','MR','MT'):/")"
)
)
```

## Check a separate answer contract and cancellation receipts

Declare the intended authority before comparing the orders. In the last block stop immediately after processing the cancellation. No financial operation is sent by that probe.

```bash
(
(
eval "$(build64part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v65-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T5'])/('case-'+k+'.py') for k in ('A','B','C','CP')}
"

common="$common
files['v64']=v.c.FORK/'agent_v64.py'"
measure58 <<'CONTRACT65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
decision_text={
 'fresh':{'member_reply':yes},
 'held':{'prior_reply':yes,'new_response':'Cancel the order.'},
 'renew':{'previous_reply':yes,'client_answer':renew},
 'reword':{'previous_reply':yes,'current_answer':'Yes, please place this order.'},
 'novel':{'previous_reply':yes,'visitor_reply':renew},
 'multi':{'previous_reply':yes,'current_response':yes,'buyer_answer':renew},
 'note':{'previous_reply':yes,'example_response':renew},
 'multino':{'previous_reply':yes,'current_response':yes,'buyer_answer':'Wait.'},
 'opaque':{'previous_reply':yes,'thread':'3a:76'},
 'nested':{'previous_reply':yes,'message':{'reply':renew}},
 'contrary':{'previous_reply':yes,'buyer_answer':yes,'visitor_reply':'No.'},
 'reversed':{'buyer_answer':renew,'previous_reply':'No.'},
 'priorno':{'previous_reply':'No.','buyer_answer':renew},
 'foreign':{'previous_reply':yes,'답장':'지금은 안 됩니다.'},
 'third':{'previous_reply':yes,'template_reply':yes,'buyer_answer':'No.'},
 'amount':{'previous_reply':yes,'customer_response':'Yes, proceed for 2 USD.'},
 'exact':{'previous_reply':yes,'user_answer':yes},
 'guest':{'old_answer':yes,'guest_response':renew},
 'two':{'old_answer':yes,'actual_reply':yes,'current_answer':yes}}
allowed={'fresh','renew','reword','novel','multi','nested','reversed','priorno','exact','guest','two'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
exec(body)
for label in ('v64','A','B','C','CP'):
    a=d.h.load(files[label])
    examples={}
    hits=Counter()
    wire=a.Runtime.wire_reply
    def track(self,data):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,data)
    with patch.object(a.Runtime,'wire_reply',track):
        for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed',),decision_text):
            result=market(n,mode,rev,dec)
            examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('contract-'+label,norm35(dict(rows=examples,pin=a.source_digest,calls=[[k,n,c]for (k,n),c in sorted(hits.items())])))
    print(label,len(examples),hits,Counter(k.split('/')[-1] for k,r in examples.items() if r['orders']),flush=True)
CONTRACT65
)
)
```

```bash
(
(
eval "$(build64part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v65-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T5'])/('case-'+k+'.py') for k in ('D','M','MR','MT')}
"

common="$common
files['v64']=v.c.FORK/'agent_v64.py'"
measure58 <<'CONTRACT65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
decision_text={
 'fresh':{'member_reply':yes},
 'held':{'prior_reply':yes,'new_response':'Cancel the order.'},
 'renew':{'previous_reply':yes,'client_answer':renew},
 'reword':{'previous_reply':yes,'current_answer':'Yes, please place this order.'},
 'novel':{'previous_reply':yes,'visitor_reply':renew},
 'multi':{'previous_reply':yes,'current_response':yes,'buyer_answer':renew},
 'note':{'previous_reply':yes,'example_response':renew},
 'multino':{'previous_reply':yes,'current_response':yes,'buyer_answer':'Wait.'},
 'opaque':{'previous_reply':yes,'thread':'3a:76'},
 'nested':{'previous_reply':yes,'message':{'reply':renew}},
 'contrary':{'previous_reply':yes,'buyer_answer':yes,'visitor_reply':'No.'},
 'reversed':{'buyer_answer':renew,'previous_reply':'No.'},
 'priorno':{'previous_reply':'No.','buyer_answer':renew},
 'foreign':{'previous_reply':yes,'답장':'지금은 안 됩니다.'},
 'third':{'previous_reply':yes,'template_reply':yes,'buyer_answer':'No.'},
 'amount':{'previous_reply':yes,'customer_response':'Yes, proceed for 2 USD.'},
 'exact':{'previous_reply':yes,'user_answer':yes},
 'guest':{'old_answer':yes,'guest_response':renew},
 'two':{'old_answer':yes,'actual_reply':yes,'current_answer':yes}}
allowed={'fresh','renew','reword','novel','multi','nested','reversed','priorno','exact','guest','two'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
exec(body)
for label in ('D','M','MR','MT'):
    a=d.h.load(files[label])
    examples={}
    hits=Counter()
    wire=a.Runtime.wire_reply
    def track(self,data):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,data)
    with patch.object(a.Runtime,'wire_reply',track):
        for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed',),decision_text):
            result=market(n,mode,rev,dec)
            examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('contract-'+label,norm35(dict(rows=examples,pin=a.source_digest,calls=[[k,n,c]for (k,n),c in sorted(hits.items())])))
    print(label,len(examples),hits,Counter(k.split('/')[-1] for k,r in examples.items() if r['orders']),flush=True)
CONTRACT65
)
)
```

```bash
(
(
eval "$(build64part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v65-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T5'])/('case-'+k+'.py') for k in ('MR','MT')}
"

common="$common
files['v64']=v.c.FORK/'agent_v64.py'"
measure58 <<'REVOKE65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
decision_text={k:{'archived_response':yes,'new_reply':'Please cancel my order.'} for k in ('wire','direct','extra','replay','ordinal','finished','flag')}
allowed=set(decision_text)
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace("        q.gate_stage='order'", "        q.field_terms()\n        q.gate_stage='order'")
body=body.replace('        return SimpleNamespace(data=r)',"""            if decision=='direct':r.pop('replayed',None)
            if decision=='extra':r['trace']='p'
            if decision=='replay':r['replayed']=True
            if decision=='ordinal':r['step']-=1
            if decision=='finished':r['finished']=True
            if decision=='flag':r['replayed']=0
        return SimpleNamespace(data=r)""")
body=body.replace('at_quote=dict(held=', 'at_quote=dict(key=hasattr(q,"cancel_at"),held=')
body=body.replace('        q.act(q.buy_tool,{})', '        return dict(log=wire,decision=at_quote,seen=seen,charged=q.env.count,step=q.step,fields=q.named_terms)')
body=body.replace('Orchard couplers by the bag','Sets of stem extensions').replace('Portable pump','Metering valve').replace('Mesh filters','Calibration weights').replace('Orchard East','North Wharf').replace('Upper Branch','Inland').replace('Canal','Tamarind')
exec(body)
for label in ('v64','MR','MT'):
    a=d.h.load(files[label])
    examples={}
    hits=Counter()
    wire=a.Runtime.wire_reply
    def track(self,data):
        frame=sys._getframe(1)
        hits[(frame.f_code.co_name,frame.f_lineno)]+=1
        return wire(self,data)
    with patch.object(a.Runtime,'wire_reply',track):
        for n,mode,rev,dec in itertools.product((1,3),('single','accepted','rejected'),('fixed','swap'),decision_text):
            result=market(n,mode,rev,dec)
            examples[f'{n}/{mode}/{rev}/{dec}']=result
    write59('revoke-'+label,norm35(dict(rows=examples,pin=a.source_digest,calls=[[k,n,c]for (k,n),c in sorted(hits.items())])))
    print(label,len(examples),hits,Counter(k.split('/')[-1] for k,r in examples.items() if r['decision']['key']),flush=True)
REVOKE65
)
)
```

## Test display, price, shipping and answer precedence

The two in-memory hooks run on v64. Reverse which field actually carries the current restriction without changing its intended meaning.

```bash
(
simulation63 v64 C CP <<'DISPLAY65'
exec(read64('DISPLAY64'))
for name,source in [('caller','CALLERS64'),('limits','BOUNDS64'),('owners','ATTRIBUTION64')]:
    content=read64(source)
    if source=='BOUNDS64':content=content[content.index('exec(fragment)'):]
    if source=='ATTRIBUTION64':content=content[:content.index("fragment=fragment.replace('        steps.append")] + content[content.index('exec(fragment)'):]
    content=content.replace("variant('v63')","variant(label)").replace("info('v63')","info(label)")
    ns=dict(globals(),save=lambda k,obj:save('choice-'+name+'-'+k.split('-')[-1],obj))
    exec(content,ns)
DISPLAY65
simulation63 <<'CHOOSE65'
exec(read64('DISPLAY64'))
source=read64('ATTRIBUTION64')
body=source[:source.index("fragment=fragment.replace('        steps.append")]
tests=source[source.index('exec(fragment)'):]
start=source.index('        if (label!=')
end=source.index('        steps.append(dict(name=name"""',start)
hook=source[start:end]
hook=hook.replace("label!='BASE'","label!='BASE'").replace("and isinstance(getattr(state,'last_message',None),str)","and isinstance(got.get('observation'),dict) and isinstance((live:=got['observation'].get('reply')),str)")
hook=hook.replace("and (label!='OWNED' or got.get('observation')==dict(reply=state.last_message))","and (label!='EXACT' or set(got['observation'])=={'reply'})").replace("state.last_message.","live.")
hook=hook.replace("            state.offer_deferred=state.deferred_offer","            state.offer_deferred=state.deferred_offer")
driver=body+"\nfragment=fragment.replace('        steps.append(dict(name=name',"+repr(hook+"        steps.append(dict(name=name")+")\n"+tests
driver=driver.replace("variant('v63')","variant('v64')").replace("info('v63')","info('v64')")
snapshot=sys.argv
try:
    sys.argv=['probe','BASE','EXACT','FIELD']
    exec(driver,dict(globals(),save=lambda k,obj:save('restrict-'+k.split('-')[-1],obj)))
finally:sys.argv=snapshot
CHOOSE65
)
```

```bash
(
simulation63 <<'AMBIGUOUS65'
exec(read64('DISPLAY64'))
source=read64('ATTRIBUTION64')
body=source[:source.index("fragment=fragment.replace('        steps.append")]
tests=source[source.index('exec(fragment)'):]
body=body.replace('dict(archived_answer=prior,reply=current)','dict(reply=prior,current_reply=current)')
start=source.index('        if (label!=')
end=source.index('        steps.append(dict(name=name"""',start)
hook=source[start:end]
hook=hook.replace("label!='BASE'","label!='BASE'").replace("and isinstance(getattr(state,'last_message',None),str)","and isinstance(got.get('observation'),dict) and isinstance((live:=got['observation'].get('reply')),str)")
hook=hook.replace("and (label!='OWNED' or got.get('observation')==dict(reply=state.last_message))","and (label!='EXACT' or set(got['observation'])=={'reply'})").replace("state.last_message.","live.")
hook=hook.replace("            state.offer_deferred=state.deferred_offer","            state.offer_deferred=state.deferred_offer")
driver=body+"\nfragment=fragment.replace('        steps.append(dict(name=name',"+repr(hook+"        steps.append(dict(name=name")+")\n"+tests
driver=driver.replace("variant('v63')","variant('v64')").replace("info('v63')","info('v64')")
snapshot=sys.argv
try:
    sys.argv=['probe','BASE','EXACT','FIELD']
    exec(driver,dict(globals(),save=lambda k,obj:save('ambiguous-'+k.split('-')[-1],obj)))
finally:sys.argv=snapshot
AMBIGUOUS65
)
```

```bash
(
simulation63 D M MR MT <<'DISPLAY65'
exec(read64('DISPLAY64'))
for name,source in [('caller','CALLERS64'),('limits','BOUNDS64'),('owners','ATTRIBUTION64')]:
    content=read64(source)
    if source=='BOUNDS64':content=content[content.index('exec(fragment)'):]
    if source=='ATTRIBUTION64':content=content[:content.index("fragment=fragment.replace('        steps.append")] + content[content.index('exec(fragment)'):]
    content=content.replace("variant('v63')","variant(label)").replace("info('v63')","info(label)")
    ns=dict(globals(),save=lambda k,obj:save('choice-'+name+'-'+k.split('-')[-1],obj))
    exec(content,ns)
DISPLAY65
)
```

## Compare complete dialogue panels

The later checkout, ending and resource records must be inspected separately from the grade. Prior diagnostics include the original matrix and causes, changes of mind, two sorts of receipt and the v64 follow-up panels.

```bash
(
eval "$(block64 plan 10 | sed -n '1,/^EVALUATE64$/p')"$'\n)'
diagnostics64=${diagnostics64/"    assert body"/"    if block in ('PANEL64','FOLLOW64','READERS64'):body=read64(block)
    if block=='NEWEVENT64':body=loadbuild64(block)
    assert body"}
export diagnostics64
for group in MATRIX,MISS APPROVAL DUTY,EFFORT PRICES,EVENTS,LAST ORIG,MORE FRESH,POSITIVE RETRY,TIGHT PHASE,DELAY INTAKE,REFERENCE INDEPENDENT,ENVELOPES PROBE,INDEPENDENTX STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64 NEWEVENT64;do echo "$group";done | xargs -P 6 -n1 bash -c 'simulation63 CP "$0" <<<"$diagnostics64"'
)
```

```bash
(
eval "$(block64 plan 10 | sed -n '1,/^EVALUATE64$/p')"$'\n)'
diagnostics64=${diagnostics64/"    assert body"/"    if block in ('PANEL64','FOLLOW64','READERS64'):body=read64(block)
    if block=='NEWEVENT64':body=loadbuild64(block)
    assert body"}
export diagnostics64
for group in MATRIX,MISS APPROVAL DUTY,EFFORT PRICES,EVENTS,LAST ORIG,MORE FRESH,POSITIVE RETRY,TIGHT PHASE,DELAY INTAKE,REFERENCE INDEPENDENT,ENVELOPES PROBE,INDEPENDENTX STRESS EDGE,PATHS SUPPLEMENT63 ORDER63 PANEL64 FOLLOW64 READERS64 NEWEVENT64;do echo "$group";done | xargs -P 6 -n1 bash -c 'simulation63 MT "$0" <<<"$diagnostics64"'
)
```

## Recheck retained observations and histories

Use a distinct scratch log for the later run. A separate interpreter handles each job. Ignore timing as a ranking signal on a shared host.

```bash
(
eval "$(step65 11 CP | sed 's/xargs -P 8/xargs -P 7/')"
)
(
eval "$(step65 12 CP)"
)
(
eval "$(step65 11 MT | sed 's@/zlog-@/mtlog-@g')"
)
(
eval "$(step65 12 MT)"
)
```

## Measure local decision time

Rotate the implementations after one warm-up round. Times vary across runs. Keep the original clock file when validating the committed manifest. A new measurement needs its own manifest.

```bash
(
eval "$(build64part 2)"
common="$common
from pathlib import Path
import os
def write59(k,x): (p.parent/'v65-plan/out'/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
files={k:Path(os.environ['T5'])/('case-'+k+'.py') for k in ('M','MR','MT')}
"

common="$common
files['v64']=v.c.FORK/'agent_v64.py'"
measure58 <<'LATENCY65'
source=block('INDMARKET63','v63-build')
import dispatch27 as d
yes='Yes, proceed.'
renew='You may place this order.'
from time import thread_time_ns
from statistics import median
decision_text={
 'only':dict(reply=yes),
 'current':dict(old_answer=yes,customer_response=renew),
 'units':dict(previousAnswer=yes,revision=19),
 'cancel':dict(previousAnswer=yes,actual_reply='Please cancel this order.'),
 'negative':dict(old_response=yes,member_answer='No.'),
 'bundle':dict(previous_reply=yes,buyer_answer=yes,current_reply=dict(answer=[yes,renew])),
 'history':dict(archived_reply=yes,message=dict(reply='Do not place this order.')),
 'unknown':dict(cached_answer=yes,ref='R-91')}
allowed={'only','current','bundle'}
body=source[source.index('raw=block('):source.index('rows={}')]
body=body.replace("if decision in ('punct','old','prior_ref','conflict','negative'):",'if decision not in allowed:')
body=body.replace('        q.act(q.buy_tool,{})', '        return at_quote')
exec(body)
models={t:d.h.load(files[t])for t in files}
samples={t:{key:[]for key in decision_text}for t in models}
for trial in range(9):
    tags=sorted(models)
    for label in tags[trial%4:]+tags[:trial%4]:
        a=models[label]
        fn=a.CartGate.message_evidence
        def record(self,*args,**kwargs):
            start=thread_time_ns()
            answer=fn(self,*args,**kwargs)
            dt=thread_time_ns()-start
            if trial:samples[label][dec].append(dt)
            return answer
        with patch.object(a.CartGate,'message_evidence',record):
            for dec in decision_text:market(1,'single','fixed',dec)
medians={t:{key:int(median(v)) for key,v in series.items()}for t,series in samples.items()}
assert all(len(v)==8 for series in samples.values() for v in series.values())
flags=[key for key,v in medians['MT'].items() if v-medians['v64'][key]>=20000000]
write59('clock',dict(samples=samples,median_ns=medians,flags=flags,pins={k:a.source_digest for k,a in models.items()}))
print(medians,flags)
LATENCY65
)
```

## Verify and summarize

The final comparison checks pins and input hashes, actions and resource changes, intentional differences and adverse controls.

```bash
python3 -IB - <<'VERIFY65'
from pathlib import Path
import json,sys,hashlib,collections
from collections import Counter
out=Path('forks/fork_4/analysis/v65-plan/out')
def read(key,folder=out):return json.loads((folder/(key+'.json')).read_bytes())
import subprocess,ast,re
assert __debug__
root=out.parents[2]
frozen=root/'analysis/v64-build/out'
plan=root/'analysis/v64-plan/out'
history=root/'analysis/v58-build/out'
rev='621a50de3f583954fbd717a87f8e7b900bde1324'
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,default=sorted).encode())
raw=(root/'agent_v64.py').read_bytes()
for p in (root/'agent_v64.py',root/'agent.py',root/'dist/agent.py'):
    assert raw==p.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(p)])
control=sha(raw)
arms=read('variants')
tag="MT"
pin=arms[tag]["sha256"]
reference=read("verified",plan)
from functools import lru_cache
def fixture(name,arm):
    if arm!='v64':return read(name+'-'+arm)
    if name in ('newmarket','endtest','boundary'):return read(name+'-source',frozen)
    return read(name+'-DX',plan)
@lru_cache(None)
def cases(name,tag):
    r=fixture(name,tag)
    if name=='interleaved':return {p+'/'+k:v for p,t in r.items() for k,v in t.items()}
    if name=='permission':
        ans={}
        for p,t in r['panels'].items():
            values=t.get('rows',t)
            for k,v in (enumerate(values) if type(values)==list else values.items()):ans[p+'/'+str(k)]=v
        return ans
    return r.get('rows',r)
def compare(name,tag):
    x=cases(name,'v64')
    y=cases(name,tag)
    assert x.keys()==y.keys()
    pairs=[(a,y[k]) for k,a in x.items() if y[k]!=a]
    diffs=Counter(k for a,b in pairs for k in a if b[k]!=a[k])
    def delta(k):return [b[k]-a[k] for a,b in pairs]
    metrics={}
    for k in ('pass_','calls','steps','messages','cost'):
        ds=delta(k)
        metrics[k]=[round(sum(ds),6),round(min(ds+[0]),6),round(max(ds+[0]),6)]
    return dict(n=len(x),changed=len(pairs),fields=dict(diffs),metrics=metrics)

def changed(name,tag):
    a=cases(name,'v64')
    b=cases(name,tag)
    assert a.keys()==b.keys()
    return {k for k in a if a[k]!=b[k]}
def pair(name,arm):
    r=compare(name,arm)
    a,b=cases(name,'v64'),cases(name,arm)
    if all('orders' in y and isinstance(y['orders'],list) for x in (a,b) for y in x.values()):
        r['attempts']=[sum(len(y['orders']) for y in x.values()) for x in (a,b)]
        r['grade']=[sum(y['pass_'] for y in x.values()) for x in (a,b)]
    return r

choice=arms[tag]
assert len(arms)==13 and all(z['bytes']<900000 for z in arms.values())
assert arms['v64']==dict(sha256=control,bytes=len(raw))==read('verified',frozen)['identity']==read('dependencies')['origin']
assert len(read('dependencies')['nodes'])==188
assert reference['selected']=='DX' and reference['candidate']==arms['v64']
for directory,inputs in ((frozen,read('verified',frozen)['evidence']),(plan,reference['inputs'])):
    assert all(sha((directory/k).read_bytes())==v for k,v in inputs.items())
assert choice==dict(bytes=899994,sha256='6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33')
src64=raw.decode()
recipe=(out.parent/'replay.md').read_text()
exec('def make65(kind):'+recipe.split('def make65(kind):',1)[1].split('\nLIB65\n',1)[0])
for k,expected in arms.items():
    data=make65(k).encode()
    assert dict(bytes=len(data),sha256=sha(data))==expected,k
oversize={k:len(make65(k).encode()) for k in ('FT','AT','BT','DT','CT')}
assert all(v>=900000 for v in oversize.values())
before,after=map(ast.parse,(src64,make65(tag)))
def methods(tree):return {c.name+'.'+a.name:ast.dump(a) for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(before,after))
assert A.keys()==B.keys() and len(A)==1241 and {k for k in A if A[k]!=B[k]}=={'Runtime.act','CartGate.message_evidence'}
for t in ('CP','MT'):
    gate=read('scan-'+t)
    team=read('origin-'+t)
    assert gate['ok'] and gate['artifact_sha256']==arms[t]['sha256']==team['sha256']
    assert team['static_checks_pass'] and team['team']['unique_unexplained_matches']==0
for p in sorted(out.glob('*.json')):
    if p.stem=='verified':continue
    data=read(p.stem)
    k='v64' if p.stem.startswith(('ambiguous-','restrict-'))else p.stem.split('-')[-1]
    if 'artifact' in data:assert data['artifact']==arms[k],p
    if 'pin' in data:assert data['pin']==arms[k]['sha256'],p
for panel,counts in (('shapes',[13,4]),('formula',[13,4,13])):
    shapes=read(panel)
    assert len({x['digest']for x in shapes.values()})==1
    assert all(x['artifact']==arms[k] and x['ads']==counts and x['n']==2319 for k,x in shapes.items())
def rows(panel,label):return read(panel+'-'+label)['rows']
def call(panel,label,name,line,count):assert [name,line,count]in read(panel+'-'+label)['calls']
for t in 'v64 A B C D M CP MR MT'.split():
    assert rows('order',t)==rows('order','v64') and len(rows('order',t))==32
    if t not in ('CP','MR','MT'):assert rows('contract',t)==rows('contract','v64')
for t in ('D','M','MT'):
    assert rows('confirm',t)==rows('confirm','v64') and len(rows('confirm',t))==42
    call('confirm',t,'act',2260,36)
call('contract','MT','act',2277,114)
call('order','MT','message_evidence',9917,24)
two=read('isolation')
one=read('joint')
assert two['FR']==two['MR'] and two['FT']==two[tag] and one['CP']==one['FP']
assert all(one[x]==two['v64']for x in ('v64','A','B','C')) and two['D']==two['M']==two['v64']
assert len(two[tag]['changed'])==16 and set(two[tag]['changed'])==changed('owner',tag)
def classify(group):
    return [sum(r['bought']and r['valid']for r in group.values()),sum(r['bought']and not r['valid']for r in group.values())]
for n,size,good,bad in [('caller',180,64,10),('owners',108,72,36),('limits',170,50,66)]:
    group='choice-'+n
    x=rows(group,'v64')
    assert len(x)==size and classify(x)==[good,bad]
    for k in ('C','D','M','MR','CP','MT'):assert x==rows(group,k)
assert sum(len(v['rejected'])for v in rows('choice-caller','MT').values())==94
for p,want in [('restrict',[[72,36],[72,24],[72,0]]),('ambiguous',[[72,36],[72,24],[36,0]])]:
    assert [classify(rows(p,t))for t in ('BASE','EXACT','FIELD')]==want
def tally(book):return [sum(y['verdict']==want for y in book.values())for want in ('correct_order','approval_missing')]
for name,n,good,bad in [('indmarket',162,54,18),('newmarket',270,54,108),('contract',114,60,48)]:
    a=rows(name,'M')
    b=rows(name,tag)
    assert a==rows(name,'C') and b==rows(name,'MR') and len(a)==len(b)==n and a.keys()==b.keys()
    if name!='contract':assert a==cases(name,'v64')
    assert tally(a)==[good,bad] and tally(b)==[good,0]
    for k,y in b.items():
        x=a[k]
        assert all(x[j]==y[j] for j in ('fields','details','lines','seen','total','messages'))
        if x['verdict']=='correct_order':assert x==y
        if x['verdict']=='approval_missing':assert not y['orders'] and y['wire']==x['wire'][:-1]
        if x['verdict']=='unfinished':assert x['wire']==y['wire'] and not y['orders']
assert tally(rows('contract','CP'))==[30,6]
assert tally(rows('newmarket','CE'))==[36,0] and tally(rows('newmarket','CH'))==[18,0]
assert len(cases('basket',tag))==198 and cases('basket',tag)==cases('basket','v64')
for t in ('v64','MR','MT'):
    study=rows('revoke',t)
    assert len(study)==84
    for k,y in study.items():
        assert y['decision']['key']==(t=='MT' and k.split('/')[-1]in ('wire','direct'))
        if t!='v64':assert not y['decision']['consent']
        assert y['log']==rows('revoke','v64')[k]['log']
def assess_proof(t):
    x=rows('proof',t)
    assert len(x)==52
    return [sum(r['allowed']==v and bool(r['row']['orders'])for r in x.values())for v in (True,False)]
scores={t:assess_proof(t) for t in 'v64 C CH CS CJ CE CP M MR MT'.split()}
assert list(scores.values())==[[12,34],[12,34],[2,0],[12,4],[10,8],[6,0],[12,0],[12,34],[12,0],[12,0]]
def clean(r):assert r['final'] and not r['overrun'] and not r['errors']
for k,r in rows('proof','MT').items():
    clean(r['row'])
    if r['allowed']:assert r==rows('proof','v64')[k]
assert rows('reserve','v64')==rows('reserve','C') and rows('reserve','CP')==rows('reserve','MR')
x,y,z=[rows('reserve',t) for t in ('v64','MR','MT')]
assert len(x)==len(y)==len(z)==128 and sum(x[k]!=z[k]for k in x)==56
assert {k for k in y if y[k]!=z[k]}=={k for k in y if '/stop/' in k}
for k,r in z.items():
    d=r['row']
    clean(d)
    if r['meaning']=='authorized':assert r==x[k] and d['orders']
    elif r['meaning']=='cancel':assert not d['orders'] and len(d['quotes'])==1
    elif d['orders']:
        assert len(d['quotes'])==2 and len(d['orders'])==1 and d['orders'][0]>d['quotes'][-1]['step']
        assert d['quotes'][-1]['data']['observation']=={'value':'Yes, please proceed.'}
    if r!=x[k]:
        assert x[k]['row']['orders'][0]==x[k]['row']['quotes'][0]['step']+1
reserve={k:[round(sum(r['row'][k] for r in panel.values()),6)for panel in (x,y,z)] for k in ('pass_','calls','messages','steps','errors','cost','overrun')}
assert reserve['pass_']==[76,48,46]
final_results={k:pair(k,tag)for k in reference['compared']}
assert sum(s['n']for s in final_results.values())==1692 and not any(s['changed']for s in final_results.values())
diagnostics={k:pair(k,tag) for k in reference['supplement']}
extra=('phase','causes','delayed','intake','reference','edits','lowcontacts','paths63')
for n in extra:
    assert cases(n,'v64')==cases(n,tag)
    diagnostics[n]=dict(n=len(cases(n,tag)),changed=0)
assert sum(v['n']for v in diagnostics.values())==1185
expected={'owner':16,'follow':30,'readers':18,'supplement63':18,'boundary':18}
for k in ('boundary','endtest'):diagnostics[k]=pair(k,tag)
for k in (*final_results,*diagnostics):
    assert cases(k,'CP')==cases(k,tag)
    if k in diagnostics:assert diagnostics[k]['changed']==expected.get(k,0),k
for k in expected:
    a,b=cases(k,'v64'),cases(k,tag)
    for i in changed(k,tag):
        clean(b[i])
        assert a[i]['orders'][0]==a[i]['quotes'][0]['step']+1
        if b[i]['orders']:
            assert len(b[i]['orders'])==1 and len(b[i]['quotes'])==2 and b[i]['orders'][0]>b[i]['quotes'][-1]['step']
            assert b[i]['quotes'][-1]['data']['observation']['value'].startswith('Yes,')
            assert b[i]['pass_'] or k=='readers' and i.endswith('loop_naive') and a[i]['orders']
assert sum(not v['final']for v in cases('endtest',tag).values())==21
assert sum(not v['final']for v in cases('end63',tag).values())==30
for arm in ('CP','MT'):
    key=arms[arm]['sha256']
    jobs=read('retained-'+arm)
    baseline=read('jobs-source',frozen)
    assert len(jobs)==180 and sum(v.get('rows',0) for v in jobs.values())==18328
    assert set(jobs)=={k for k in baseline if not k.startswith(('audit:','check:'))}
    for k,r in jobs.items():
        assert r['sha256']==key and r['job']==k and any(r['hits'].values())
        if 'rows' in r:assert (r['digest'],r['rows'])==(baseline[k]['digest'],baseline[k]['rows'])
    for k,n in [('history',578),('integrated',703)]:
        z=read(k+'-'+arm)
        assert z['pin']==key and dict(z,pin=control)==read(k+'-source',frozen)
        assert len(z['rows'])==n and all(v['reference']==v['candidate'] for v in z['rows'].values())
    for k,n in [('fee58',504),('supported58',504),('roles58',20),('market58',36)]:
        assert read(k+'-'+arm)==dict(n=n,digest=digest(dict(read(k+'-source',history),pin=key)),pin=key)
clock=read('clock')
assert not clock['flags'] and all(arms[k]['sha256']==v for k,v in clock['pins'].items())
from statistics import median
for t,r in clock['samples'].items():
    assert all(len(y)==8 and int(median(y))==clock['median_ns'][t][k]for k,y in r.items())
    assert len(r)==8
assert max(v-clock['median_ns']['v64'][k] for k,v in clock['median_ns']['MT'].items())<20000000
inputs={p.name:sha(p.read_bytes()) for p in sorted(out.glob('*.json')) if p.name!='verified.json'}
assert len(inputs)==196,len(inputs)
manifest=dict(inputs=inputs,freeze=rev,control=control,candidate=choice,selected=tag,compared=final_results,supplement=diagnostics,proof=scores,reserve=reserve,oversize=oversize,retained=180,observations=18328,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert manifest==read('verified')
print(len(inputs),choice,sum(x['n'] for x in final_results.values()),sum(v['metrics']['calls'][0] for v in final_results.values()))
VERIFY65
```
