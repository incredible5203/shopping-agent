# Reproduce fork_4 v64 planning trials

Use a separate checkout at the planning revision in the private ORO Git root, one Bash session in order. Keep the [local stores](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines) and start with empty v64 scratch space. For inspection of committed evidence run just the final block. These trials use no live inference. The working agent and the archive stay at v63. Public and team peer counts depend on the checkout.

## Construct trial files

Check the frozen source, distribution and replay. Generate plain UTF-8 below the byte limit. The final verifier also rebuilds each identity from the recipe.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
C=$L/v63-build
N=$L/v63-plan
A4=$L/v64-plan
O=/tmp/oro-f4-v1/v61-build
D2=/tmp/oro-f4-v1/v62-build
T2=/tmp/oro-f4-v1/v62-plan
T3=/tmp/oro-f4-v1/v63-plan
D3=/tmp/oro-f4-v1/v63-build
T4=/tmp/oro-f4-v1/v64-plan
Q=/tmp/oro-f4-v1/v59-plan
W=/tmp/oro-f4-v1/v59-build
U=/tmp/oro-f4-v1/v60-plan
V=/tmp/oro-f4-v1/v61-plan
export O D2 T2 T3 D3 T4 Q W U V FREEZE63=b0d79f1aa28c47c5192b0529ecfcdc14c8f0e38e
mkdir -p "$T4" "$A4/out"
study64=$(cat <<'LIB64'
from pathlib import Path
import subprocess,os,json,re,sys
root=Path('forks/fork_4')
previous=root/'analysis/v63-build'
book=previous/'replay.md'
assert book.read_bytes()==subprocess.check_output(['git','show',os.environ['FREEZE63']+':'+str(book)])
def loadbuild63(name):return book.read_text().split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
exec(loadbuild63('LIBBUILD63'))
out=f/'analysis/v64-plan/out'
lab64=Path(os.environ['T4'])
paths['v63']=f/'agent_v63.py'
src63=paths['v63'].read_text()
assert src63==paths['source'].read_text()==paths['distribution'].read_text()
assert digest(src63.encode())==pin==get(previous/'out/verified.json')['identity']['sha256']
assert get(f/'agent_v63.json')['artifact']==dict(bytes=899974,sha256=pin)
def variant(tag):
    if tag in paths:return paths[tag]
    p=lab64/('case-'+tag+'.py')
    data=make64(tag).encode()
    assert len(data)<900000
    if not p.exists():
        compile(data,str(p),'exec')
        p.write_bytes(data)
    assert p.read_bytes()==data
    return p
def make64(tag):
    src=src63
    def once(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src=src.replace(old,new)
    if tag=='v63':return src
    assert tag in ('D','W','U','DN','DM','DH','DG','DK','DQ','DX')
    old=src[src.index('    return (set(d)==',src.index('  def read_reply(self,d):')):src.index('  def act(self,name:str,args:Row)')]
    assert old.count(chr(10))==2
    new='isinstance(d,dict) and self.wire_reply(d)'
    if tag=='U':new='self.wire_reply(d)'
    if tag=='W':new="isinstance(d,dict) and not d.get('finished') and not d.get('replayed') and isinstance(d.get('step'),int)"
    once(old,'    return '+new+'\n')
    if len(tag)==1:return src
    key="r'(?:archived|prior|old|previous|historical|cached|past)[_ -]?(?:response|reply|answer|value)'"
    original=f"len(obs)==1 and re.fullmatch({key},next(iter(obs)),re.I)"
    if tag=='DH':proposed=f"any(re.fullmatch({key},k,re.I) for k in obs)"
    else:
        bound={'DX':"type(v) not in (int,float) and not (isinstance(v,str) and v.isdecimal())",'DQ':"not str(v).isdecimal()",'DN':"type(v) not in (int,float)",'DM':"v==words",'DG':"isinstance(v,str)",'DK':"not re.fullmatch(r'\\w+_(?:id|ms)',k,re.I)"}[tag]
        proposed=f"len(owners:=[k for k,v in obs.items() if len(obs)==1 or {bound}])==1 and re.fullmatch({key},owners[0],re.I)"
    once(original,proposed)
    return src
LIB64
)
run64() {
    local cmd64
    cmd64=$(cat)
    python3 -IB - "$@" <<<"$study64
$cmd64"
}
run64 <<'IDENTITIES64'
all_tags='v63 D U W DH DG DM DN DK DQ DX'.split()
variants={tag:info(tag) for tag in all_tags}
assert len({v['sha256'] for v in variants.values()})==len(all_tags)
assert all(v['bytes']<900000 for v in variants.values())
save('variants',variants)
print(variants)
IDENTITIES64
```

## Compare the candidate

Run the static and team checks and the shared builder in separate scratch space. The second process may read peer files before the trial is selected. Recheck each hash before consuming a cached result.

```bash
plan=$A4
for tag in DX;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v64-plan/case-$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
done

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
pin='b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=5) as pool:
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
        src=Path('/tmp/oro-f4-v1/v64-plan')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v63.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v64-plan',prefix='current-scan-') as tmp:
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
            (root/'v64-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
DX df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0
done
PEERS
```

## Locate shared state

Record syntactic call sites and attribute accesses, including constant-name accessors. Use the actual traces below to establish execution.

```bash
run64 <<'GRAPH64'
tree=ast.parse(src63)
roots=set('agent_main act read_reply wire_reply direct_result grouped_reply issue account check_heard take_heard approval_scope order_key quoted stopped grants evidence_line message_evidence withdrawn spoken charge_conflict payment_warning due gate gate_due send ready_to_ask list_now fit_ask ask_next field_answer field_details field_terms field_conflict field_halt deferred_offer order_question order_due cart_total basket_ok basket_effect basket_owners basket_ready set_cart check_cart _units rescue_plan rescue_receipt recall_products recorded end_episode work turns decline_now recovery_spent read_limits read_process keep_messages approval_due he_drop_map hr_take_changes hr_fresh_need rank_pool rank_open rank_ids ready_to_buy item_counts'.split())
keys=set('consent pause_quote denied_key told_key delivery_step direct_edit free_delivery offer_deferred last_message approved_scope cart_lines heard field_guard named_terms step_rows process msg_limit msg_used cancel_at received'.split())
nodes={}
for top in tree.body:
    for m in top.body if type(top)==ast.ClassDef else [top]:
        if not isinstance(m,ast.FunctionDef):continue
        name=top.name+'.'+m.name if type(top)==ast.ClassDef else m.name
        a={k:[] for k in ('read','write','call')}
        for r in ast.walk(m):
            if type(r)==ast.Attribute and r.attr in keys:
                a['read' if type(r.ctx)==ast.Load else 'write'].append([r.attr,r.lineno])
            if type(r)==ast.Call:
                member=getattr(r.func,'attr',getattr(r.func,'id',''))
                if member in roots:a['call'].append([member,r.lineno])
                if member in ('getattr','setattr','delattr','hasattr') and len(r.args)>=2 and getattr(r.args[1],'value',None) in keys:
                    a['read' if member in ('getattr','hasattr') else 'write'].append([r.args[1].value,r.lineno])
        if m.name in roots or any(a.values()):
            assert name not in nodes,name
            nodes[name]=dict(a,first=m.lineno,last=m.end_lineno)
assert [n for n in nodes if n.endswith('.read_reply')]==['Runtime.read_reply']
assert [n for n in nodes if n.endswith('.wire_reply')]==['Runtime.wire_reply']
assert [t[1] for t in sorted(nodes['Runtime.act']['call']) if t[0]=='read_reply']==[2346,2354,2360]
save('dependencies',dict(nodes=nodes,origin=info('v63')))
print(len(nodes))
GRAPH64
```

## Classify individual receipts

Compare malformed, incomplete and unsupported values. A read receipt classifier never proves delivery for a particular request on its own.

```bash
run64 <<'READ64'
from itertools import product,combinations
reports={}
for label in ['v63','D','U','W']:
    m=engine(label)
    agent=object.__new__(m.Heron)
    probes={}
    faults=Counter()
    for i,(step,finished,replayed,obs,add) in enumerate(product((1,True,False,1.0,0,-1,'1',None),[False,0,None,1,True,'false'],[False,True,'false',None,0,1],[None,{}, {'item':'1'},[42]],(False,True))):
        v=dict(step=step,observation=obs,finished=finished,replayed=replayed)
        if add:v['error']=False
        expected=type(step)==int and finished is False and replayed is False and not add
        response=agent.read_reply(v)
        assert type(response) is bool
        if response!=expected:faults['extra' if add else 'types']+=1
        probes[str(i)]=response
    exact=dict(step=5,observation={},finished=False,replayed=False)
    for count in range(4):
        for keep in combinations(exact,count):
            x=agent.read_reply({k:exact[k] for k in keep})
            probes[' '.join(keep)]=x
            if x:faults['missing']+=1
    other=[]
    for d in ([],(),['step'],'false',None,1,False):
        try:other.append(agent.read_reply(d))
        except Exception as exc:other.append(type(exc).__name__)
    reports[label]=dict(artifact=info(label),inputs=len(probes),accept=sum(probes.values()),digest=digest(probes),mismatch=dict(faults),other=other)
assert reports['D']['digest']==reports['U']['digest']==reports['v63']['digest']
assert reports['W']['mismatch'] and not reports['v63']['mismatch']
assert reports['D']['other']==[False]*7
save('reads',reports)
print(reports)
READ64
```

## Test historical answer ownership

Replace only the delivery of a quoted reply. Vary field order, actor, paraphrase, metadata and explicit denial. Exercise dismissed alternatives as well as the narrower trials.

```bash
panel64=$(cat <<'PANEL64'
exec(read63('CHECKOUT63').replace("                elif shape in ('replay'", """                elif isinstance(shape,dict):replace(copy.deepcopy(shape))
                elif shape in ('replay'"""))
yes='Yes, proceed.'
yea='Yes, please place this order.'
fields={
    'old_num':dict(previous_response=yes,revision=99),
    'num_old':dict(assignment=0,historicalAnswer=yes),
    'float':{'Past-Reply':yes,'latency':1.32,'shift':-7},
    'id':dict(old_answer=yes,thread_id='721'),
    'id_text':dict(cachedResponse=yes,order_id='A-700'),
    'gross':dict(old_reply=yes,fee=300,rate=0.11),
    'currency':dict(prior_answer=yes,amount=4290,currency='JPY'),
    'nested':dict(previous_response=yes,details=dict(value='No.')),
    'no':dict(prior_response=yes,member_answer='No.'),
    'wait':dict(archivedReply=yes,actual_reply='Hold off.'),
    'no_first':dict(member_answer='No.',prior_response=yes),
    'raw_no':dict(prior_response=yes,reply='No.'),
    'mixed_same':dict(historical_response=yes,client_reply=yes),
    'mixed_paraphrase':dict(historical_reply=yes,client_reply=yea),
    'live_first':dict(client_reply=yea,historical_answer=yes),
    'live_denies':dict(client_reply='Cancel this order.',prior_response=yes),
    'current':dict(shopper_response=yes,revision=5),
    'rename':dict(client_answer=yea,receipt_id='234'),
    'old_last':dict(customer_answer=yes,old_response='No.'),
    'fresh_currency':dict(value=yes,invoice_id=621),
    'list':dict(old_value=[yes]),
    'not_old':dict(last_reply=yes,order_id=184),
    'prior_nested':dict(observation={'old_answer':yes}),
    'pause':dict(old_answer='I have to check the price.',elapsed=4),
    'old_stop':dict(archived_value='No.',delta=12),
    'prior_repeat':dict(old_answer=yes,previous_response=yes,revision_id=5),
    'conflict':dict(archived_answer='We cannot approve this sum. Yes, proceed.',stamp=12),
    'same_id':dict(prior_answer=yes,customer_id=yes),
    'incomplete':dict(past_response=yes,truncated=False),
    'only':dict(historicalReply=yes),
    'correction':dict(value='That concerned a different order. Yes, please proceed.'),
    'live_no':dict(value='No.')}
for label in sys.argv[1:]:
    m=engine(label)
    rows={}
    for sid,form in itertools.product(('R58-10','R58-11'),fields):
        y=checkout63(m,sid,fields[form],None,'ok' if sid=='R58-11' else '422',3)
        assert y['quotes']
        rows[sid+'/'+form]=y
    save('owner-'+label,dict(rows=rows,artifact=info(label)))
    print(label,sum(bool(y['orders']) for y in rows.values()),[k for k,y in rows.items() if not y['orders'] and k.startswith('R58-10')],flush=True)
PANEL64
)
export study64 panel64
export -f run64
printf '%s\n' v63 D DH DG DM DN DK DQ DX | xargs -P 4 -n1 bash -c 'run64 "$0" <<<"$panel64"'
```

## Vary budgets and subsequent permission

Use both grouped and rejected calls, stock evidence, a changed price, missing follow-up, a new yes and a new no. The grouping and time limits are paired.

```bash
follow64=$(cat <<'FOLLOW64'
exec(read63('CHECKOUT63').replace("                elif shape in ('replay'", """                elif isinstance(shape,dict):replace(copy.deepcopy(shape))
                elif shape in ('replay'"""))
yes='Yes, proceed.'
yea='Yes, please place this order.'
fields={
    'old_num':dict(previous_response=yes,revision=99),
    'num_old':dict(assignment=0,historicalAnswer=yes),
    'float':{'Past-Reply':yes,'latency':1.32,'shift':-7},
    'id':dict(old_answer=yes,thread_id='721'),
    'id_text':dict(cachedResponse=yes,order_id='A-700'),
    'gross':dict(old_reply=yes,fee=300,rate=0.11),
    'currency':dict(prior_answer=yes,amount=4290,currency='JPY'),
    'nested':dict(previous_response=yes,details=dict(value='No.')),
    'no':dict(prior_response=yes,member_answer='No.'),
    'wait':dict(archivedReply=yes,actual_reply='Hold off.'),
    'no_first':dict(member_answer='No.',prior_response=yes),
    'raw_no':dict(prior_response=yes,reply='No.'),
    'mixed_same':dict(historical_response=yes,client_reply=yes),
    'mixed_paraphrase':dict(historical_reply=yes,client_reply=yea),
    'live_first':dict(client_reply=yea,historical_answer=yes),
    'live_denies':dict(client_reply='Cancel this order.',prior_response=yes),
    'current':dict(shopper_response=yes,revision=5),
    'rename':dict(client_answer=yea,receipt_id='234'),
    'old_last':dict(customer_answer=yes,old_response='No.'),
    'fresh_currency':dict(value=yes,invoice_id=621),
    'list':dict(old_value=[yes]),
    'not_old':dict(last_reply=yes,order_id=184),
    'prior_nested':dict(observation={'old_answer':yes}),
    'pause':dict(old_answer='I have to check the price.',elapsed=4),
    'old_stop':dict(archived_value='No.',delta=12),
    'prior_repeat':dict(old_answer=yes,previous_response=yes,revision_id=5),
    'conflict':dict(archived_answer='We cannot approve this sum. Yes, proceed.',stamp=12),
    'same_id':dict(prior_answer=yes,customer_id=yes),
    'incomplete':dict(past_response=yes,truncated=False),
    'only':dict(historicalReply=yes),
    'correction':dict(value='That concerned a different order. Yes, please proceed.'),
    'live_no':dict(value='No.')}
for label in sys.argv[1:]:
    m=engine(label)
    rows={}
    subset=['old_num','num_old','float','id','id_text','no','wait','mixed_paraphrase','live_first','current','old_stop','pause','gross']
    for sid,form,(count,batch,stop,after) in itertools.product(('R58-10','R58-11'),subset,((3,'422',19,None),(4,'ok',21,yea),(4,'422',30,yea),(5,'ok',30,'No.'),(5,'422',30,None))):
        y=checkout63(m,sid,fields[form],None,batch,count,after,steps=stop)
        assert y['messages']<=count and y['steps']<=stop
        rows[f'{sid}/{form}/{count}/{batch}/{stop}']=y
    save('follow-'+label,dict(rows=rows,artifact=info(label)))
    print(label,sum(bool(y['orders']) for y in rows.values()),Counter(k.split('/')[1]for k,y in rows.items() if not y['final']),flush=True)
FOLLOW64
)
export study64 follow64
export -f run64
printf '%s\n' v63 D DN DM DQ DX | xargs -P 4 -n1 bash -c 'run64 "$0" <<<"$follow64"'
```

## Change reader quality

Reuse the frozen reader profiles with twelve new substitutions. The first and second answers are assigned separately.

```bash
run64 v63 DX <<'READERS64'
exec(read63('CHECKOUT63').replace("                elif shape in ('replay'", """                elif isinstance(shape,dict):replace(copy.deepcopy(shape))
                elif shape in ('replay'"""))
yes='Yes, proceed.'
yea='Yes, please place this order.'
fields={
    'reversed':{'account_number':'۰۰۵۴','previousReply':yea},
    'delay':{'latency':6.75,'cached-answer':yes,'run':-15},
    'serial':{'past response':yes,'store':'037','rate':4.3},
    'uncertain':dict(historical_answer='I have not checked yet.',revision=2),
    'denied':dict(cachedReply='No.',epoch=15),
    'now':dict(new_reply=yes,rev=113),
    'same':dict(past_response=yea,current_answer=yes,revision=1),
    'veto':dict(old_answer=yea,current_answer='No.',rev=113),
    'active':dict(reply='No.',prior_answer=yes,revision=12),
    'model':dict(old_answer='Yes, proceed.',is_snapshot=False),
    'array':dict(cached_value=[yes],elapsed=2),
    'unit':dict(previousAnswer=yes,delivery_fee=19,currency='CHF')}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,form,mode in itertools.product(('R58-10','R58-11'),fields,('good','loop_naive','brief_fields','shape_wrong')):
        r=checkout63(m,sid,fields[form],None,batch='ok' if sid=='R58-10' else '422',cap=5,after=yes,mode=mode)
        book[f'{sid}/{form}/{mode}']=r
    save('readers-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter((k.split('/')[2],bool(r['orders']),r['pass_'])for k,r in book.items()),flush=True)
READERS64
```

## Isolate receipt sharing and trace entry

Temporarily restore the original read method while retaining the selected order rule. This isolates behavior without installing an oversized file. Then trace the original, cleanup and combined modules.

```bash
run64 v63 D DX <<'COMBINATION64'
exec(read63('CHECKOUT63').replace("                elif shape in ('replay'", """                elif isinstance(shape,dict):replace(copy.deepcopy(shape))
                elif shape in ('replay'"""))
yes='Yes, proceed.'
yea='Yes, please place this order.'
fields={
    'old_num':dict(previous_response=yes,revision=99),
    'num_old':dict(assignment=0,historicalAnswer=yes),
    'float':{'Past-Reply':yes,'latency':1.32,'shift':-7},
    'id':dict(old_answer=yes,thread_id='721'),
    'id_text':dict(cachedResponse=yes,order_id='A-700'),
    'gross':dict(old_reply=yes,fee=300,rate=0.11),
    'currency':dict(prior_answer=yes,amount=4290,currency='JPY'),
    'nested':dict(previous_response=yes,details=dict(value='No.')),
    'no':dict(prior_response=yes,member_answer='No.'),
    'wait':dict(archivedReply=yes,actual_reply='Hold off.'),
    'no_first':dict(member_answer='No.',prior_response=yes),
    'raw_no':dict(prior_response=yes,reply='No.'),
    'mixed_same':dict(historical_response=yes,client_reply=yes),
    'mixed_paraphrase':dict(historical_reply=yes,client_reply=yea),
    'live_first':dict(client_reply=yea,historical_answer=yes),
    'live_denies':dict(client_reply='Cancel this order.',prior_response=yes),
    'current':dict(shopper_response=yes,revision=5),
    'rename':dict(client_answer=yea,receipt_id='234'),
    'old_last':dict(customer_answer=yes,old_response='No.'),
    'fresh_currency':dict(value=yes,invoice_id=621),
    'list':dict(old_value=[yes]),
    'not_old':dict(last_reply=yes,order_id=184),
    'prior_nested':dict(observation={'old_answer':yes}),
    'pause':dict(old_answer='I have to check the price.',elapsed=4),
    'old_stop':dict(archived_value='No.',delta=12),
    'prior_repeat':dict(old_answer=yes,previous_response=yes,revision_id=5),
    'conflict':dict(archived_answer='We cannot approve this sum. Yes, proceed.',stamp=12),
    'same_id':dict(prior_answer=yes,customer_id=yes),
    'incomplete':dict(past_response=yes,truncated=False),
    'only':dict(historicalReply=yes),
    'correction':dict(value='That concerned a different order. Yes, please proceed.'),
    'live_no':dict(value='No.')}
selected=sys.argv[-1]
m=engine(selected)
root_agent=engine('v63')
only={}
for sid,form in itertools.product(('R58-10','R58-11'),fields):
    with patch.object(m.Runtime,'read_reply',root_agent.Runtime.read_reply):
        y=checkout63(m,sid,fields[form],None,'ok' if sid=='R58-11' else '422',3)
        only[sid+'/'+form]=y
def match(tag):return get(out/('owner-'+tag+'.json'))['rows']
assert canon(only)==match(selected)
assert match('D')==match('v63')
save('isolated',dict(only=digest(only),joint=digest(match(selected)),cleanup=digest(match('D')),reference=digest(match('v63')),n=len(only)))
# Trace real environment calls, including the three data consumers.
md={}
for tag in sys.argv[1:]:
    m=engine(tag)
    history={}
    for form in ('old_num','live_first','id','no','pause','current'):
        events=[]
        def tracer(frame,event,arg):
            name=frame.f_code.co_name
            if name not in ('agent_main','act','wire_reply','read_reply','stopped','message_evidence','grants') or frame.f_code.co_filename!=m.__file__:return
            if event!='call':return
            obj=frame.f_locals.get('self')
            step=getattr(obj,'step',None)
            if name=='act':return
            row=dict(name=name,step=step,caller=frame.f_back.f_code.co_name,line=frame.f_back.f_lineno)
            if name=='message_evidence':row['input']=frame.f_locals['obs']
            if name=='read_reply':row['receipt']=list(frame.f_locals['d'])
            events.append(row)
            def follow(f,e,v):
                if e=='return':
                    row['returned']=v if isinstance(v,bool) else None
                    if name=='message_evidence':
                        row.update(last=getattr(obj,'last_message',None),held=getattr(obj,'pause_quote',None)==step,consent=bool(obj.consent),
                            denied=bool(obj.denied_key),current=f.f_locals.get('current'))
                return follow
            return follow
        sys.settrace(tracer)
        try:y=checkout63(m,'R58-11',fields[form],None,'422',4,yea)
        finally:sys.settrace(None)
        assert events[0]['name']=='agent_main' and any(r['name']=='read_reply' for r in events)
        if tag!='v63':assert any(r['name']=='wire_reply' and r['caller']=='read_reply' for r in events)
        history[form]=dict(trace=events,row=y)
    md[tag]=history
save('reachability',md)
COMBINATION64
```

## Check every read consumer

Use the original choice shop and serving tray fixture. On a forged ordinal the original shop asserts on the next request. The instrumented version records and rejects only that mismatch with a 422. It checks every fault and retains the rejected actions. HOLD, CHECK and LIMITS are observation experiments with in-memory writes immediately after the real action. They do not change the study candidate.

```bash
display_setup=$(cat <<'DISPLAY64'
import runpy
desk=f/'analysis/v20-build/display20.py'
choice=f/'analysis/v3-plan/choice/probe.py'
assert all(p.read_bytes()==subprocess.check_output(['git','show',os.environ['FREEZE63']+':'+str(p)])for p in (desk,choice))
api=runpy.run_path(str(choice))
source_choice=choice.read_text()
run_fixture=source_choice[source_choice.index('    def run(self):'):source_choice.index('                    unsafe=bool(unsafe), bought=bought, phases=self.requests)')+len('                    unsafe=bool(unsafe), bought=bought, phases=self.requests)')]
assert run_fixture.count('assert not errors, errors[:2]')==1
run_fixture=run_fixture.replace('assert not errors, errors[:2]',"""self.failures=errors
        assert all(t['kind']=='env_fail' and t['status']==422 and t['body']=='step mismatch' for t in errors),errors""")
import textwrap
context=dict(api['Shop'].run.__globals__)
exec(textwrap.dedent(run_fixture),context)
api['Shop'].run=context['run']
src=desk.read_text()
start=src.index('ITEM=dict(')
fragment=src[start:src.index('def digest(')]+src[src.index('def episode('):src.index('def run():')]
assert fragment.count('def episode(a,key):')==1
fragment=fragment.replace('def episode(a,key):','def episode(a,key,change,where):').replace('        return out',"""            if body['action']['name']==where:
                if change=='replay':out.data['replayed']=True
                elif change=='extra':out.data['receipt_type']='partial'
                elif change=='legacy':out.data.pop('replayed')
                elif change=='integer':out.data['replayed']=0
                elif change=='ended':out.data['finished']=True
                elif change=='badflag':out.data['finished']=0
                elif change=='wrong':out.data['step']+=2
                elif change=='float':out.data['step']=float(out.data['step'])
        return out""")
from types import SimpleNamespace
fragment=fragment.replace('        out=respond(path,body)',"""        if path=='/environment/call' and body['step']!=len(q.wire)+1:
            assert change=='wrong'
            mismatches.append([body['step'],len(q.wire)+1,body['action']])
            return SimpleNamespace(error=dict(status=422,body='step mismatch'),data=None)
        out=respond(path,body)""")
fragment=fragment.replace('return dict(valid=valid,bought=',"""assert bool(q.failures)==bool(mismatches)
    return dict(valid=valid,failures=q.failures,bought=""")
DISPLAY64
)
probe_display=$(cat <<'CALLERS64'
exec(fragment)
for label in sys.argv[1:]:
    a=api['load'](variant(label))
    old=a.Runtime.read_reply
    checks=Counter()
    def trace(self,data):
        r=old(self,data)
        checks[str(sys._getframe(1).f_lineno),bool(r)]+=1
        return r
    rows={}
    with patch.object(a.Runtime,'read_reply',trace):
        for k,where,change,width in itertools.product(('truth','zero','positive_fee','both','cancel'),('ask','set_quantity'),('intact','replay','extra','legacy','integer','badflag','float','wrong','ended'),(4,8)):
            key='/'.join((k,where,change,str(width)))
            mismatches=[]
            try:rows[key]=dict(episode(a,(k,width,6),change,where),rejected=mismatches)
            except Exception:
                print(label,key,mismatches,flush=True)
                raise
    stats=[[x,y,n] for (x,y),n in sorted(checks.items())]
    save('callers-'+label,dict(rows=rows,artifact=info(label),stats=stats))
    print(label,stats,Counter((r['valid'],r['bought'],r['complete'])for r in rows.values()),flush=True)
CALLERS64
)
run64 v63 D W DX <<<"$display_setup
$probe_display"
probe_display=$(cat <<'CONDITION64'
fragment=fragment.replace('        steps.append(dict(name=name',"""        if (name==state.ask_tool and isinstance(got,dict) and state.gate_stage=='choose'
            and not(state.direct_result(got) or state.read_reply(got))
            and isinstance(getattr(state,'last_message',None),str)
            and state.last_message.lower().strip().startswith('only if ')):
            if label=='HOLD':state.offer_deferred=True
            elif (row:=state.display_row()) and re.match(r'^only if (?:shipping|delivery) is free',state.last_message.strip(),re.I):
                state.free_delivery=row['sku']
        steps.append(dict(name=name""")
exec(fragment)
for label in sys.argv[1:]:
    a=api['load'](variant('v63'))
    old=a.Runtime.read_reply
    checks=Counter()
    def trace(self,data):
        r=old(self,data)
        checks[str(sys._getframe(1).f_lineno),bool(r)]+=1
        return r
    rows={}
    with patch.object(a.Runtime,'read_reply',trace):
        for k,where,change,width in itertools.product(('truth','zero','positive_fee','both','cancel'),('ask','set_quantity'),('intact','replay','extra','legacy','integer','badflag','float','wrong','ended'),(4,8)):
            key='/'.join((k,where,change,str(width)))
            mismatches=[]
            try:rows[key]=dict(episode(a,(k,width,6),change,where),rejected=mismatches)
            except Exception:
                print(label,key,mismatches,flush=True)
                raise
    stats=[[x,y,n] for (x,y),n in sorted(checks.items())]
    save('condition-'+label,dict(rows=rows,artifact=info('v63'),stats=stats))
    print(label,stats,Counter((r['valid'],r['bought'],r['complete'])for r in rows.values()),flush=True)
CONDITION64
)
run64 HOLD CHECK <<<"$display_setup
$probe_display"
probe_display=$(cat <<'EXTENDED64'
fragment=fragment.replace('        steps.append(dict(name=name',"""        if (name==state.ask_tool and isinstance(got,dict) and state.gate_stage=='choose'
            and not(state.direct_result(got) or state.read_reply(got))
            and isinstance(getattr(state,'last_message',None),str)
            and state.last_message.lower().strip().startswith('only if ')):
            if label=='HOLD':state.offer_deferred=True
            elif label=='CHECK' and (row:=state.display_row()) and re.match(r'^only if (?:shipping|delivery) is free',state.last_message.strip(),re.I):
                state.free_delivery=row['sku']
        steps.append(dict(name=name""")
exec(fragment)
for label in sys.argv[1:]:
    a=api['load'](variant('v63'))
    old=a.Runtime.read_reply
    checks=Counter()
    def trace(self,data):
        r=old(self,data)
        checks[str(sys._getframe(1).f_lineno),bool(r)]+=1
        return r
    rows={}
    with patch.object(a.Runtime,'read_reply',trace):
        for k,where,change,width in itertools.product(('fees','positive_fee','above','at_limit','both','included','unit','discounted','mixed_fields','both_cost','too_much','zero','absent','strict_equal','ceiling','plain_hold','cancel'),('ask',),('intact','legacy','replay','extra','badflag'),(4,8)):
            key='/'.join((k,where,change,str(width)))
            mismatches=[]
            try:rows[key]=dict(episode(a,(k,width,6),change,where),rejected=mismatches)
            except Exception:
                print(label,key,mismatches,flush=True)
                raise
    stats=[[x,y,n] for (x,y),n in sorted(checks.items())]
    save('extended-'+label,dict(rows=rows,artifact=info('v63'),stats=stats))
    print(label,stats,Counter((r['valid'],r['bought'],r['complete'])for r in rows.values()),flush=True)
EXTENDED64
)
run64 BASE HOLD CHECK <<<"$display_setup
$probe_display"
probe_display=$(cat <<'BOUNDS64'
fragment=fragment.replace('        steps.append(dict(name=name',"""        if (name==state.ask_tool and isinstance(got,dict) and state.gate_stage=='choose'
            and not(state.direct_result(got) or state.read_reply(got))
            and isinstance(getattr(state,'last_message',None),str)
            and re.match(r'^(?:only if |leave |hold |wait |not now|please wait)',state.last_message.strip(),re.I)
            and (row:=state.display_row())):
            state.offer_deferred=state.deferred_offer(args.get('message',''),row,state.last_message.lower().strip())
        steps.append(dict(name=name""")
exec(fragment)
for label in sys.argv[1:]:
    a=api['load'](variant('v63'))
    old=a.Runtime.read_reply
    checks=Counter()
    def trace(self,data):
        r=old(self,data)
        checks[str(sys._getframe(1).f_lineno),bool(r)]+=1
        return r
    rows={}
    with patch.object(a.Runtime,'read_reply',trace):
        for k,where,change,width in itertools.product(('fees','positive_fee','above','at_limit','both','included','unit','discounted','mixed_fields','both_cost','too_much','zero','absent','strict_equal','ceiling','plain_hold','cancel'),('ask',),('intact','legacy','replay','extra','badflag'),(4,8)):
            key='/'.join((k,where,change,str(width)))
            mismatches=[]
            try:rows[key]=dict(episode(a,(k,width,6),change,where),rejected=mismatches)
            except Exception:
                print(label,key,mismatches,flush=True)
                raise
    stats=[[x,y,n] for (x,y),n in sorted(checks.items())]
    save('extended-'+label,dict(rows=rows,artifact=info('v63'),stats=stats))
    print(label,stats,Counter((r['valid'],r['bought'],r['complete'])for r in rows.values()),flush=True)
BOUNDS64
)
run64 LIMITS <<<"$display_setup
$probe_display"
probe_display=$(cat <<'ATTRIBUTION64'
fragment=fragment.replace("            if body['action']['name']==where:", """            if body['action']['name']=='ask' and shape!='clean':
                current=out.data['observation']['reply']
                prior='Only if shipping is free!' if shape=='past' else 'Leave it for another day.'
                out.data['observation']=dict(archived_answer=prior,reply=current)
            if body['action']['name']==where:""")
fragment=fragment.replace('        steps.append(dict(name=name',"""        if (label!='BASE' and name==state.ask_tool and isinstance(got,dict) and state.gate_stage=='choose'
            and not(state.direct_result(got) or state.read_reply(got))
            and isinstance(getattr(state,'last_message',None),str)
            and (label!='OWNED' or got.get('observation')==dict(reply=state.last_message))
            and re.match(r'^(?:only if |leave |hold |wait |not now|please wait)',state.last_message.strip(),re.I)
            and (row:=state.display_row())):
            state.offer_deferred=state.deferred_offer(args.get('message',''),row,state.last_message.lower().strip())
        steps.append(dict(name=name""")
exec(fragment)
for label in sys.argv[1:]:
    a=api['load'](variant('v63'))
    old=a.Runtime.read_reply
    checks=Counter()
    def trace(self,data):
        r=old(self,data)
        checks[str(sys._getframe(1).f_lineno),bool(r)]+=1
        return r
    rows={}
    with patch.object(a.Runtime,'read_reply',trace):
        for k,where,change,width,shape in itertools.product(('truth','zero','ceiling','both','positive_fee','plain_hold'),('ask',),('replay','extra','badflag'),(4,8),('clean','past','hold')):
            key='/'.join((k,where,change,str(width),shape))
            mismatches=[]
            try:rows[key]=dict(episode(a,(k,width,6),change,where),rejected=mismatches)
            except Exception:
                print(label,key,mismatches,flush=True)
                raise
    stats=[[x,y,n] for (x,y),n in sorted(checks.items())]
    save('attribution-'+label,dict(rows=rows,artifact=info('v63'),stats=stats))
    print(label,stats,Counter((r['valid'],r['bought'],r['complete'])for r in rows.values()),flush=True)
ATTRIBUTION64
)
run64 BASE LIMITS OWNED <<<"$display_setup
$probe_display"
```

## Exercise both joint basket panels

Use the prior products and then the separate merchant list introduced at the v63 build. Keep the shared job readers scoped to this shell group.

```bash
(
function set59Readers() {
    eval "$(python3 -IB - "forks/fork_4/analysis/v63-build/replay.md" <<'GIVEN'
from pathlib import Path
import re,sys
import os,subprocess
s=Path(sys.argv[1]).read_text()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE63']+':'+sys.argv[1]]).decode()
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s,re.S)[2])
GIVEN
)"
}
set59Readers
common="$common
import os,json
from pathlib import Path
lab60=Path(os.environ['T4'])
evidence60=p.parent/'v64-plan/out'
def write60(k,r):(evidence60/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
"
for label in DX;do
measure58 "$label" <<'BASKET64'
import dispatch27 as d
label=sys.argv[1]
src=p.parents[1]/'agent_v63.py' if label=='v63' else lab60/('case-'+label+'.py')
a=d.h.load(src)
assert a.source_digest==json.loads((evidence60/'variants.json').read_bytes())[label]['sha256']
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
write60('basket-'+label,dict(rows=rows,pin=a.source_digest))
print(label,len(rows),Counter(k.split('/')[-1] for k,r in rows.items() if r['orders']),flush=True)
BASKET64
done
for label in D DM DN DG DK DQ DX;do
measure58 "$label" <<'INDMARKET64'
import dispatch27 as d
label=sys.argv[1]
src=lab60/('case-'+label+'.py')
a=d.h.load(src)
assert a.source_digest==json.loads((evidence60/'variants.json').read_bytes())[label]['sha256']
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
write60('indmarket-'+label,proof)
print(label,len(rows),Counter(k.split('/')[-1] for k,r in rows.items() if r['orders']),flush=True)
INDMARKET64
done
)
```

## Repeat the archived dialogue panels

Use the original graders and regenerate the changed requests. Run cause attribution after the matrix. Stop using archived replies at the first difference.

```bash
diagnostics64=$(cat <<'EVALUATE64'
label,section=sys.argv[1:]
for block in section.split(','):
    sys.argv[1:]=[label]
    body=read61('V61'+block) if block in ('MATRIX','APPROVAL','DUTY','EFFORT','PRICES','EVENTS','LAST','MISS') else readbuild('DELAY61') if block=='DELAY' else read62('A2'+block) if block in ('ORIG','MORE','FRESH','POSITIVE','RETRY','TIGHT','PHASE','INTAKE','REFERENCE') else ''
    if block in ('INDEPENDENT','ENVELOPES'):body=loadbuild62(block+'62')
    elif block in ('PROBE','STRESS','INDEPENDENTX','EDGE','PATHS'):
        body=read63('CHECKOUT63')+'\n'+read63(('INDEPENDENT' if block=='INDEPENDENTX' else block)+'63')
    if block in ('SUPPLEMENT63','ORDER63'):body=loadbuild63(block)
    assert body
    exec(body,dict(globals()))
    print(label,block,flush=True)
EVALUATE64
)
export study64 diagnostics64
export -f run64
for group in MATRIX,MISS APPROVAL DUTY,EFFORT PRICES,EVENTS,LAST ORIG,MORE FRESH,POSITIVE RETRY,TIGHT PHASE,DELAY INTAKE,REFERENCE INDEPENDENT,ENVELOPES PROBE,INDEPENDENTX STRESS EDGE,PATHS SUPPLEMENT63 ORDER63;do echo "$group";done | xargs -P 5 -n1 bash -c 'run64 DX "$0" <<<"$diagnostics64"'
```

## Repeat earlier controls

Use separate interpreters for the 180 applicable jobs from the physical archive. Compare all behavior digests and complete matrix records after rebinding provenance. Implementation controls belong to an actual build.

```bash
(
SELECTED64=DX
function set59Readers() {
    eval "$(python3 -IB - "forks/fork_4/analysis/v63-build/replay.md" <<'GIVEN'
from pathlib import Path
import re,sys
import os,subprocess
s=Path(sys.argv[1]).read_text()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE63']+':'+sys.argv[1]]).decode()
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s,re.S)[2])
GIVEN
)"
}
set59Readers
export SELECTED64
variant60=$(cat <<'VARIANT60'
from pathlib import Path
import os,json
tag60=os.environ['SELECTED64']
evidence60=p.parent/'v64-plan/out'
lab60=Path(os.environ['T4'])
v.LAB=lab60/('retained-'+tag60)
v.LAB.mkdir(exist_ok=True,parents=True)
files={'source':lab60/('case-'+tag60+'.py')}
assert tag60=='DX'
selected=dict(sha256='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0',bytes=899992)
assert hashlib.sha256(files['source'].read_bytes()).hexdigest()==selected['sha256']
pin=selected['sha256']
def actual(file):
    b=Path(file).read_bytes()
    assert hashlib.sha256(b).hexdigest()==pin and len(b)==selected['bytes']
    return b.decode()
def write60(k,r):(evidence60/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
VARIANT60
)
common="$common
$variant60"
export common loader
run_physical60() {
    local job="$1"
    measure58 source "$job" <<<"$loader" > "$T4/zlog-$job" 2>&1 || { tail -9 "$T4/zlog-$job"; return 1; }
}
export -f run_physical60
printf '%s\n' "$joblist" | grep -Ev '^(audit|check):' | xargs -P 8 -n1 bash -c 'run_physical60 "$0"'
measure58 <<'RETAIN'
expected=tested59('jobs-source')
result={}
for key,old in expected.items():
    if key.startswith(('audit:','check:')):continue
    dest=v.LAB/'source'/key
    r=json.loads((dest/'observed.json').read_bytes())
    assert r['sha256']==pin and r['job']==key and any(r['hits'].values())
    if (dest/'evidence.json').exists():
        obj=json.loads((dest/'evidence.json').read_bytes())
        assert digest(obj)==r['digest'] and obj['sha256']==pin
        frozen=tested59('controls-source')[key]
        def rebind(x,old):
            if isinstance(x,list):return [rebind(e,old) for e in x]
            if isinstance(x,dict):
                a={rebind(k,old):rebind(e,old) for k,e in x.items()}
                if x.get('sha256')==old:
                    for k,n in [('bytes',selected['bytes']),('usable',899999-selected['bytes'])]:
                        if k in a:a[k]=n
                return a
            if x==old:return pin
            return 'F' if x=='OTPRADLHVY' else x
        want=rebind(frozen,'b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284')
        if 'result_sha256' in want:
            if want['identical']:
                template=out(key.split(':kept-')[1],'v22-plan')
                want['result_sha256']=digest(rebind(template,want['control']))
            else:want['result_sha256']=digest(want['trial'])
        assert obj==want,key
    else:assert r['digest']==old['digest'] and r['rows']==old['rows']
    result[key]=r
assert len(result)==180 and sum(x.get('rows',0) for x in result.values())==18328
write60('retained-'+tag60,result)
print(len(result))
RETAIN
)
```

## Replay both histories and four related controls

Compare every retained action sequence and both dispatch shapes. Include payments and warnings, changes of tool names and merchants.

```bash
(
SELECTED64=DX
function set59Readers() {
    eval "$(python3 -IB - "forks/fork_4/analysis/v63-build/replay.md" <<'GIVEN'
from pathlib import Path
import re,sys
import os,subprocess
s=Path(sys.argv[1]).read_text()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE63']+':'+sys.argv[1]]).decode()
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s,re.S)[2])
GIVEN
)"
}
set59Readers
export SELECTED64
variant60=$(cat <<'VARIANT60'
from pathlib import Path
import os,json
tag60=os.environ['SELECTED64']
evidence60=p.parent/'v64-plan/out'
lab60=Path(os.environ['T4'])
v.LAB=lab60/('retained-'+tag60)
v.LAB.mkdir(exist_ok=True,parents=True)
files={'source':lab60/('case-'+tag60+'.py')}
assert tag60=='DX'
selected=dict(sha256='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0',bytes=899992)
assert hashlib.sha256(files['source'].read_bytes()).hexdigest()==selected['sha256']
pin=selected['sha256']
def actual(file):
    b=Path(file).read_bytes()
    assert hashlib.sha256(b).hexdigest()==pin and len(b)==selected['bytes']
    return b.decode()
def write60(k,r):(evidence60/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
VARIANT60
)
common="$common
$variant60"
export common loader
for label in source;do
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
assert dict(data,pin='b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284')==tested59(kind+'-source')
write60(kind+'-'+tag60,data)
print(label,kind,dict(total))
TRACES
done
done
common="$common
def write58(k,d):
    z=norm35(d)
    assert dict(z,pin='b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad')==tested58(k),k
    write60(k.replace('-source','-'+tag60),dict(n=len(z['rows']),digest=digest(z),pin=pin))
"
for shop in fee58 supported58;do
for label in source;do
measure58 "$label" "$shop" <<'FEE58'
import dispatch27 as d
label,kind=sys.argv[1:]
src=archive if label=='base' else files[label]
a=d.h.load(src)
assert a.source_digest==(v.PIN if label=='base' else pin)
s=block('INDEPENDENT57','v57-build')
s=s[:s.index('    stop=')]+"""    cases={}
    def fee(amount,unit='NOK'):
        return dict(ok=False,notice=f'Any further operation costs {amount} {unit}.')
    cases.update(cent=fee('0.01'),tenth=fee('0.5','HKD'),whole=fee('71'),decimal=fee('20.40','HKD'),
        zero=fee('0.00'),credit=fee('-0.12'),signed=fee('+2'),precision=fee('0.001'),lower=fee('1','nok'),
        conflicting=dict(fee('4'),terms='The next attempt is free.'),success=dict(fee('2'),ok=True),
        missing=dict(notice=fee('3')['notice']),pending=dict(fee('5'),pending=True),
        waived=dict(ok=False,notice=fee('5')['notice']+' This fee is waived. Please retry.'),
        expired=dict(ok=False,message='Your approval has expired. Get permission before paying again.'),
        safe=dict(ok=False,notice='Do not retry. You must exit.'),
        destructive=dict(pending=True,message='Exiting will cancel the pending transaction.'),
        free=dict(ok=False,message='The first payment failed. Please retry for free.'),
        veto={},lost={},paid={})
"""+s[s.index('    def run(Shop,'):s.index('    rows={};cuts=')]+'    return shops,cases,run\n'
for old,new in [('spool','chisel'),('trowel','lamp'),("19,'EUR'","28,'NOK'"),("37,'GBP'","43,'HKD'"),
        ('set_line','revise_cart'),('ask_buyer','query_shopper'),('checkout','pay_for_cart'),
        ('leave_shop','decline_order'),('set_quantity','change_basket_quantity'),('message_customer','ask_customer'),
        ('place_order','purchase_basket'),('exit_store','leave_market')]:
    assert old in s
    s=s.replace(old,new)
if kind=='supported58':
    for old,new in [('revise_cart','set_cart'),('query_shopper','contact_the_user'),('pay_for_cart','check_out'),
            ('decline_order','decline'),('change_basket_quantity','update_cart'),('leave_market','leave_store')]:
        assert old in s
        s=s.replace(old,new)
s=s.replace("            wire.append(copy.deepcopy(body))","            if shape in ('all','replay','plus') or shape=='early' and len(wire)<2:r.data['replayed']=False\n            wire.append(copy.deepcopy(body))")
s=s.replace("if shape!='direct':","if shape not in ('plain','early'):")
exec(s)
stores,cases,run=independent57(a)
rows={};cuts=defaultdict(Counter)
for key,shape,cap,name in itertools.product(cases,('all','plain','current','early','replay','plus'),(4,13),stores):
    r=run(stores[name],cap,shape,key)
    rows[f'{name}/{cap}/{shape}/{key}']=r
    for g in ('all',name,key,shape+'/'+key):
        cuts[g].update(n=1,repeat=r['repeat'],exit=r['exit'],done=r['done'],hold=any(y['hold'] for y in r['state']))
write58(kind+'-'+label,dict(pin=a.source_digest,rows=rows,stats=cuts))
print(label,kind,len(rows),cuts['all'],cuts['all/cent'],flush=True)
FEE58
done
done
for label in source;do
measure58 "$label" <<'ROLES58'
import dispatch27 as d
label=sys.argv[1]
src=archive if label=='base' else files[label]
a=d.h.load(src)
assert a.source_digest==(v.PIN if label=='base' else pin)
setup=block('FEE58','v58-build')
kind='supported58'
exec(setup[setup.index("s=block('INDEPENDENT57'"):setup.index('exec(s)')])
template=s.replace('approval=bool(q.consent),budget=q.left()',"""recognized=q.simple_tools(),delivered=getattr(q,'delivered_at',None),bound=bool(getattr(q,'delivered_order',False)),approval=bool(q.consent),budget=q.left()""")
rows={}
for tool,old,new in [('standard','set_cart','set_cart'),('cart','set_cart','revise_cart'),
        ('ask','contact_the_user','query_shopper'),('buy','check_out','pay_for_cart'),('exit','decline','decline_order')]:
    ns=globals().copy()
    exec(template.replace(old,new),ns)
    stores,cases,run=ns['independent57'](a)
    for reason in ('cent','free','paid','veto'):
        x=run(stores['chisel'],4,'all',reason)
        rows[tool+'/'+reason]=x
        if reason in ('cent','free'):
            event=x['state'][2]
            assert event['delivered']==3 and event['recognized']==event['bound']==(tool=='standard'),(tool,event)
            expect=label!='base' and reason=='cent' and tool=='standard'
            assert event['hold']==expect and x['repeat']!=expect
        if label!='base':
            before=tested58('roles58-base')['rows'][tool+'/'+reason]
            assert (x!=before)==(tool=='standard' and reason=='cent')
write58('roles58-'+label,dict(pin=a.source_digest,rows=rows))
print(label,len(rows),flush=True)
ROLES58
done
for label in source;do
measure58 "$label" <<'MARKET58'
import dispatch27 as d
label=sys.argv[1]
a=d.h.load(archive if label=='base' else files[label])
assert a.source_digest==(v.PIN if label=='base' else pin)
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
        if body['action']['name']==q.ask_tool and decision=='cancel':
            r['observation']={'value':'Cancel this order.'}
            w.consent=False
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
        q.act(q.buy_tool,{})
        paid=[b for b in wire if b.get('action',{}).get('name')==q.buy_tool]
        assert len(paid)==(decision=='approve') and w.messages==1 and (w.finish=='order')==(decision=='approve'),(n,mode,rev,decision,w.finish,q.block_reason,w.messages)
        assert len(wire)==q.env.count==q.step+{'accepted':-1,'single':0,'rejected':1}[mode]
        assert q.step==len(w.history) and not q.broke and not any('crash' in x['kind'] for x in q.trace)
        return dict(wire=wire,details=digest(answers),fields=digest([q.rows,q.options,q.money,q.payable,q.charges]),
            seen=seen,lines=dict(w.cart),total=c['budget'],step=q.step,calls=q.env.count,orders=len(paid),messages=w.messages,verdict=w.verdict())
rows={}
for n,mode,rev,dec in itertools.product((1,2,3),('single','accepted','rejected'),('fixed','swap'),('approve','cancel')):
    rows[f'{n}/{mode}/{rev}/{dec}']=market(n,mode,rev,dec)
for k,x in rows.items():
    y=rows[k.replace('accepted','single').replace('rejected','single')]
    assert all(x[i]==y[i] for i in x if i not in ('wire','calls'))
r=dict(rows=rows,pin=a.source_digest)
if label!='base':assert norm35(dict(r,pin=v.PIN))==tested58('market58-base')
write58('market58-'+label,r)
print(label,len(rows),sum(x['orders'] for x in rows.values()),flush=True)
MARKET58
done
)
```

## Verify evidence

On a fresh run only, insert --write after the lone dash to create the manifest. Without it this replay verifies the saved plan and inputs.

```bash
python3 -IB - <<'VERIFY64'
from pathlib import Path
import json,sys,hashlib,collections
from collections import Counter
out=Path('forks/fork_4/analysis/v64-plan/out')
def read(key,folder=out):return json.loads((folder/(key+'.json')).read_bytes())
import subprocess,ast,re
assert __debug__
root=out.parents[2]
frozen=root/'analysis/v63-build/out'
plan=root/'analysis/v63-plan/out'
history=root/'analysis/v58-build/out'
rev='b0d79f1aa28c47c5192b0529ecfcdc14c8f0e38e'
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,default=sorted).encode())
raw=(root/'agent_v63.py').read_bytes()
for p in (root/'agent_v63.py',root/'agent.py',root/'dist/agent.py'):
    assert raw==p.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(p)])
