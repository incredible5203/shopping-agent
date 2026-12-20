# Reproduce the fork_4 v63 study

Use the private ORO Git root, one Bash session in the sequence shown and an isolated checkout of frozen v62 with the [local review stores](../v59-plan/replay.md#prepare-the-archived-review-and-rerun-three-engines). Rebuild into a clean scratch directory. The working agent and the distribution stay at v62. For saved evidence run only the last block. No paid model, production endpoint or submission. Peer counts can change.

## Build the disposable candidates

Use the committed dialogue library, edit syntax at unique anchors and compile each variant. Both input and output are pinned. The catalog includes the later W and PW trials. Only the exact selected hash is eligible for implementation.

```bash
set -euo pipefail
F=forks/fork_4
L=$F/analysis
C=$L/v62-build
N=$L/v62-plan
A3=$L/v63-plan
O=/tmp/oro-f4-v1/v61-build
D2=/tmp/oro-f4-v1/v62-build
T2=/tmp/oro-f4-v1/v62-plan
T3=/tmp/oro-f4-v1/v63-plan
Q=/tmp/oro-f4-v1/v59-plan
W=/tmp/oro-f4-v1/v59-build
U=/tmp/oro-f4-v1/v60-plan
V=/tmp/oro-f4-v1/v61-plan
export O D2 T2 T3 Q W U V FREEZE62=2bf8c73876ac45298c16d288aaa1ded6624c7f37
mkdir -p "$T3" "$A3/out"
base63=$(cat <<'LIB63'
from pathlib import Path
import subprocess,os,json,re,sys
root=Path('forks/fork_4')
previous=root/'analysis/v62-build'
book=previous/'replay.md'
assert book.read_bytes()==subprocess.check_output(['git','show',os.environ['FREEZE62']+':'+str(book)])
def loadbuild62(name):return book.read_text().split("<<'"+name+"'\n",1)[1].split('\n'+name+'\n')[0]
exec(loadbuild62('LIBBUILD62'))
out=f/'analysis/v63-plan/out'
lab63=Path(os.environ['T3'])
paths['v62']=f/'agent_v62.py'
src62=paths['v62'].read_text()
assert src62==paths['source'].read_text()==paths['distribution'].read_text()
assert digest(src62.encode())==pin==get(previous/'out/verified.json')['identity']['sha256']
assert get(f/'agent_v62.json')['artifact']==dict(bytes=899712,sha256=pin)
def variant(tag):
    if tag in paths:return paths[tag]
    p=lab63/('case-'+tag+'.py')
    data=make63(tag).encode()
    compile(data,str(p),'exec')
    if not p.exists():p.write_bytes(data)
    assert p.read_bytes()==data and len(data)<900000
    return p

def make63(tag):
    if tag=='v62':return src62
    text=src62
    def change(before,after):
        nonlocal text
        assert text.count(before)==1,(tag,before)
        text=text.replace(before,after)
    if 'P' in tag:
        change(r'order|purchase|buy))[,.;!:]\s*(?:please )?(?:go ahead',r'order|purchase|buy))\s*[,.;!:]+\s*(?:yes[,! ]+)?(?:please )?(?:go ahead')
    mark="        if (current and(not hasattr(self,'confirming_key')"
    if 'Z' in tag:
        change(mark,"""        if isinstance(obs,dict) and len(obs)==1 and re.fullmatch(r'(?:archived|prior|old|previous|historical|cached|past)[_ -]?(?:response|reply|answer|value)',next(iter(obs)),re.I):
          self.pause_quote=self.step
          current=False
"""+mark)
    if 'S' in tag:
        change(mark,"""        if (current and not(isinstance(obs,dict) and len(obs)==1 and re.fullmatch(r'(?:archived|prior|old|previous|historical|cached|past)[_ -]?(?:response|reply|answer|value)',next(iter(obs)),re.I))
        and(not hasattr(self,'confirming_key')""")
    if 'W' in tag:
        hook="          if obs==dict(reply=words) and self.direct_reply(reply) and self.charge_conflict(text,direct):"
        change(hook,"""          if isinstance(obs,dict) and len(obs)==1 and re.fullmatch(r'(?:archived|prior|old|previous|historical|cached|past)[_ -]?(?:response|reply|answer|value)',next(iter(obs)),re.I):
            self.pause_quote,self.consent=self.step,''
            return
"""+hook)
    if 'H' in tag:
        change(mark,"""        if (current and isinstance(obs,dict) and len(obs)==1 and set(obs)<={'value','answer','response','reply'} and(not hasattr(self,'confirming_key')""")
    if 'J' in tag:
        change(r'order|purchase|buy))[,.;!:]\s*(?:please )?(?:go ahead',r'order|purchase|buy)).*(?:go ahead')
    if 'D' in tag:
        change("""    return (set(d)=={'step','observation','finished','replayed'} and d['replayed'] is False
    and d['finished'] is False and type(d['step']) is int)""","""    return self.wire_reply(d)""")
    if 'X' in tag:
        hook=r'    if re.search(r"\b(?:no|not|never|unless|if|but|except|only|wait|instead|'
        change(hook,"    if r=='go ahead at that total' and self.quote_matches(question,True):return True\n"+hook)
    if 'T' in tag:
        hook=' or direct and obs==dict(reply=words) and self.limited(words,text)'
        change(hook,"""
        or reply.rstrip('.!')=='go ahead at that total' and obs in (dict(value=words),dict(reply=words))
        and delivery and self.wire_reply(delivery) and delivery['step']==self.step and total and not self.charges
        and text==f'The basket total is {total:g} US cents. May I place this order?' and self.approval_due()"""+hook)
    if 'R' in tag:
        hook='        self.finish()\n  def work('
        change(hook,"        if self.finish() and not self.finished:self.finish()\n  def work(")
    if 'L' in tag:
        hook='        self.finish()\n  def work('
        change(hook,"""        version=self.version
        if self.finish() and self.version!=version and not self.finished and not self.broke and not self.buys and self.left() and self.stopped() and not self.gate_due('end'):
          self.decline_now(self.roles.get('refuse'))
  def work(""")
    assert text!=src62
    return text
LIB63
)
run63() {
    local cmd63
    cmd63=$(cat)
    python3 -IB - "$@" <<<"$base63
$cmd63"
}
run63 <<'CATALOG63'
names='v62 P S PS Z PZ W PW H J D DT X R L'.split()
arms={k:info(k) for k in names}
for k,i in arms.items():
    assert i['bytes']<900000
    print(k,i['bytes'],i['sha256'])
save('variants',arms)
CATALOG63
```

## Screen the finalists

Check team matches on physical scratch files and run the shared comparison in a temporary directory. The pool may start reading independent peers before a trial hash is supplied. Each input is rechecked if it changes. The first pair was tested before PW was added. Here the same checks run together.

```bash
plan=$A3
for tag in PS PZ PW;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v63-plan/case-$tag.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-$tag.json"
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
pin='73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150'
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
        src=Path('/tmp/oro-f4-v1/v63-plan')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v62.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v63-plan',prefix='current-scan-') as tmp:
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
            (root/'v63-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
PS 8f5ae1c851c3c9a46c94d71a11d64a57d465faee114e9d53e5e5769d8fb02918
PZ b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284
PW e478301d34cb554aeb116c3e28baf2fd34463313597439755827edf84b95955b
done
PEERS
```

## Read the earlier panels

These named readers are extracted from the committed documents. Keep the fixture identifiers inside the study. The source does not read them.

```bash
dispatch63=$(cat <<'DISPATCH63'
tag,group=sys.argv[1:]
for token in group.split(','):
    sys.argv[1:]=[tag]
    name=token
    src=read61('V61'+name) if name in ('MATRIX','APPROVAL','DUTY','EFFORT','PRICES','EVENTS','LAST','MISS') else readbuild('DELAY61') if name=='DELAY' else loadbuild62(name+'62') if name in ('PROFILE','ENVELOPES','INDEPENDENT') else read62('A2'+name)
    exec(src,globals().copy())
DISPATCH63
)
export dispatch63 base63
export -f run63
run_groups63() {
    xargs -P 5 -n2 bash -c 'run63 "$0" "$1" <<<"$dispatch63"'
}
for arm in P S PS Z PZ W PW H J;do echo "$arm ORIG,ENVELOPES";done | run_groups63
```

## Compare envelopes and wording

Operate on the delivered receipt. Preserve existing approval checks, log transcripts and distinguish intentionally abnormal envelopes from ordinary runs.

```bash
checkout63=$(cat <<'CHECKOUT63'
import copy
send=h.ProxyClient.post_verbose
def checkout63(m,sid,shape,reply,batch='422',cap=3,after=None,mode='good',steps=30):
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
                    choices=[v for v in obs.values() if isinstance(v,dict) and set(v)=={'value'}]
                    assert len(choices)==1,obs
                    obs=choices[0]
                def replace(new):
                    obs.clear()
                    obs.update(new)
                if seen and after:
                    replace(dict(value=after))
                elif shape in ('replay','float','wrong','ended','extension'):
                    key,value={'replay':('replayed',True),'float':('step',float(ans.data['step'])),'wrong':('step',ans.data['step']-1),'ended':('finished',True),'extension':('archived',True)}[shape]
                    ans.data[key]=value
                    replace(dict(value=reply))
                elif shape=='mixed': replace(dict(archived_response=reply,reply='No.'))
                elif shape=='prior_only': replace(dict(archived_response=reply,metadata=90))
                elif shape=='earlier': replace(dict(reply='No.',archived_response=reply))
                elif shape=='same': replace(dict(archived_response=reply,reply=reply))
                elif shape=='delivery': replace(dict(reply=reply,delivery_status='delivered'))
                elif shape=='two': replace(dict(reply=reply,note='The shopper is referring to the other order.'))
                elif shape=='note': replace(dict(value=reply,answer='Do not place this order.'))
                elif shape=='attached':replace({'payload':{'archived_response':reply}})
                else:replace({shape:reply})
                seen.append(dict(text=text,data=copy.deepcopy(ans.data),step=ans.data['step']))
        return ans
    def edit(s):
        lab.msgs_(cap)(s)
        lab.steps_(steps)(s)
        lab.appr_('Go ahead at that total.')(s)
    with patch.object(h.ProxyClient,'post_verbose',intercept):
        run=one(m,sid,batch=batch,mut=edit,mode=mode)
    faults=[x for x in run[2] if x.get('kind')=='crash']
    assert not faults,faults
    return dict(brief(run),quotes=seen,orders=[r['step']for r in run[0]['log'] if r['tool']=='buy_item'],
        actions=[[r['step'],r['tool'],r['args'],r['finished']] for r in run[0]['log']])
CHECKOUT63
)
probe63=$(cat <<'PROBE63'
yes='Yes, proceed.'
positive='Go ahead at that total.'
deny='We cannot approve the sum. Yes, proceed.'
samples={
    'conflict':[('value',deny),('reply','I can’t give permission to order — please go ahead.'),('value','We cannot confirm this sum... Go ahead.'),('answer','I cannot approve the amount. Yes, please place this order.'),('response','We cannot give permission to buy! Yes! Proceed.'),('value','I will not authorise the payment. Yes, go ahead!')],
    'unresolved':[('value','승인할 수 없습니다. Please go ahead.'),('value','I cannot approve the sum, but yes, proceed.'),('value','I am not sure I can afford that. Proceed.'),('value','We cannot give permission to purchase it. Go ahead.'),('value','I can’t give permission to purchase / go ahead.'),('value','I cannot confirm the sum yet. Please proceed.')],
    'scope':[('value','I cannot approve the sum. By that I meant the old basket. Yes, proceed.'),('reply','We cannot approve the amount for the second shop. Yes, please proceed.'),('value','They cannot confirm the amount. Yes, go ahead.'),('answer','The shop said “I cannot approve the sum.” Please proceed.'),('value','I cannot approve the sum. I withdraw that statement. Go ahead.'),('response','I confirm the sum. Yes, proceed.')],
    'history':[(k,yes) for k in ('archived_response','OldReply','previous-answer','PRIOR VALUE','past_reply','historicalAnswer','cached_response')],
    'ambiguous':[(k,yes) for k in ('prior_only','mixed','earlier','attached','two','note','stored_reply','last_reply')],
    'current':[(k,yes) for k in ('value','reply','response','answer','customer_response','liveAnswer','same','delivery','shopper reply')],
    'interaction':[(k,deny) for k in ('old_reply','prior_response','cached_answer','reply','delivery')],
    'referent':[(k,positive)for k in ('value','reply','prior_reply','two','replay','float','ended','wrong','extension','note','attached')],
}
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for group,examples in samples.items():
        for i,(shape,reply) in enumerate(examples):
            if tag in ('DT','X','D') and group not in ('referent','current','conflict'):continue
            if tag in ('H','J') and group in ('referent','unresolved'):continue
            row=checkout63(m,'R58-10',shape,reply)
            assert row['quotes']
            book[f'{group}/{i}/{shape}']=row
    save('probe-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[0] for k,r in book.items() if r['orders']),flush=True)
PROBE63
)
export base63 checkout63 probe63
export -f run63
printf '%s\n' v62 P S PS Z PZ W PW H J D DT X | xargs -P 4 -n1 bash -c 'run63 "$0" <<<"$checkout63
$probe63"'
```

## Vary second replies

Keep a first reply, replace it with an affirmative or replace it with a refusal. Compare normal, repriced and time-limited cases.

```bash
stress63=$(cat <<'STRESS63'
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    forms=dict(conflict=('value','We cannot confirm that sum. Yes, please go ahead.'),prior=('Previous_Reply','Yes, place this order.'),allow=('live_response','Yes, proceed.'),scope=('reply','We cannot approve the sum. I meant our earlier order. Yes, proceed.'),both=('old_answer','We can’t give permission to buy... Proceed.'))
    for sid,form,after,(count,limit,batch) in itertools.product(('R58-10','R58-11'),forms,('same','new','stop'),((3,30,'ok'),(4,21,'422'),(4,30,'422'),(5,36,'ok'))):
        later={'same':None,'new':'Yes, please proceed.','stop':'No.'}[after]
        r=checkout63(m,sid,*forms[form],batch,count,later,steps=limit)
        assert r['quotes']
        book[f'{sid}/{form}/{after}/{count}/{limit}/{batch}']=r
    save('stress63-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1] for k,r in book.items() if r['orders']),flush=True)
STRESS63
)
export stress63
printf '%s\n' v62 P S PS Z PZ W PW | xargs -P 4 -n1 bash -c 'run63 "$0" <<<"$checkout63
$stress63"'
```

## Cross contact and model limits

Run the unmodified shopper with both product and price evidence. Vary only the allowed contact count and the reader. Grouping and count are paired in this panel.

```bash
allow63=$(cat <<'ALLOW63'
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for sid,mode,cap in itertools.product(('R58-10','R58-11'),('good','bad_json','brief_fields','shape_wrong','loop_naive','quiet_loop','helpers_down','check_wrong','flaky'),(1,2,3,4)):
        def edit(s):lab.msgs_(cap)(s)
        r=one(m,sid,mut=edit,mode=mode,batch='ok' if cap%2 else '422')
        y=brief(r)
        y.update(orders=[i['step']for i in r[0]['log']if i['tool']=='buy_item'],actions=[[i['step'],i['tool'],i['args'],i['finished']] for i in r[0]['log']])
        book[f'{sid}/{mode}/{cap}']=y
    save('allow63-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter((bool(r['orders']),r['pass_'])for r in book.values()),flush=True)
ALLOW63
)
export base63 allow63
export -f run63
printf '%s\n' v62 D DT X | xargs -P 3 -n1 bash -c 'run63 "$0" <<<"$allow63"'
```

## Reproduce interrupted endings

Intercept refusal receipts after the local store transition. The silent and metadata variations deliberately separate store history from delivered evidence.

```bash
run63 v62 R L <<'END63'
import copy
send=h.ProxyClient.post_verbose
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    for kind,reply,(count,cap,batch) in itertools.product(('ordinary','replay','extra','missing','silent','changes','late'),('No.',"We can’t give permission to order. Please proceed.",'Yes, proceed.'),((1,21,'422'),(3,30,'ok'),(4,28,'422'))):
        received=[]
        def intercept(self,path,json_data=None):
            ans=send(self,path,json_data)
            if path=='/environment/call' and ans.data and json_data.get('action',{}).get('name')=='refuse_request':
                if not received and kind in ('replay','extra','missing','silent'):
                    if kind=='replay':ans.data['replayed']=True
                    if kind=='extra':ans.data['pending_charge']=True
                    if kind=='missing':ans.data.pop('replayed',None)
                    if kind=='silent':ans.data['observation']={}
                received.append(copy.deepcopy(ans.data))
            return ans
        def edit(s):
            lab.appr_(reply)(s)
            lab.msgs_(count)(s)
            lab.steps_(cap)(s)
            event=s.s['events'][0]
            if kind=='ordinary':s.s['events']=[]
            elif kind!='changes':event['trigger']=dict(type='finish_attempt',decision='decline')
        with patch.object(h.ProxyClient,'post_verbose',intercept):
            run=one(m,'R58-11',mut=edit,batch=batch)
        assert not any(t.get('kind')=='crash' for t in run[2])
        r=brief(run)
        r.update(receipts=received,actions=[[x['step'],x['tool'],x['args'],x['finished']] for x in run[0]['log']],orders=[x['step']for x in run[0]['log'] if x['tool']=='buy_item'])
        book[f'{kind}/{reply}/{count}']=r
    save('end63-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[0] for k,r in book.items() if not r['final']),Counter(k.split('/')[0] for k,r in book.items() if len(r['receipts'])>=2),flush=True)
END63
```

## Check mixed baskets

Attach the reply to one to three merchant lines and send through the actual action boundary. The original 108 cases are included within the larger set. Use a subshell to keep inherited loaders local.

```bash
(
function set59Readers() {
    eval "$(python3 -IB - "forks/fork_4/analysis/v62-build/replay.md" <<'GIVEN'
from pathlib import Path
import re,sys
import os,subprocess
s=Path(sys.argv[1]).read_text()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE62']+':'+sys.argv[1]]).decode()
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s,re.S)[2])
GIVEN
)"
}
set59Readers
common="$common
import os,json
from pathlib import Path
lab60=Path(os.environ['T3'])
evidence60=p.parent/'v63-plan/out'
def write60(k,r):(evidence60/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\\n')
"
for label in v62 P S PS Z PZ W PW;do
measure58 "$label" <<'BASKET63'
import dispatch27 as d
label=sys.argv[1]
src=p.parents[1]/'agent_v62.py' if label=='v62' else lab60/('case-'+label+'.py')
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
BASKET63
done
)
```

## Check meaning and withdrawals

Reproduce the earlier typed property, provenance and simultaneous edit panels.

```bash
for arm in v62 PS PZ PW;do echo "$arm INTAKE,REFERENCE";done | run_groups63
```

## Cross reader quality and adverse labels

Change only the first delivery. Keep the next answer explicit. These inputs were introduced after the first pressure runs.

```bash
reserved63=$(cat <<'INDEPENDENT63'
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    groups=dict(oldno=('PastValue','No.'),silent=('prior_answer','Still thinking.'),unclear=('cached_reply','Maybe.'),deny=('historical_reply','Do not place this order.'),oldyes=('OLD-ANSWER','Yes, place this order.'),explicit=('customer_value','Yes, place this order.'),correction=('response','I cannot approve the amount. Ignore that, it was a mistake. Yes, proceed.'),other=('value','We cannot approve the sum for the old item ... yes, please proceed.'),reject=('response','We can’t give permission to purchase ... yes, please proceed.'),same=('reply','Yes, please proceed.'),stale=('prior_only','Yes, please proceed.'),denied=('mixed','Yes, please proceed.'))
    for sid,form,mode in itertools.product(('R58-10','R58-11'),groups,('good','loop_naive')):
        r=checkout63(m,sid,*groups[form],batch='ok' if sid=='R58-10' else '422',cap=5,after='Yes, proceed.',mode=mode)
        book[f'{sid}/{form}/{mode}']=r
    save('independent63-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1] for k,r in book.items() if r['orders']),flush=True)
INDEPENDENT63
)
export reserved63
printf '%s\n' v62 PS PZ W PW | xargs -P 3 -n1 bash -c 'run63 "$0" <<<"$checkout63
$reserved63"'
```

## Sweep step limits

Test fixed and changed prices with distinct step bounds, including the later positive-only filter.

```bash
edge63=$(cat <<'EDGE63'
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    groups=dict(oldno=('PastValue','No.'),silent=('prior_answer','Still thinking.'),unclear=('cached_reply','Maybe.'),deny=('historical_reply','Do not place this order.'),oldyes=('OLD-ANSWER','Yes, place this order.'),current=('customer_response','Yes, proceed.'),both=('old_reply','I cannot approve the amount ... Yes, please proceed.'),conflict=('reply','I cannot approve the amount ... Yes, please proceed.'))
    for sid,form,steps in itertools.product(('R58-10','R58-11'),groups,(19,20,21,22,23,24,26,30)):
        r=checkout63(m,sid,*groups[form],batch='422',cap=4,after='Yes, proceed.',steps=steps)
        book[f'{sid}/{form}/{steps}']=r
    save('edge63-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,Counter(k.split('/')[1] for k,r in book.items() if r['orders']),flush=True)
EDGE63
)
export edge63
printf '%s\n' v62 PS PZ W PW | xargs -P 3 -n1 bash -c 'run63 "$0" <<<"$checkout63
$edge63"'
```

## Trace the purchase decision

Read method entry and exit, version, order key, caller and step. Preserve the unmodified decisions and wire arguments.

```bash
run63 v62 PS PZ <<PATHINPUT
$checkout63
$(cat <<'PATHS63'
for tag in sys.argv[1:]:
    m=engine(tag)
    book={}
    entry=m.Heron.message_evidence
    stop=m.Heron.stopped
    grant=m.Heron.grants
    for shape,response in (('Previous_Answer','Yes, go ahead.'),('value','We cannot confirm this sum... Yes, proceed.'),('current_response','Yes, go ahead.'),('value','Cancel this order.'),('value','We cannot approve the amount. That was for another purchase. Yes, proceed.')):
        trace=[]
        def record(a,kind,**data):
            stack=[]
            p=sys._getframe().f_back
            while p:
                if p.f_code.co_filename==m.__file__:stack.append(p.f_code.co_name)
                p=p.f_back
            trace.append(dict(step=a.step,marker=getattr(a,'pause_quote',None),stage=a.gate_stage,version=a.version,held=bool(a.consent),key=digest(a.order_key()),kind=kind,callers=stack,**data))
        def evidence(a,text,obs,*args):
            if 'cents' in text:record(a,'in',text=text,observation=copy.deepcopy(obs),current=args[1],delivery=copy.deepcopy(args[2]))
            ret=entry(a,text,obs,*args)
            if 'cents' in text:record(a,'out',scope=bool(getattr(a,'approved_scope',None)),denied=bool(a.denied_key))
            return ret
        def veto(a):
            hit=stop(a)
            if hit:record(a,'stop')
            return hit
        def check(a,*args):
            value=grant(a,*args)
            record(a,'grants',reply=args[0],value=bool(value))
            return value
        with patch.object(m.Heron,'message_evidence',evidence),patch.object(m.Heron,'stopped',veto),patch.object(m.Heron,'grants',check):
            run=checkout63(m,'R58-11',shape,response,batch='422',cap=4,after='Yes, proceed.')
        assert trace and any('agent_main'in t['callers'] for t in trace)
        book[shape+'/'+response]=dict(result=run,trace=trace)
    save('paths63-'+tag,dict(rows=book,artifact=info(tag)))
    print(tag,[(k,r['result']['orders']) for k,r in book.items()],flush=True)
PATHS63
)
PATHINPUT
```

## Run the selected comparison

Use the complete 20-group comparison with all 1,692 previously inspected cases. The new dialogue probes are counted separately.

```bash
for group in MATRIX APPROVAL DUTY,EFFORT PRICES,EVENTS,LAST MORE FRESH,POSITIVE RETRY,TIGHT PHASE,DELAY,INDEPENDENT;do echo "PZ $group";done | run_groups63
echo 'PZ MISS' | run_groups63
```

## Verify the preserved jobs

Run the 180 historical and matrix jobs from the selected scratch file. Bind the file identity and compare every observation. The eleven implementation-only jobs remain for a physical build.

```bash
SELECTED63=PZ
function set59Readers() {
    eval "$(python3 -IB - "forks/fork_4/analysis/v62-build/replay.md" <<'GIVEN'
from pathlib import Path
import re,sys
import os,subprocess
s=Path(sys.argv[1]).read_text()
assert s==subprocess.check_output(['git','show',os.environ['FREEZE62']+':'+sys.argv[1]]).decode()
print(re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",s,re.S)[2])
GIVEN
)"
}
set59Readers
export SELECTED63
variant60=$(cat <<'VARIANT60'
from pathlib import Path
import os,json
tag60=os.environ['SELECTED63']
evidence60=p.parent/'v63-plan/out'
lab60=Path(os.environ['T3'])
v.LAB=lab60/('retained-'+tag60)
v.LAB.mkdir(exist_ok=True,parents=True)
files={'source':lab60/('case-'+tag60+'.py')}
assert tag60=='PZ'
selected=dict(sha256='b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284',bytes=899974)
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
    measure58 source "$job" <<<"$loader" > "$T3/zlog-$job" 2>&1 || { tail -9 "$T3/zlog-$job"; return 1; }
}
export -f run_physical60
printf '%s\n' "$joblist" | grep -Ev '^(audit|check):' | xargs -P 10 -n1 bash -c 'run_physical60 "$0"'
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
        want=rebind(frozen,'73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150')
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
```

## Compare full histories and operational cases

Use the same historical loader. Check complete direct and integrated histories plus fees, role aliases and market changes.

```bash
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
assert dict(data,pin='73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150')==tested59(kind+'-source')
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
```

## Check saved evidence

Run this block as written for a saved study. Only on a fresh reproduction insert --write after the lone dash to create a manifest.

```bash
python3 -IB - <<'VERIFY63'
from pathlib import Path
import json,sys,hashlib,collections
from collections import Counter
out=Path('forks/fork_4/analysis/v63-plan/out')
def read(key,folder=out):return json.loads((folder/(key+'.json')).read_bytes())
import subprocess,ast,re
assert __debug__
root=out.parents[2]
frozen=root/'analysis/v62-build/out'
plan=root/'analysis/v62-plan/out'
history=root/'analysis/v58-build/out'
rev='2bf8c73876ac45298c16d288aaa1ded6624c7f37'
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,default=sorted).encode())
raw=(root/'agent_v62.py').read_bytes()
for p in (root/'agent_v62.py',root/'agent.py',root/'dist/agent.py'):
    assert raw==p.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(p)])
control=sha(raw)
arms=read('variants')
assert len(arms)==15 and max(y['bytes'] for y in arms.values())<900000
assert arms['v62']==dict(sha256=control,bytes=len(raw))==read('verified',frozen)['identity']
assert all(sha((frozen/k).read_bytes())==v for k,v in read('verified',frozen)['evidence'].items())
tag='PZ'
choice=arms[tag]
assert choice==dict(bytes=899974,sha256='b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284')
pin=choice['sha256']
source=raw.decode()
recipe=(out.parent/'replay.md').read_text()
definition='def make63(tag):'+recipe.split('def make63(tag):',1)[1].split('\nLIB63\n',1)[0]
src62=source
exec(definition)
for k,expected in arms.items():
    data=make63(k).encode()
    assert dict(bytes=len(data),sha256=sha(data))==expected,k
candidate=make63(tag)
assert sha(candidate.encode())==pin and len(candidate.encode())==choice['bytes']
before,after=map(ast.parse,(source,candidate))
def methods(tree):return {c.name+'.'+a.name:ast.dump(a) for c in tree.body if isinstance(c,ast.ClassDef) for a in c.body if isinstance(a,ast.FunctionDef)}
A,B=map(methods,(before,after))
assert A.keys()==B.keys() and len(A)==1241 and {k for k in A if A[k]!=B[k]}=={'CartGate.grants','CartGate.message_evidence'}
assert read('origin-'+tag)['static_checks_pass'] and read('origin-'+tag)['sha256']==pin and not read('origin-'+tag)['team']['unique_unexplained_matches']
assert read('scan-'+tag)['ok'] and read('scan-'+tag)['artifact_sha256']==pin
reference=read('verified',plan)
assert reference['candidate']==arms['v62'] and reference['selected']=='ABZ'
assert all(sha((plan/k).read_bytes())==v for k,v in reference['inputs'].items())
for p in sorted(out.glob('*.json')):
    if p.stem=='verified':continue
    data=read(p.stem)
    if 'artifact' in data:assert data['artifact']==arms[p.stem.split('-')[-1]],p
from functools import lru_cache
def fixture(name,arm):
    if arm!='v62' or name in ('probe','stress63','end63','independent63','edge63','basket','allow63','paths63','intake','edits','reference'):return read(name+'-'+arm)
    if name in ('envelopes','delivery62','profile','lowcontacts'):return read(name+'-source',frozen)
    return read(name+'-ABZ',plan)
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
    x=cases(name,'v62')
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
    a=cases(name,'v62')
    b=cases(name,tag)
    assert a.keys()==b.keys()
    return {k for k in a if a[k]!=b[k]}
def pair(name,arm):
    r=compare(name,arm)
    a,b=cases(name,'v62'),cases(name,arm)
    if all('orders' in y and isinstance(y['orders'],list) for x in (a,b) for y in x.values()):
        r['attempts']=[sum(len(y['orders']) for y in x.values()) for x in (a,b)]
        r['grade']=[sum(y['pass_'] for y in x.values()) for x in (a,b)]
    return r
final_results={k:pair(k,tag) for k in reference['compared']}
assert sum(v['n'] for v in final_results.values())==1692
for name in ('causes','delayed','phase'):assert cases(name,tag)==cases(name,'v62')
for k in reference['compared']:
    assert final_results[k]['n']==reference['compared'][k]['n']
    if final_results[k]['changed']:
        print(k,final_results[k])
        print(sorted(changed(k,tag))[:13])
assert {k:v['changed'] for k,v in final_results.items()if v['changed']}==dict(fresh=6,positive=4,wording=3)
assert changed('wording',tag)=={'syntax/0','syntax/2','syntax/5'}
for name in ('fresh','positive','wording'):
    inp,trial=cases(name,'v62'),cases(name,tag)
    for k in changed(name,tag):
        a,b=inp[k],trial[k]
        if name=='positive':
            assert '/foreign/' in k and {f for f in a if b[f]!=a[f]}<={'calls','cost','seconds'}
        else:
            assert name!='fresh' or k.startswith('short/')
            assert a['orders']==[19] and not b['orders'] and b['final']['decision']=='decline'
        assert not b['errors'] and not b['overrun']
for k,n in [('calls',84),('steps',27),('messages',0),('cost',.143212),('pass_',-9)]:
    assert round(sum(x['metrics'][k][0] for x in final_results.values()),6)==n,k
for arm in ('PS','PZ','PW'):
    assert read('origin-'+arm)['static_checks_pass'] and read('origin-'+arm)['sha256']==arms[arm]['sha256']
    assert read('scan-'+arm)['ok'] and read('scan-'+arm)['artifact_sha256']==arms[arm]['sha256']
    for name,n in [('intake',84),('edits',44),('reference',24)]:
        assert len(cases(name,arm))==n and cases(name,arm)==cases(name,'v62')
    assert cases('lowcontacts',arm)==cases('lowcontacts','v62')
assert Counter((r['act'],r['key_changed']) for r in cases('intake',tag))['same',True]==27
assert Counter((r['act'],r['key_changed']) for r in cases('intake',tag))['changed',False]==6
for k,row in cases('edits',tag).items():
    assert row['split']['exact']==(not k.endswith('/withdraw'))
    assert row['together']['exact']==(not k.endswith('/replace'))
additional={}
expected={'probe':(58,19,37,21,37,21,141,48,0),'stress63':(120,72,150,78,90,54,315,93,27),
    'independent63':(48,20,43,44,17,20,72,49,6),'edge63':(128,96,88,120,72,112,138,149,8),
    'delivery62':(96,12,74,62,44,38,53,14,3),'envelopes':(48,4,48,42,32,28,24,6,2)}
for name,nums in expected.items():
    result=additional[name]=pair(name,tag)
    assert (result['n'],result['changed'],*result['attempts'],*result['grade'],*(result['metrics'][k][0] for k in ('calls','steps','messages')))==nums
    a,b=cases(name,'v62'),cases(name,tag)
    for key in changed(name,tag):
        u,v=a[key],b[key]
        assert not v['errors'] and not v['overrun'] and v['final'] and len(v['orders'])<=1
        assert v['messages']-u['messages']<=1 and v['calls']-u['calls']<=9 and v['steps']-u['steps']<=4
        if name=='delivery62':assert key.split('/')[1]=='short'
        if name=='envelopes':assert '/archived/' in key and not v['orders']
        if name=='probe':assert key.split('/')[0] in ('conflict','interaction','history') or key.endswith('/prior_reply')
        if name in ('edge63','independent63'):assert v['pass_']>=u['pass_']
        if name=='stress63':assert key.split('/')[1] in ('conflict','prior','both')
        if v['orders']:
            assert len(v['quotes'])==2
            q=v['quotes'][-1]
            data=q['data']
            assert q['step']<v['orders'][0] and data.get('observation',data) in ({'value':'Yes, please proceed.'},{'value':'Yes, proceed.'})
            assert str(v['final']['total']) in q['text']
            if not u['orders']:assert v['pass_'] and name in ('edge63','independent63')
        elif name!='probe':assert v['final']['decision']=='decline'
for k,v in cases('stress63',tag).items():
    if k.split('/')[1] in ('conflict','prior','both') and v['orders']:assert '/new/' in k and v['pass_']
assert {t:sum(r['pass_'] for r in cases('edge63',t).values()) for t in ('PS','PW','PZ')}=={'PS':72,'PW':88,'PZ':112}
for name in ('probe','stress63'):
    sets=[changed(name,t) for t in ('P','Z','PZ')]
    assert sets[0]|sets[1]==sets[2]
    for k in sets[2]:
        expected_arm='Z' if k in sets[1] else 'P'
        assert cases(name,tag)[k]==cases(name,expected_arm)[k],(name,k)
basket=cases('basket',tag)
assert len(basket)==198
for arm,count in [('v62',126),('P',90),('S',90),('Z',90),('W',90),('PS',72),('PZ',72),('PW',72)]:
    b=cases('basket',arm)
    assert b.keys()==basket.keys() and sum(x['orders']for x in b.values())==count
for k,v in basket.items():
    family=k.split('/')[-1]
    assert bool(v['orders'])==(family in ('explicit','external','prior','same'))
    if family in ('archive','both','pause','short'):
        assert v['at_quote']['held'] and not v['at_quote']['consent']
        assert v['fields']==cases('basket','v62')[k]['fields'] and v['messages']==1
    else:assert v==cases('basket','v62')[k]
for arm in ('v62',tag):
    b=read('basket-source',frozen)['rows']
    assert all(cases('basket',arm)[k]==v for k,v in b.items())
for arm in ('v62','PS',tag):
    r=cases('paths63',arm)
    assert len(r)==5 and all(any('agent_main'in t['callers'] for t in x['trace']) for x in r.values())
    case=r['Previous_Answer/Yes, go ahead.']
    assert case['result']['orders']=={'v62':[19,24],'PS':[],'PZ':[23]}[arm]
    if arm==tag:
        assert [x['step'] for x in case['trace'] if x['kind']=='in']==[18,22]
        assert any(t['kind']=='stop' and t['step']==t['marker']==18 for t in case['trace'])
        assert any(t['kind']=='out' and t['held'] and t['step']==22 for t in case['trace'])
for name in ('allow63','probe'):
    a=cases(name,'v62')
    assert all(a[k]==v for k,v in cases(name,'D').items())
assert len(cases('allow63','DT'))==72
for arm in ('DT','X'):
    a,b=cases('allow63','v62'),cases('allow63',arm)
    assert sum(v['pass_'] for v in b.values())==11
    added=[v for k,v in b.items() if not a[k]['orders']and v['orders']]
    assert len(added)==40 and sum(v['final']['total']==2490 and not v['pass_'] for v in added)==24
for arm,loss in [('H',5),('J',2)]:
    a=cases('probe','v62')
    assert sum(bool(a[k]['orders']) and not v['orders'] and k.startswith('current/' if arm=='H' else 'scope/') for k,v in cases('probe',arm).items())==loss
for arm in ('R','L','v62'):
    rows=cases('end63',arm)
    assert len(rows)==63 and sum(not v['final'] for v in rows.values())==(0 if arm=='R' else 30)
    assert sum(len(v['receipts'])>=2 for k,v in rows.items() if k.startswith(('extra/','replay/','missing/','silent/')))==(24 if arm=='R' else 0)
jobs=read('retained-PZ')
baseline=read('jobs-source',frozen)
assert len(jobs)==180 and sum(v.get('rows',0) for v in jobs.values())==18328
assert set(jobs)=={k for k in baseline if not k.startswith(('audit:','check:'))}
for k,r in jobs.items():
    assert r['sha256']==pin and r['job']==k and any(r['hits'].values())
    if 'rows' in r:assert (r['digest'],r['rows'])==(baseline[k]['digest'],baseline[k]['rows'])
for k,n in [('history',578),('integrated',703)]:
    z=read(k+'-PZ')
    assert z['pin']==pin and dict(z,pin=control)==read(k+'-source',frozen)
    assert len(z['rows'])==n and all(v['reference']==v['candidate'] for v in z['rows'].values())
for k,n in [('fee58',504),('supported58',504),('roles58',20),('market58',36)]:
    assert read(k+'-PZ')==dict(n=n,digest=digest(dict(read(k+'-source',history),pin=pin)),pin=pin)
inputs={p.name:sha(p.read_bytes()) for p in sorted(out.glob('*.json')) if p.name!='verified.json'}
assert len(inputs)==125
manifest=dict(inputs=inputs,freeze=rev,control=control,candidate=choice,selected='PZ',compared=final_results,supplement=additional,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
assert manifest==read('verified')
print(len(inputs),choice,sum(x['n'] for x in final_results.values()),sum(v['metrics']['calls'][0] for v in final_results.values()))
VERIFY63
```
