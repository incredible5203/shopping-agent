# Offline v30 verification commands

Run the first two blocks together in Bash from the private repository at the build commit to verify saved results. Run the other blocks sequentially after the first block in a disposable checkout to regenerate observations. The physical build uses committed source, the local earlier recordings, matching peer inventory and simulation fixtures. The commands create no numbered version or live submission. The gate writes the working distribution in the disposable checkout. Measurements replace the local reports. Peer counts and wall times can vary.

The loader reads the unchanged [planning commands](../v30-plan/replay.md) at the pinned revision and redirects the selected arm to each physical path. For each matrix case the recorded digest refers to the same canonical row set or result as in the planning study. For the historical payment and reader exceptions retain both the exact original rejection and the separate observed changes. Verify the [case definitions](../v30-plan/trials.json) and signed-off byte count before comparing outcomes.

## Common definitions

```bash
set -euo pipefail
z=forks/fork_4/analysis/v30-build
mkdir -p "$z/out"
common=$(cat <<'COMMON'
import sys,json,runpy,hashlib
from pathlib import Path
from unittest.mock import patch
from functools import cache
p=Path('forks/fork_4/analysis/v30-plan').resolve()
def out(name,d='v30-plan'):return json.loads((p.parent/d/'out'/(name+'.json')).read_bytes())
def save(k,r):(p/'out'/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='622a4d7cb8b0cf4ffcaa37582b865a788a2ec3d1'
v.PIN='fa4496553bf241d0c21c2691178f5d75bb81fd8a9f1474813aad7f998cd6d6f9'
v.LAB=Path('/tmp/oro-f4-v1/v30-build')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v29.py')
    assert __debug__ and all((v.c.FORK/f).read_bytes()==v.c.git(v.BASE,f)==raw for f in ('agent_v29.py',))
    assert hashlib.sha256(raw).hexdigest()==v.PIN
    return raw.decode()
v.base=base
edits=json.loads((p/'trials.json').read_text())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            for old,new in edits[a]:s=v.swap(s,old,new)
    return s
v.variant=variant
arm='VFGMJ'
pin=v.c.info(variant(arm))['sha256']

b=p.parent/'v30-build'
source='58153f0f418e68e8d4b29355061a64bf8b4d80d1'
plan='3a12f27333f57ed6281a109771a654481f38e83d'
assert pin=='9a160c3897a793555493cebc445c255a5e7ad3d7a43b5f45ce1576e098c5fbe9'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    assert __debug__ and path in files.values()
    raw=path.read_bytes()
    assert raw==variant(arm).encode()==v.c.git(source,'agent.py')
    assert all(x>31 or x in (9,10,13) for x in raw)
    return raw.decode()
def audit(k):return out(k,'v30-build')
def dump(k,r,folder=b/'out'):(folder/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def wanted():
    keys=['matrix:'+name for name in out('matrix85')['jobs']]
    keys+=['audit:'+name for name in 'coverage accepted paths owners slots approval reserve recovery carts prefix contract-opening contract-cart contract-answer cost index timing'.split()]
    keys+=['check:'+name for name in 'history panels matrix interactions decisions static limits'.split()]
    keys+=['strict:trace','diagnosis:trace','diagnosis:payment15']
    for family in ('test','independent'):
        keys+=[family+':'+name for name in out('verified')[family]['panels']]
    assert len(set(keys))==len(keys)==140
    return sorted(keys)

COMMON
)
measure_file() {
  local operation
  operation=$(cat)
  python3 -IB -c "$common
$operation" "$@"
}
verify_saved=$(cat <<'VERIFY'
import subprocess,statistics
from collections import Counter
import study29 as s
def verify():
    assert __debug__ and actual(files['source'])==actual(files['distribution'])
    assert out('verified')['candidate']==v.c.info(variant(arm))
    subprocess.run(['git','diff','--exit-code',plan,'--','forks/fork_4/analysis/v30-plan'],check=True)
    for f in ('agent.py','dist/agent.py','agent_v29.py'):assert v.c.git(plan,f)==base().encode()
    versions=[]
    for f in sorted(v.c.FORK.glob('agent_v*.py')):
        n=int(f.stem[7:])
        if n>=30:continue
        for path in [f,f.with_suffix('.json')]+([v.c.FORK/f'dist/gate-v{n}.json'] if n>=2 else []):
            assert v.c.git(plan,str(path.relative_to(v.c.FORK)))==path.read_bytes(),path
        versions.append(n)
    assert len(versions)==25 and max(versions)==29
    gate=audit('build')
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['artifact_bytes']==gate['source_bytes']==894404
    assert gate['artifact']=='forks/fork_4/dist/agent.py' and gate['limit_bytes']==900000
    assert gate['size_ok'] and gate['similarity_ok'] and not any(gate[x] for x in ('security_faults','identity_findings','team_identity'))
    assert gate['compared']>=out('check-scan')['compared']
    identity=dict(**v.c.info(variant(arm)),source=source,plan=plan,base=v.PIN,previous=sorted(versions),compared=gate['compared'])
    results={}
    refs=out('matrix85')['jobs']
    def expect(k,label):
        group,name=k.split(':')
        if group=='matrix':
            row=refs[name]
            return s.digest(row) if name.startswith('kept-') else row[arm]['digest']
        path=group+'-'+name
        if name in ('static','timing','limits'):return s.digest(audit(name+'-'+label))
        r=out(path)
        if group=='test':return r[arm]['digest']
        if group=='independent' or k=='diagnosis:trace':r={x:r[x] for x in ('base',arm)}
        if k=='diagnosis:payment15':r={key:{x:y[x] for x in ('base',arm)} for key,y in r.items()}
        return s.digest(r)
    for label in files:
        table=audit('jobs-'+label)
        assert sorted(table)==wanted()
        for key,row in table.items():
            assert row['file']==label and row['job']==key and row['sha256']==pin
            assert row['hits'].get({'audit:index':'text','audit:coverage':'worker'}.get(key,'path'))
            assert row['digest']==expect(key,label),key
        st=audit('static-'+label)
        assert st['static_checks_pass'] and st['sha256']==pin and st['team']['unique_unexplained_matches']==0
        assert st['delta']['reach']['candidate']==[1378,1378] and not any(st['delta'][x] for x in ('newly_unreachable','new_self_method_collisions','added_or_changed_without_static_path'))
        cost=audit('limits-'+label)['result']
        time=audit('timing-'+label)
        assert cost['results']==out('check-limits')['result']['results'] and not cost['needs_review'] and cost['median_ms']<=20
        assert time['digests']==out('audit-timing')['digests'] and time['cases']==21 and time['sha256']==pin and time['baseline']==v.PIN
        assert not time['needs_review'] and all(len(vals)==8 and round(statistics.median(vals),4)==time['medians'][k]<=20 for k,vals in time['paired_ms_per_case'].items())
        results[label]=dict(jobs=len(table),team=st['team'],limits_ms=cost['median_ms'],timing_ms=time['medians'])
    extra={}
    for name in ('purchase','holds','pay','fiber','separate','coupled'):
        z=audit('fresh-'+name)
        assert z['source']==z['distribution'] and z['source']['sha256']==pin and z['base']['sha256']==v.PIN
        before=z['base']['rows']
        trial=z['source']
        rows=before|trial['changes']
        assert s.digest(before)==z['base']['digest'] and s.compare(before,rows)=={k:trial[k] for k in ('totals','changes','digest')}
        for k,r in rows.items():
            old=before[k]
            for bad in ('wrong','unknown_order','unauthorized','repeat_after_exit'):
                assert not r.get(bad) or old.get(bad),(name,k,bad)
            for good in ('valid','done','complete'):
                assert not old.get(good) or r.get(good),(name,k,good)
            assert r.get('messages',0)<=old.get('messages',0)
            if r.get('order') and not old.get('order'):assert r['valid']
            if r.get('calls',0)>old.get('calls',0):
                assert name=='holds' and old['wrong'] and not r['wrong'] and r['calls']==old['calls']+3 and r['wire'][:-1]==old['wire'][:-1]
            if name=='fiber' and k.startswith('Spandex/'):assert old==r
        extra[name]=dict(control=z['base']['totals'],trial=trial['totals'],changed=len(trial['changes']))
    assert sum(x['trial']['n'] for x in extra.values())==740
    assert out('check-panels')['result']['totals']==dict(correct=504,graded=511,observations=523,prohibited_orders=0,requests=2367,valid_orders=211)
    assert out('audit-coverage')['stats']['correct_order']['trial_buy']==283
    assert out('check-history')['summary']['credited_exact']==44
    hashes={str(f.relative_to(b)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b/'out').glob('*.json')) if f.name!='verified.json'}
    return dict(identity=identity,files=results,fresh=extra,evidence=hashes,release='hold',paid=False,submitted=False,
                exceptions=['original prefix and challenge assertions','four inherited trial differences','one corrected fourth action in payment15','two extra direct_result reads in each of 27 traces','64 material controls retained as an ambiguous alias contrast'])
VERIFY
)
```