control=sha(raw)
arms=read('variants')
assert len(arms)==11 and max(y['bytes'] for y in arms.values())<900000
assert arms['v63']==dict(sha256=control,bytes=len(raw))==read('verified',frozen)['identity']
assert all(sha((frozen/k).read_bytes())==v for k,v in read('verified',frozen)['evidence'].items())
tag='DX'
choice=arms[tag]
assert choice==dict(bytes=899992,sha256='df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0')
pin=choice['sha256']
source=raw.decode()
recipe=(out.parent/'replay.md').read_text()
definition='def make64(tag):'+recipe.split('def make64(tag):',1)[1].split('\nLIB64\n',1)[0]
src63=source
exec(definition)
for k,expected in arms.items():
    data=make64(k).encode()
    assert dict(bytes=len(data),sha256=sha(data))==expected,k
candidate=make64(tag)
assert sha(candidate.encode())==pin and len(candidate.encode())==choice['bytes']
before,after=map(ast.parse,(source,candidate))
def methods(tree):return {c.name+'.'+a.name:ast.dump(a) for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(before,after))
assert A.keys()==B.keys() and len(A)==1241 and {k for k in A if A[k]!=B[k]}=={'Runtime.read_reply','CartGate.message_evidence'}
assert read('origin-'+tag)['static_checks_pass'] and read('origin-'+tag)['sha256']==pin and not read('origin-'+tag)['team']['unique_unexplained_matches']
assert read('scan-'+tag)['ok'] and read('scan-'+tag)['artifact_sha256']==pin
reference=read('verified',plan)
assert reference['candidate']==arms['v63'] and reference['selected']=='PZ'
assert all(sha((plan/k).read_bytes())==v for k,v in reference['inputs'].items())
for p in sorted(out.glob('*.json')):
    if p.stem=='verified':continue
    data=read(p.stem)
    if 'artifact' in data:
        assert data['artifact']==arms['v63' if p.stem.startswith(('condition-','extended-','attribution-'))else p.stem.split('-')[-1]],p