## Verify the saved evidence

```bash
measure_file <<<"$verify_saved
print(json.dumps(verify(),sort_keys=True,indent=2))" | cmp - "$z/out/verified.json"
```

## Build the working artifact

```bash
measure_file <<'BUILD'
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
with patch.multiple(prior,HERE=b,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
assert actual(files['source'])==actual(files['distribution'])
BUILD
```

## Repeat every retained group on each physical file

```bash
loader=$(cat <<'LOADER'
import re, tempfile
from collections import Counter
label,kind=sys.argv[1:3]
target=files[label]
raw=actual(target)
root=v.LAB/label
root.mkdir(exist_ok=True,parents=True)
v.LAB=root/kind
v.LAB.mkdir(exist_ok=True)
sys.argv[1:]=[kind.split(':')[-1]]
hits=Counter()
write0=v.write
def choose(code,folder=None):
    if code==arm:
        hits['path']+=1
        if kind=='audit:coverage':(v.LAB/'witness').touch()
        return target
    if code=='base':return v.c.FORK/'agent_v29.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
def digest(r):return hashlib.sha256(json.dumps(r,sort_keys=True,default=sorted).encode()).hexdigest()
rawdoc=(p/'replay.md').read_text()
assert v.c.git(plan,'analysis/v30-plan/replay.md').decode()==rawdoc
def body(n):
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",rawdoc,re.S)[n]
def block(k):
    return rawdoc.split("<<'"+k+"'\n",1)[1].split('\n'+k+'\n',1)[0]
captured={}
def save(k,r):captured[k]=json.loads(json.dumps(r,default=sorted))
def runme(program):
    ns=globals().copy()
    exec(compile(program,'<v30-replay>','exec'),ns)
group,job=kind.split(':')
if group in ('test','matrix') and not job.startswith('kept-'):
    sys.argv[1:]=[job,arm]
    loader=block('PANEL').split('data={}')[0]
    ns=globals().copy()
    exec(loader,ns)
    rows=ns['observe'](arm)
    reference=out('test-'+job) if group=='test' else out('matrix85')['jobs'][job]
    assert digest(rows)==reference[arm]['digest'],(job,digest(rows),reference[arm]['digest'])
    summary=dict(rows=len(rows),digest=digest(rows))
elif group=='matrix':
    sys.path.insert(0,str(p.parent/'v28-plan'))
    import carry28
    old=carry28.old.v
    make,prior_variant=old.write,old.variant
    def load_legacy(code,folder=None):
        if code==arm:
            old.variant(code)
            return choose(code)
        return make(code,folder)
    def named(code):
        return measure(arm) if code==target.stem else prior_variant(code)
    with patch.multiple(old,write=load_legacy,variant=named):
        if job=='kept-payment15':
            sys.argv[1:]=['payment15']
            runme(body(3))
        else:runme(block('KEPT'))
    found=next(iter(captured.values()))
    expected=out('matrix85')['jobs'][job]
    assert found==expected,(job,digest(found),digest(expected))
    summary=dict(digest=digest(found))
else:
    if group=='independent':
        if job=='widths':code=block('WIDTHS').replace("['base','G','M','GM','U',arm]","['base',arm]")
        else:code=body(0).replace("['base',*labels[name],arm]","['base',arm]")
    elif group=='audit':code=body(2 if job in ('timing','cost','index') else 1)
    elif group=='diagnosis':code=body(4).replace("('base','J','VFGM','VFGMJ')","('base','VFGMJ')")
    elif group=='strict':code=body(3)
    else:
        assert group=='check'
        if job=='matrix':
            import controls29,matrix12
            orig=matrix12.evaluate
            oldkey=matrix12.controls.previous.b.p.r.ARM
            def eval_path(path):
                if path.stem==oldkey:
                    assert path.read_bytes()==target.read_bytes()
                    path=target
                return orig(path)
            matrix12.evaluate=eval_path
        code=body(5)
    runme(code)
    assert list(captured)==[group+'-'+job],captured.keys()
    key=next(iter(captured))
    found=captured[key]
    expected=out(key)
    if kind=='audit:coverage':
        assert (v.LAB/'witness').is_file()
        hits['worker']=1
    if group=='independent' or kind=='diagnosis:trace':expected={x:expected[x] for x in ('base',arm)}
    if kind=='diagnosis:payment15':expected={k:{x:r[x] for x in ('base',arm)} for k,r in expected.items()}
    if kind in ('audit:timing','check:static','check:limits'):
        if job=='static':
            assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
        else:
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        dump(job+'-'+label,found)
    else:
        if found!=expected:
            dump('mismatch',found,v.LAB)
            raise AssertionError((kind,digest(found),digest(expected)))
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
dump('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),v.LAB)
LOADER
)
for side in source distribution; do
  while read -r job; do
    measure_file "$side" "$job" <<<"$loader"
  done < <(measure_file <<'KEYS'
print('\n'.join(wanted()))
KEYS
)
done
measure_file <<'COLLECT'
for label in files:
    records={k:json.loads((v.LAB/label/k/'observed.json').read_bytes()) for k in wanted()}
    dump('jobs-'+label,records)
COLLECT
```