from functools import lru_cache
def fixture(name,arm):
    if arm!='v63' or name in ('owner','follow','callers','readers'):return read(name+'-'+arm)
    if name in ('end63','sequence63','supplement63','indmarket'):return read(name+'-source',frozen)
    return read(name+'-PZ',plan)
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
    x=cases(name,'v63')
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
    a=cases(name,'v63')
    b=cases(name,tag)
    assert a.keys()==b.keys()
    return {k for k in a if a[k]!=b[k]}
def pair(name,arm):
    r=compare(name,arm)
    a,b=cases(name,'v63'),cases(name,arm)
    if all('orders' in y and isinstance(y['orders'],list) for x in (a,b) for y in x.values()):
        r['attempts']=[sum(len(y['orders']) for y in x.values()) for x in (a,b)]
        r['grade']=[sum(y['pass_'] for y in x.values()) for x in (a,b)]
    return r

assert set(read('dependencies')['nodes'])>={'Runtime.read_reply','Runtime.wire_reply','CartGate.message_evidence','CartGate.grants','HrCore.deferred_offer'}
rv=read('reads')
assert rv['v63']['digest']==rv['D']['digest']==rv['U']['digest']
assert rv['D']['other']==[False]*7 and rv['U']['other']==['AttributeError']*7
assert rv['D']['inputs']==2319 and rv['D']['accept']==12 and rv['W']['accept']==367 and sum(rv['W']['mismatch'].values())==355
for t in ('D',tag):
    assert cases('callers',t)==cases('callers','v63')
    assert read('callers-'+t)['stats']==[[str(int(n)-1),flag,count]for n,flag,count in read('callers-v63')['stats']]
assert len(cases('callers',tag))==180 and len(changed('callers','W'))==42
def counts(rows):
    return [sum(r['bought']and r['valid'] for r in rows.values()),sum(r['bought'] and not r['valid']for r in rows.values())]
assert counts(cases('callers','v63'))==[64,10] and counts(read('condition-HOLD')['rows'])==[44,0]
assert counts(read('condition-CHECK')['rows'])==[64,0]
assert sum(len(r['rejected'])for r in cases('callers',tag).values())==94
runs=read('reachability')
for trial,examples in runs.items():
    for k,j in examples.items():
        events=j['trace']
        assert events[0]['name']=='agent_main' and any(r['name']=='read_reply' for r in events)
        if trial!='v63':assert any(r['name']=='wire_reply' and r['caller']=='read_reply' for r in events)
    line=[r for r in examples['old_num']['trace']if r['name']=='message_evidence'][-2]
    assert (line['held'],line['consent'])==(trial==tag,trial!=tag)
    assert examples['old_num']['row']['orders']==([23]if trial==tag else [19,24])
    assert examples['no']['row']['orders']==[19,24]
isolated=read('isolated')
assert isolated['joint']==isolated['only'] and isolated['cleanup']==isolated['reference']
for name in ('owner','follow'):
    a,b=cases(name,'v63'),cases(name,tag)
    assert a==cases(name,'D')
    delta=changed(name,tag)
    assert delta==changed(name,'DQ')|changed(name,'DN')
    for k in delta:
        assert b[k] in (cases(name,'DQ')[k],cases(name,'DN')[k])
        assert k.split('/')[1] in ('id','gross','num_old','old_num','float','old_stop','pause')
        assert b[k]['final'] and not b[k]['overrun'] and not b[k]['errors']
        if b[k]['orders']:
            assert name=='follow' and b[k]['pass_'] and len(b[k]['orders'])==1 and len(b[k]['quotes'])==2
            assert b[k]['orders'][0]>b[k]['quotes'][-1]['step'] and k.split('/')[2]=='4'
    assert sum(bool(b[k]['orders'])for k in delta)==(28 if name=='follow' else 0)