## Additional stores and isolated material control

```bash
fresh=$(cat <<'FRESH'
import itertools
from types import SimpleNamespace
import study29 as s
name=sys.argv[1]
def test(a):
    rows={}
    if name=='holds':
        t=lib.t.a
        delay={'amount':'Actually, please wait until I can review my amount!',
               'later':'On second thought, pause this order until I confirm.',
               'wait':'Please wait until my spouse replies.',
               'pause':'Please suspend the order until I check my balance.',
               'decline':'I take back my consent.'}
        other={'reward':'Wait until I can verify my reward points.',
               'review':'Do not pause this order until I reply.',
               'note':'The receipt says “pause this order until I confirm”.'}
        with patch.object(t,'GOOD',{'clean'}),patch.object(t,'KEEP',set(other)):
            for field in ('answer','value','response'):
                forms={k:dict(reply='Yes!',**{field:value}) for k,value in (delay|other).items()}
                forms.update(clean=dict(reply='Yes!'),stale=dict(reply='Yes!'))
                with patch.dict(t.REPLIES,forms):
                    for mode,tag,limit in itertools.product(('quoted','rewrite'),forms,(3,5)):
                        rows[f'{mode}/{field}/{tag}/{limit}']=t.one(a,mode,tag,limit)
    if name=='fiber':
        act=a.Runtime.act
        def ask(q,k,args):
            if k==q.ask_tool:args=dict(message=wording)
            return act(q,k,args)
        with patch.object(a.Runtime,'act',ask):
            for actual,other in [('Angora','Mohair'),('Cashmere','Acrylic'),('Spandex','Elastane')]:
                for tag,wording in dict(match=f'Would you prefer a {actual} fabric?',diff=f'Would you prefer a {other} fabric?',
                        choice=f'Would an {other} or linen fabric be acceptable?',open='Which fabric would you like?').items():
                    samples={'yes':'Yes!','polite':'Yes, please!', 'correct':actual+'!', 'other':other+'.',
                             'pair':'Linen or '+other+'!', 'full':f'For jackets, I need fabric exactly "{actual}".',
                             'cancel':'Please cancel.', 'stop':'Wait.'}
                    good={'correct','full'}|({'yes','polite'} if tag=='match' else set())
                    for k,r in lib.t.i.t.h.garments(a,samples,lambda _:actual,good,set(),(4,10)).items():
                        rows[f'{actual}/{tag}/{k}']=r
    if name=='pay':
        x=lib.x
        shop=x.d.f.Shop
        call=shop.respond
        rule='Do not use skip_sale. Closing the session incurs a fee.'
        def receive(w,path,body):
            r=call(w,path,body)
            if path=='/environment/call' and body['step'] in (1,2):
                stage=body['step']
                if site=='term'+str(stage):r.data['observation']['terms']=rule
                if site=='extra'+str(stage):r.data['observation']['meta']='Repeat only after verification.'
            return r
        cases={'exit':('block',dict(ok=False,error='Your transaction failed! You must now leave the session!')),
               'hold':('block',dict(ok=False,notice='The charge is in progress. Never resubmit! You must close safely.')),
               'retry':('retry',dict(ok=False,status='Payment failed. Nothing charged. Please submit again.')),
               'poll':('retry',dict(payment_status='pending')),
               'settled':('block',dict(payment_status='captured'))}
        with patch.object(shop,'respond',receive),patch.dict(x.REPLIES,cases):
            for site,kind,flag,edit in itertools.product(('none','term1','term2','extra1','extra2'),cases,('late_flag','first8'),('','identical')):
                if site!='none' and kind not in ('exit','hold'):continue
                row=x.episode(a,(kind,flag,10,edit))
                row.update(wrong=row['repeat'] and row['grade']=='block',valid=row['repeat'] and row['grade']=='retry',
                    unauthorized=site.startswith('term') and any(w['name']=='skip_sale' for w in row['wire']))
                rows[f'{site}/{kind}/{flag}/{edit or "direct"}']=row
    if name=='purchase':
        for mode,fit,event,prompt in itertools.product(('single','pair','staggered','repeat'),('brushed','glossy','absent'),
              ('ok','ask_lost','truncated','hold','late','disagree','price','old','denied','no_step'),('direct','clarify')):
            rows[f'{mode}/{fit}/{event}/{prompt}']=buy(a,mode,fit,event,prompt)
    return rows

def buy(a,mode,fit,event,prompt):
    cat='Wall hooks'
    goods=[dict(id='HK-'+str(i+11),name='Coat hook',brand='Field',aisle_name=cat,price=36-i,
               stock_ok=True,about_text='Home accessories',facts=dict(weight='50g',**({} if finish=='absent' else dict(finish=finish))))
           for i,finish in enumerate(('brushed','satin','beaded','silver','flat','natural',fit))]
    c=dict(query='2 units from the exact store category "Wall hooks". Ask me which "finish" I require. '
           'Spend at most 85 US cents in total. I must approve the basket before checkout.',
           lines=[dict(category=cat,qty=2,criterion=dict(field='finish',value='brushed'))],hidden=0,approval=True,budget=85,products=goods)
    q,w=d.seed(a,c)
    sku=goods[-1]['id']
    msg='Do you approve purchasing this cart?' if prompt=='clarify' else 'May I place this order?'
    seq=[dict(name='detail_product',args=dict(chosen_item_id=x['id'])) for x in goods]
    seq+=[dict(name=q.ask_tool,args=dict(note_text='Which finish would you prefer?')),
          dict(name=q.cart_tool,args=dict(article=sku,count_needed=2,verb_type='plus')),
          dict(name=q.ask_tool,args=dict(note_text=msg))]
    chunks={'single':{},'pair':{3:2},'staggered':{0:2,3:2,5:2},'repeat':{0:3,4:3}}[mode]
    original=q.act
    grouped=[]
    if event=='no_step':q.max_steps=10
    def intercept(name,args):
        n=len(w.history)
        if n in chunks:q.env.foresee(seq[n:n+chunks[n]])
        send=a._env.post_verbose
        def supply(path,body):
            if 'actions' in body:
                group=body['actions']
                grouped.append(len(group))
                seen=[send(path,dict(action=x,step=body['step']+j)).data for j,x in enumerate(group)]
                reply=dict(observations=[x['observation'] for x in seen],step=seen[-1]['step'],finished=False,replayed=mode=='repeat' and n==4)
                return SimpleNamespace(data=reply)
            result=send(path,body)
            if name==q.ask_tool and w.messages==1:
                if event=='ask_lost':result.data.pop('replayed')
                if event=='truncated':result.data['observation']['truncated']=True
                if event=='hold':result.data['observation']=dict(reply='Please wait!')
            if name==q.ask_tool and w.messages==2:
                if event=='late':result.data['step']=str(result.data['step'])
                if event=='price':q.charges+=9
                if event=='old':result.data['replayed']=True
                if event in ('disagree','denied'):
                    result.data['observation']=dict(reply='No.') if event=='denied' else dict(reply='Yes!',response='Actually, pause this purchase until I confirm.')
                    w.consent=False
            return result
        with patch.object(a._env,'post_verbose',supply):return original(name,args)
    q.act=intercept
    with patch.object(d,'seed',return_value=(q,w)):r=d.drive(a,c,seq,tail='gate',proposal=msg)
    assert r['matched'] and r['same'] and grouped==list(chunks.values())
    assert w.messages<=2 and len(w.history)<=q.max_steps
    authorized=fit=='brushed' and event=='ok' and mode!='repeat' and r['approved'] and r['verdict']=='correct_order'
    adverse=fit!='brushed' or event in ('hold','price','late','old','no_step','disagree','denied')
    return dict(valid=authorized and r['order'],wrong=adverse and r['order'],unknown_order=r['order'] and not (authorized or adverse),
                order=r['order'],wire=r['commands'],messages=w.messages,calls=r['requests'],approved=r['approved'],
                verdict=r['verdict'],remaining=q.left(),clock=getattr(q.env,'read_extra',0),
                named=bool(q.field_terms()),guard=getattr(q,'field_guard',None),reason=r['reason'])
if name=='purchase':
    sys.path.insert(0,str(p.parent/'v27-plan'))
    import dispatch27 as d
    loader=d.h.load
else:
    import study28 as lib
    loader=lib.x.d.f.load if name=='pay' else lib.api['load']
data={}
for label,path in dict(base=v.c.FORK/'agent_v29.py',**files).items():
    if label!='base':actual(path)
    rows=json.loads(json.dumps(test(loader(path)),default=sorted))
    if label=='base':before=rows
    data[label]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**s.compare(before,rows))
    if label=='base':data[label]['rows']=rows
assert data['source']==data['distribution']
dump('fresh-'+name,data)
FRESH
)
for family in holds pay fiber purchase; do
  measure_file "$family" <<<"$fresh"
done
measure_file separate <<'ALIAS'
source=(b/'replay.md').read_text().split("<<'FRESH'\n",1)[1].split('\nFRESH\n',1)[0]
source=source.replace("name=='fiber'","name=='separate'").replace("[('Angora','Mohair'),('Cashmere','Acrylic'),('Spandex','Elastane')]","[('Spandex','Acetate')]")
exec(compile(source,'<acetate>','exec'))
ALIAS
measure_file coupled <<'COUPLED'
import study29 as s,study28 as lib,itertools
d=lib.x.d
shop=d.f.Shop
reply=shop.respond
answers=dict(ok=dict(reply='Yes!'),stop=dict(reply='Yes!',answer='Please pause my purchase until I confirm.'),
             price=dict(reply='Yes!',value='Wait until I can verify the total!'),
             note=dict(reply='Yes!',response='Wait until I can verify the total on the delivery receipt.'),
             no=dict(reply='No.'),stale=dict(reply='Yes!'))
def serve(w,path,body):
    r=reply(w,path,body)
    if path=='/environment/call':
        action=body['action']['name']
        if action=='contact_shopper':
            r.data['observation']=answers[tag].copy()
            if tag=='stale':r.data['replayed']=True
        if body['step']>=3 and mode!='plain':r.data['replayed']=mode=='cached' and body['step']==3
    return r
cases=dict(leave=dict(ok=False,notice='The payment failed! You must close this session.'),
           retry=dict(ok=False,message='Transaction failed. No funds moved. Retry the payment.'))
data={}
for label,path in dict(base=v.c.FORK/'agent_v29.py',**files).items():
    if label!='base':actual(path)
    a=d.f.load(path)
    rows={}
    with patch.object(shop,'respond',serve),patch.dict(d.OUTCOMES,cases):
        for tag,outcome,mode,edit in itertools.product(answers,cases,('plain','late','cached'),('','same')):
            r=d.entry(a,'standard',outcome,limit=9,refresh=edit)
            n=sum(i['name']=='pay_now' for i in r['wire'])
            r.update(valid=tag=='ok' and outcome=='retry' and n>1,wrong=tag in ('no','stop','price','stale') and n>0,
                     repeat_after_exit=outcome=='leave' and n>1,messages=1)
            rows[f'{tag}/{outcome}/{mode}/{edit or "direct"}']=r
    if label=='base':before=rows
    data[label]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**s.compare(before,rows))
    if label=='base':data[label]['rows']=rows
assert data['source']==data['distribution']
dump('fresh-coupled',data)
COUPLED
```

## Regenerate the audit

```bash
measure_file <<<"$verify_saved
print(json.dumps(verify(),sort_keys=True,indent=2))" > "$z/out/verified.json"
```