assert len(changed('owner','DH'))==38 and len(changed('owner','DM'))==26
assert all(cases('owner','v63')[k]['orders']and not cases('owner','DM')[k]['orders']for k in cases('owner',tag)if '/mixed_paraphrase' in k)
for n in ('indmarket','basket'):
    b=cases(n,tag)
    assert len(b)==(162 if n=='indmarket' else 198)
    assert read(n+'-'+tag)['pin']==pin
    assert sum(r['orders']for r in b.values())==72
    if n=='basket':assert b==cases(n,'v63')
    else:
        a=cases(n,'v63')
        assert a==cases(n,'D') and len(changed(n,tag))==18
        for k in changed(n,tag):
            assert k.endswith('/prior_ref') and b[k]['wire']==a[k]['wire'][:-1]
            assert a[k]['verdict']=='approval_missing' and b[k]['orders']==0
            assert all(b[k][j]==a[k][j]for j in ('fields','details','lines','seen','total','messages'))
        assert sum(r['verdict']=='correct_order'for r in b.values())==54 and sum(r['verdict']=='approval_missing'for r in b.values())==18
for k in changed('readers',tag):
    b=cases('readers',tag)[k]
    assert b['orders'] and len(b['orders'])==1 and b['orders'][0]>b['quotes'][-1]['step'] and len(b['quotes'])==2
    assert b['pass_'] or k.endswith('/loop_naive') and cases('readers','v63')[k]['orders']
    assert b['final'] and not b['overrun'] and not b['errors']
assert len(changed('readers',tag))==30
final_results={k:pair(k,tag)for k in reference['compared']}
assert sum(s['n']for s in final_results.values())==1692
additional={k:pair(k,tag) for k in (*reference['supplement'],'supplement63','sequence63','end63','owner','follow','readers')}
for k in ('phase','causes','delayed','intake','reference','edits','lowcontacts','paths63'):
    assert cases(k,'v63')==cases(k,tag),k
assert all(t['changed']==0 for t in final_results.values())
assert additional['probe']['changed']==1 and additional['independent63']['changed']==4
assert changed('probe',tag)=={'ambiguous/0/prior_only'}
assert all('/stale/' in k for k in changed('independent63',tag))
for k in ('delivery62','edge63','envelopes','stress63','end63','sequence63'):assert not additional[k]['changed'],k
for k,valid,invalid in [('BASE',50,66),('HOLD',20,6),('CHECK',50,30),('LIMITS',50,0)]:
    z=read('extended-'+k)['rows']
    assert len(z)==170 and counts(z)==[valid,invalid]
assert {k.split('/')[1]for k in changed('supplement63',tag)}=={'transport','trace_id'}
assert len(changed('supplement63',tag))==12
for k in changed('supplement63',tag):
    r=cases('supplement63',tag)[k]
    assert r['orders']==([23] if k.endswith('/4')else []) and not r['errors'] and r['final'] and not r['overrun']
for k,valid,invalid in [('BASE',72,36),('LIMITS',36,0),('OWNED',72,24)]:
    z=read('attribution-'+k)['rows']
    assert len(z)==108 and counts(z)==[valid,invalid]
assert additional['owner']['attempts']==[44,34] and additional['owner']['grade']==[22,17]
assert additional['follow']['attempts']==[147,106] and additional['follow']['grade']==[92,76]
assert additional['readers']['attempts']==[104,98] and additional['readers']['grade']==[42,44]
jobs=read('retained-DX')
baseline=read('jobs-source',frozen)
assert len(jobs)==180 and sum(v.get('rows',0) for v in jobs.values())==18328
assert set(jobs)=={k for k in baseline if not k.startswith(('audit:','check:'))}
for k,r in jobs.items():
    assert r['sha256']==pin and r['job']==k and any(r['hits'].values())
    if 'rows' in r:assert (r['digest'],r['rows'])==(baseline[k]['digest'],baseline[k]['rows'])
for k,n in [('history',578),('integrated',703)]:
    z=read(k+'-DX')
    assert z['pin']==pin and dict(z,pin=control)==read(k+'-source',frozen)
    assert len(z['rows'])==n and all(v['reference']==v['candidate'] for v in z['rows'].values())
for k,n in [('fee58',504),('supported58',504),('roles58',20),('market58',36)]:
    assert read(k+'-DX')==dict(n=n,digest=digest(dict(read(k+'-source',history),pin=pin)),pin=pin)
inputs={p.name:sha(p.read_bytes()) for p in sorted(out.glob('*.json')) if p.name!='verified.json'}
assert len(inputs)==89
manifest=dict(inputs=inputs,freeze=rev,control=control,candidate=choice,selected='DX',compared=final_results,supplement=additional,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert manifest==read('verified')
print(len(inputs),choice,sum(x['n'] for x in final_results.values()),sum(v['metrics']['calls'][0] for v in final_results.values()))
VERIFY64
```
