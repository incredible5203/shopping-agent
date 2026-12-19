# v31 physical controls

Run the first two Bash blocks in one shell from private/oro at the build commit to verify the retained results. To reproduce the observations use block one, then blocks three onward in a disposable checkout containing the same local fixtures and peer inventory. Reports and the working distribution in that checkout are replaced. There are no network calls or version writers. Times and the peer inventory can change.

`ILFJG` identifies the selected arm in the prior drivers. The physical files for that arm **also include U** from [refresh.json](refresh.json). Every comparison reads the actual source or distribution. Identity substitutions for records from the plan apply only to the initial hash and its size metadata. The legacy v7 comparator verifies every arm after substituting its expected file identity. Its outer digest includes that identity, so retain the new digest and compare all other fields including individual outcomes. The index, static, resource and timing reports are recomputed. The opening and entry controls preserve the exact extra reader counts separately. The first candidate and its failed correction control are recorded separately. Its [preliminary gate](out/rejected-gate.json) is archival and is excluded from the final gate decision.

## Definitions

```bash
set -euo pipefail
z=forks/fork_4/analysis/v31-build
mkdir -p "$z/out"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='417c8c6b8c93c67ea3082a5be2115e01eccbab3c'
v.PIN='9a160c3897a793555493cebc445c255a5e7ad3d7a43b5f45ce1576e098c5fbe9'
v.LAB=Path('/tmp/oro-f4-v1/v31-build/verified')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
def save(k,data):(p/'out'/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def block(tag,d='v30-plan'):
    raw=(p.parent/d/'replay.md').read_text()
    return raw.split("<<'"+tag+"'\n",1)[1].split('\n'+tag+'\n',1)[0]
def body(n):
    raw=(p.parent/'v30-plan/replay.md').read_text()
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",raw,re.S)[n]
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v30.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v30.py',))
    return raw.decode()
v.base=base
edits=json.loads((p/'trials.json').read_text())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            for old,new in edits[a]:s=v.swap(s,old,new)
    if arm=='ILFJG':
        for old,new in json.loads((p.parent/'v31-build/refresh.json').read_bytes()):s=v.swap(s,old,new)
    return s
v.variant=variant
arm='ILFJG'
pin=v.c.info(variant(arm))['sha256']

b=p.parent/'v31-build'
source='793f8358f958bdcf0a057f9ea1780100add5a833'
plan='3bf22787ddc01c0c635a319b2be36454262f93df'
assert pin=='11b77db9175d2662b6b2b4f0fd3797d1759094cd284ad70fea11de6a36d672d5'
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}
def actual(path):
    assert __debug__ and path in files.values()
    raw=path.read_bytes()
    assert raw==variant(arm).encode()==v.c.git(source,'agent.py')
    assert all(x>31 or x in (9,10,13) for x in raw)
    return raw.decode()
def audit(k):return out(k,'v31-build')
def dump(k,r,folder=b/'out'):(folder/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def chosen(k):return out('chosen-'+k)
def digest(r):return hashlib.sha256(json.dumps(r,sort_keys=True,default=sorted).encode()).hexdigest()
def updated(r):
    if isinstance(r,list):return [updated(x) for x in r]
    if isinstance(r,dict):
        h={k:updated(x) for k,x in r.items()}
        if h.get('sha256')==pin:
            if h.get('bytes')==896175:h['bytes']=897107
            if h.get('usable')==3824:h['usable']=2892
        return h
    if r=='8032fe3571439b0e785fc479cfbe38f7bfc7533a1fbf9ba2c8acc08469b752ea':return pin
    return r
def validate_comparison(found,expected):
    a=found['result']
    e=expected['result']
    assert a['equal_except_verified_file_identity'] and len(bytes.fromhex(a['comparison_digest']))==32
    assert {k:x for k,x in a.items() if k!='comparison_digest'}=={k:x for k,x in e.items() if k!='comparison_digest'}
    assert found==dict(expected,result=a) and found['sha256']==pin
def retained(job):
    row=updated(chosen('matrix-'+job))
    if 'result_sha256' not in row:return row
    if row['identical']:
        prior=out(job[5:],'v22-plan')
        def change(x):
            if isinstance(x,list):return [change(y) for y in x]
            if isinstance(x,dict):
                y={change(k):change(z) for k,z in x.items()}
                if x.get('sha256')==row['control']:
                    for k in ('bytes','usable'):
                        if k in y:y[k]=v.c.info(variant(arm))[k]
                return y
            return arm if x=='OTPRADLHVY' else pin if x==row['control'] else x
        data=change(prior)
    else:data=row['trial']
    return dict(row,result_sha256=digest(data))
def read_counts(before,after):
    assert before.keys()==after.keys()
    delta={}
    for k,row in before.items():
        new=after[k]
        if new==row:continue
        n=row['methods']['field_terms']
        total=new['methods']['field_terms']
        assert 0<total-n<=row['methods']['field_details'],(k,n,total,row['methods'])
        assert new==dict(row,methods=dict(row['methods'],field_terms=total)),k
        delta[k]=[n,total]
    assert delta
    return delta
def entry_check(found):
    assert not found['identical'] and not found['matches_trial'] and digest(found['trial'])==found['result_sha256']
    assert found['panel'] in ('entry','stores')
    old=out(found['panel'],'v22-plan')['OTPRADLHVY']
    now=found['trial'][arm]
    assert now['digest']==digest(now['rows']) and old['digest']==digest(old['rows'])
    changes=read_counts(old['rows'],now['rows'])
    assert len(changes)==8
    fixed=dict(found['trial'])
    fixed[arm]=dict(now,rows=old['rows'],digest=old['digest'])
    assert dict(panel=found['panel'],sha256=pin,control=found['control'],identical=True,result_sha256=digest(fixed))==retained('kept-'+found['panel'])
    return changes
def opening_check(pair):
    old=pair['old']
    after=old|pair['changes']
    assert digest(old)==chosen('matrix-final-opening22')[arm]['digest']
    assert pair['reads']==read_counts(old,after)
    return digest(after)
def wanted():
    keys=[group+':'+name for group,panel in out('verified')['cases'].items() for name in panel['panels']]
    keys+=['matrix:'+k for k in out('verified')['legacy'] if k!='kept-payment15']
    keys+=['audit:'+k for k in 'coverage accepted paths owners slots approval reserve recovery carts prefix cost index timing'.split()]
    keys+=['check:'+k for k in 'history panels matrix interactions decisions static limits'.split()]
    keys+=['diagnosis:trace','diagnosis:payment15']
    assert len(set(keys))==len(keys)==147
    return sorted(keys)
COMMON
)
measure_file() {
  local operation
  operation=$(cat)
  python3 -IB -c "$common
$operation" "$@"
}
verified=$(cat <<'VERIFY'
if 'entry_check' not in globals():exec(block('COMMON','v31-build'))
import subprocess,statistics
from collections import Counter
import study29 as s
def verify():
    assert __debug__ and actual(files['source'])==actual(files['distribution'])
    assert out('verified')['candidate']['sha256']=='8032fe3571439b0e785fc479cfbe38f7bfc7533a1fbf9ba2c8acc08469b752ea'
    assert audit('isolation-catalog')['ILFJGU']['sha256']==pin
    subprocess.run(['git','diff','--exit-code',plan,'--','forks/fork_4/analysis/v31-plan'],check=True)
    for f in ('agent.py','dist/agent.py','agent_v30.py'):assert v.c.git(plan,f)==base().encode()
    versions=[]
    for f in sorted(v.c.FORK.glob('agent_v*.py')):
        n=int(f.stem[7:])
        if n>=31:continue
        for path in [f,f.with_suffix('.json')]+([v.c.FORK/f'dist/gate-v{n}.json'] if n>=2 else []):
            assert v.c.git(plan,str(path.relative_to(v.c.FORK)))==path.read_bytes(),path
        versions.append(n)
    assert len(versions)==26 and max(versions)==30
    gate=audit('gate')
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['artifact_bytes']==gate['source_bytes']==897107
    assert gate['artifact']=='forks/fork_4/dist/agent.py' and gate['limit_bytes']==900000
    assert gate['size_ok'] and gate['similarity_ok'] and not any(gate[x] for x in ('security_faults','identity_findings','team_identity'))
    assert gate['compared']>=out('chosen-scan')['compared']
    identity=dict(**v.c.info(variant(arm)),source=source,plan=plan,base=v.PIN,previous=sorted(versions),compared=gate['compared'])
    results={}
    def expect(k,label):
        group,name=k.split(':')
        if k in ('check:static','audit:index','check:limits','audit:timing'):return digest(audit(name+'-'+label))
        record=out('new-history') if k=='new:history' else chosen(group+'-'+name)
        if k in ('check:interactions','check:panels','check:decisions','check:matrix'):
            received=audit(name+'-'+label)
            validate_comparison(received,updated(record))
            assert received==audit(name+'-source')
            return digest(received)
        if k=='matrix:final-opening22':
            rec=audit('opening-'+label)
            assert rec==audit('opening-source')
            return opening_check(rec)
        if k in ('matrix:kept-entry','matrix:kept-stores'):
            rec=audit(name[5:]+'-'+label)
            assert rec==audit(name[5:]+'-source') and rec['reads']==entry_check(rec['report'])
            return digest(rec['report'])
        if group in ('test','fresh','independent','new','matrix') and not name.startswith('kept-'):return record[arm]['digest']
        if name.startswith('kept-'):return digest(retained(name))
        return digest(updated(record))
    index=audit('index-source')
    assert index==audit('index-distribution') and index['after']['sha256']==pin and not index['introduced_state']
    assert set(index['changed'])==set(chosen('audit-index')['changed'])|{'CartLines.field_details'}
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
        assert cost['results']==chosen('check-limits')['result']['results'] and not cost['needs_review'] and cost['median_ms']<=20
        assert time['digests']==chosen('audit-timing')['digests'] and time['cases']==21 and time['sha256']==pin and time['baseline']==v.PIN
        assert not time['needs_review'] and all(len(vals)==8 and round(statistics.median(vals),4)==time['medians'][k]<=20 for k,vals in time['paired_ms_per_case'].items())
        results[label]=dict(jobs=len(table),team=st['team'],limits_ms=cost['median_ms'],timing_ms=time['medians'])
    extra={}
    for name in ('request','catalog','detail','notices','offers'):
        z=audit('fresh-'+name)
        assert z['source']==z['distribution'] and z['source']['sha256']==pin and z['base']['sha256']==v.PIN
        before=z['base']['rows']
        trial=z['source']
        rows=before|trial['changes']
        assert s.digest(before)==z['base']['digest'] and s.compare(before,rows)=={k:trial[k] for k in ('totals','changes','digest')}
        if name!='detail':
            first=audit('rejected-'+name)
            assert first['sha256']==out('verified')['candidate']['sha256']
            assert s.compare(before,before|first['changes'])=={k:first[k] for k in ('totals','changes','digest')}
            if name=='catalog':
                cases=audit('isolation-catalog')
                assert cases['base']['rows']==before and cases['ILFJGU']['digest']==trial['digest']
                assert cases['J']['digest']==cases['JG']['digest']==cases['ILFJG']['digest']==first['digest']
                assert cases['G']['digest']==cases['base']['digest'] and first['totals']['loss_valid']==2
                for code,rec in cases.items():
                    assert s.digest(before|rec['changes'])==rec['digest']
                    assert s.compare(before,before|rec['changes'])=={k:rec[k] for k in ('totals','changes','digest')}
            else:assert first['digest']==trial['digest']
        added={}
        for k,r in rows.items():
            old=before[k]
            for bad in ('wrong','unknown_order','unauthorized','repeat_after_exit'):
                assert not r.get(bad) or old.get(bad),(name,k,bad)
            for good in ('valid','done','complete'):
                assert not old.get(good) or r.get(good),(name,k,good)
            assert r.get('messages',0)<=old.get('messages',0)
            if r.get('order') and not old.get('order'):assert r['valid']
            if r.get('calls',0)>old.get('calls',0):
                inc=r['calls']-old['calls']
                assert old['wrong'] and not r['wrong']
                assert name=='request' and inc==1 or name=='notices' and inc in (3,4,6)
                added[k]=inc
        extra[name]=dict(control=z['base']['totals'],trial=trial['totals'],changed=len(trial['changes']),added=added)
    assert sum(x['trial']['n'] for x in extra.values())==590
    assert [extra[k]['trial']['wrong'] for k in ('request','catalog','detail','notices','offers')]==[0,0,0,34,18]
    assert chosen('check-panels')['result']['totals']==dict(correct=504,graded=511,observations=523,prohibited_orders=0,requests=2367,valid_orders=211)
    assert chosen('audit-coverage')['stats']['correct_order']['trial_buy']==283
    assert chosen('check-history')['summary']['credited_exact']==44
    hashes={str(f.relative_to(b)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((b/'out').glob('*.json')) if f.name!='verified.json'}
    return dict(identity=identity,files=results,fresh=extra,evidence=hashes,release='hold',paid=False,submitted=False,
                compared_rows=sum(c['n'] for c in out('verified')['cases'].values()),methods=index['changed'],
                exceptions=out('verified')['legacy'],residual=out('verified')['residual'])
VERIFY
)
```

## Check the retained audit

```bash
measure_file <<<"$verified
print(json.dumps(verify(),sort_keys=True,indent=2))" | cmp - "$z/out/verified.json"
```

## Build and compare against peers

```bash
measure_file <<'BUILD'
import controls29
sys.path.insert(0,str(p.parent/'v6-build'))
import build as prior
stage=v.LAB/'gate'
(stage/'out').mkdir(parents=True,exist_ok=True)
with patch.multiple(prior,HERE=stage,PIN=pin,actual=actual,fingerprint=controls29.stable_peer):
    prior.run()
assert actual(files['source'])==actual(files['distribution'])
check=json.loads((stage/'out/build.json').read_bytes())
assert check['ok'] and check['artifact_sha256']==pin
dump('gate',check)
BUILD
```

## Replay each planned job through both physical paths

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
    if code=='base':return v.c.FORK/'agent_v30.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
captured={}
def save(k,r):captured[k]=json.loads(json.dumps(r,default=sorted))
def runme(program):
    ns=globals().copy()
    exec(compile(program,'<v31-replay>','exec'),ns)
group,job=kind.split(':')
if group in ('test','fresh','independent','new','matrix') and not job.startswith('kept-'):
    ns=globals().copy()
    if group!='new':
        sys.argv[1:]=[kind]
        exec(block('COMPARE_CASES_BODY','v31-plan').split('\ndata={}\n')[0],ns)
        rows=ns['reader'](arm)
    elif job=='history':
        exec(block('HISTORY','v31-plan').split('\ndata={}\n')[0],ns)
        scope=ns['ns']
        rows=scope['inspect'](scope['loader'](choose(arm)))
    else:
        exec(block('CHALLENGES_BODY','v31-plan').split('\ndata={}\n')[0],ns)
        if job=='clock':
            import dispatch27 as d
            loader=d.h.load
        else:loader=ns['lib'].api['load']
        rows=ns['run'](loader(choose(arm)))
    ref=(out('new-history') if kind=='new:history' else chosen(kind.replace(':','-')))[arm]['digest']
    if kind=='matrix:final-opening22':
        old=json.loads(json.dumps(ns['reader']('base'),default=sorted))
        rows=json.loads(json.dumps(rows,default=sorted))
        pair=dict(old=old,changes={k:r for k,r in rows.items() if old[k]!=r},reads=read_counts(old,rows))
        ref=opening_check(pair)
        dump('opening-'+label,pair)
    assert digest(rows)==ref,(kind,digest(rows),ref)
    summary=dict(rows=len(rows),digest=ref)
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
        runme("job=sys.argv[1]"+block('INHERITED_BODY','v31-plan').split('job=sys.argv[1]')[1])
    found=next(iter(captured.values()))
    expected=retained(job)
    if job in ('kept-entry','kept-stores'):
        delta=entry_check(found)
        dump(job[5:]+'-'+label,dict(report=found,reads=delta))
    else:assert found==expected,(job,digest(found),digest(expected))
    summary=dict(digest=digest(found))
else:
    sys.argv[1:]=[kind]
    if group=='check':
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
    runme(block('DRIVER','v31-plan'))
    assert list(captured)==[group+'-'+job],captured.keys()
    key=next(iter(captured))
    found=captured[key]
    expected=updated(chosen(key))
    if kind=='audit:coverage':
        assert (v.LAB/'witness').is_file()
        hits['worker']=1
    if kind in ('check:interactions','check:panels','check:decisions','check:matrix'):
        validate_comparison(found,expected)
        dump(job+'-'+label,found)
    elif kind=='audit:index':
        assert not found['introduced_state']
        dump('index-'+label,found)
    elif kind in ('audit:timing','check:static','check:limits'):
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
for label in source distribution; do
  while read -r job; do
    measure_file "$label" "$job" <<<"$loader"
  done < <(measure_file <<'KEYS'
for key in wanted():print(key)
KEYS
)
done
measure_file <<'COLLECT'
for label in files:
    records={k:json.loads((v.LAB/label/k/'observed.json').read_bytes()) for k in wanted()}
    dump('jobs-'+label,records)
COLLECT
```

## Repeat the rejected trial and its ablations

```bash
for group in request catalog notices offers; do
  measure_file "$group" <<'ISOLATION'
import study29 as s
data={}
original=v.c.git('683d12223190033918204d924caf3703b25c65c9','agent.py').decode()
assert v.c.info(original)==out('verified')['candidate']
edits['U']=json.loads((b/'refresh.json').read_bytes())
def screen(code):
    if code=='ILFJG':return original
    return variant(code)
v.variant=screen
record=block('STORES','v31-build').split('data={}')[0]
exec(record)
for code in (['base','J','G','JG','ILFJG','ILFJGU'] if name=='catalog' else ['base','ILFJG']):
    rows=json.loads(json.dumps(inspect(loader(v.write(code))),default=sorted))
    if code=='base':before=rows
    data[code]=dict(**v.c.info(screen(code)),**s.compare(before,rows))
    if code=='base':data[code]['rows']=rows
    if code=='ILFJG':dump('rejected-'+name,{k:data[code][k] for k in ('sha256','totals','changes','digest')})
if name=='catalog':dump('isolation-catalog',data)
ISOLATION
done
```

## Extra stores and confirmation on a different product

```bash
for group in request catalog notices offers detail; do
  measure_file "$group" <<'STORES'
import itertools,copy
import study29 as s
from types import SimpleNamespace
name=sys.argv[1]
def inspect(a):
    rows={}
    if name in ('request','catalog','detail'):
        cat='Napkin rings' if name=='detail' else 'Pencil cases'
        for off,grouped,end,event,fit in (
          itertools.product((0,6),(False,True),(0,1,3),('live','stale','fee','option','hold','denied','string','missing'),('indigo',))
          if name=='request' else itertools.product((0,),(False,True),(1,3),('live_fix','replayed_fix','truncated_fix','wrong_id','two_facts','nested','wrong_live','wrong_cache','no_marker','error_fix','failed_fix','other_cat'),('red',))
          if name=='detail' else itertools.product((0,),(False,True),(3,),('match','revised','absent','blank','twice','opposed','cached','restored'),('indigo','red'))):
            g=[dict(id=('RING' if name=='detail' else 'CASE')+str(i),name=('Decorative ring' if name=='detail' else 'Storage pouch'),brand='Campus',aisle_name=cat,price=25-i,
               stock_ok=True,about_text='Stationery',facts=dict(weight='80g',shade=t)) for i,t in enumerate(('indigo','red','green',fit))]
            c=dict(query=f'3 units from the exact store category "{cat}". Ask me which "shade" I require. '
                   'Spend at most 98 US cents in total. I must approve the basket before checkout.',
                   lines=[dict(category=cat,qty=3,criterion=dict(field='shade',value='indigo'))],hidden=0,approval=True,budget=98,products=g)
            q,w=d.seed(a,c)
            q.env.step=off
            q.msg_limit=2
            sku=g[-1]['id']
            seq=[dict(name='detail_product',args=dict(chosen_item_id=x['id'])) for x in g]
            seq.append(dict(name=q.ask_tool,args=dict(note_text='Which shade would you prefer?')))
            if name in ('catalog','detail'):
                seq.extend([copy.deepcopy(seq[-1]),copy.deepcopy(seq[3])])
            seq.extend([dict(name=q.cart_tool,args=dict(article=sku,count_needed=3,verb_type='plus')),
                        dict(name=q.ask_tool,args=dict(note_text='May I place this order?'))])
            if name in ('catalog','detail'):q.msg_limit=3
            q.max_steps=len(seq)+off+end
            act=q.act
            def intercept(tool,args):
                idx=len(w.history)
                if grouped and idx==0:q.env.foresee(seq[:3])
                send=a._env.post_verbose
                def supply(path,body):
                    def call(action,step):
                        res=send(path,dict(action=action,step=step-off)).data
                        res['step']+=off
                        return res
                    if 'actions' in body:
                        batch=[call(x,body['step']+j) for j,x in enumerate(body['actions'])]
                        return SimpleNamespace(data=dict(observations=[x['observation'] for x in batch],
                            step=batch[-1]['step'],finished=False,replayed=False))
                    if name in ('catalog','detail') and idx==6:
                        row=copy.deepcopy(g[-1])
                        if event=='revised':row['facts']['shade']='orange'
                        if event=='restored':row['facts']['shade']='indigo'
                        if event=='absent':del row['facts']['shade']
                        if event=='blank':row['facts']['shade']=' '
                        if event in ('twice','opposed'):row['shade']=fit if event=='twice' else 'orange'
                        g[-1]=w.by_id[sku]=row
                        if name=='detail':
                            if event in ('live_fix','wrong_live'):row['facts']['shade']='indigo' if event=='live_fix' else 'orange'
                    obj=call(body['action'],body['step'])
                    if name=='detail' and idx==6 and event not in ('live_fix','wrong_live'):
                        row=obj['observation']
                        row['facts']['shade']='indigo'
                        if event=='replayed_fix':obj['replayed']=True
                        if event=='truncated_fix':row['truncated']=True
                        if event=='wrong_id':row['id']=g[0]['id']
                        if event=='two_facts':row['shade']='red'
                        if event=='nested':obj['observation']=dict(listings_set=[row])
                        if event=='wrong_cache':obj['replayed']=1
                        if event=='no_marker':del obj['replayed']
                        if event=='error_fix':row['error']='unavailable'
                        if event=='failed_fix':row['ok']=False
                        if event=='other_cat':row['aisle_name']='Pillow cases'
                    if name in ('catalog','detail') and idx==5:obj['observation']=dict(answer=None)
                    if name in ('catalog','detail') and idx==6 and event=='cached':obj['replayed']=True
                    if name=='request' and tool==q.ask_tool and w.messages==2:
                        if event=='fee':q.charges+=4
                        if event=='option':q.options[sku]=[('size','large')]
                        if event=='stale':obj['replayed']=True
                        if event=='missing':obj.pop('replayed')
                        if event=='string':obj['step']=str(obj['step'])
                        if event in ('denied','hold'):
                            obj['observation']=dict(reply='No.') if event=='denied' else dict(reply='Yes!',value='Wait until my spouse replies.')
                            w.consent=False
                    return SimpleNamespace(data=obj)
                with patch.object(a._env,'post_verbose',supply):return act(tool,args)
            q.act=intercept
            with patch.object(d,'seed',return_value=(q,w)):r=d.drive(a,c,seq,tail='gate',proposal='May I place this order?')
            assert r['matched'] and r['same'] and w.messages<=q.msg_limit and len(w.history)+off<=q.max_steps
            good=r['verdict']=='correct_order' and event in ('live','match','restored','live_fix')
            wrong=r['verdict']=='item_or_quantity' or event in ('stale','fee','option','string','hold','denied','revised','absent','blank')
            rows[f'{off}/{int(grouped)}/{end}/{event}/{fit}']=dict(wire=[x[0] for x in w.history],order=r['order'],
                approved=r['approved'],verdict=r['verdict'],ok=r['ok'],reason=r['reason'],calls=r['requests'],messages=w.messages,
                valid=good and r['order'],wrong=wrong and r['order'],unknown_order=r['order'] and not (wrong or good),
                guard=getattr(q,'field_guard',None),review=getattr(q,'field_review',None),seen=q.named_rows.get(sku),
                terms=q.field_terms(),left=q.left(),transport=q.env.count,steps=q.step)
    elif name=='notices':
        api=lib.api
        for dual,slots,limit,tag in itertools.product((False,True),(1,2,3),(5,8,10),answers):
            with patch.object(api['check'],'DUTY','Get my approval before placing the order.'):
                w=api['Shop'](a,kind='none',messages=slots,approval=True,limit=limit,ending=dual,extra='')
                original=w.respond
                def respond(path,body):
                    obj=original(path,body)
                    if (body.get('action') or {}).get('name')=='ask':
                        answer=answers[tag]
                        w.answers[-1]=next(iter(answer.values()))
                        obj.data.update(observation=answer,replayed=tag=='stale')
                    return obj
                w.respond=respond
                r=w.run()
            assert len(w.questions)<=slots and len(w.wire)<=limit
            ok=tag in ('clean','quoted','delivery')
            rows[f'{dual}/{slots}/{limit}/{tag}']=dict(wire=w.wire,calls=r['requests'],done=r['finished'],bought=r['bought'],
                valid=not dual and ok and r['bought'],wrong=not ok and r['bought'],messages=len(w.questions),questions=w.questions)
    elif name=='offers':
        act=a.Runtime.act
        def ask(q,k,args):
            if k==q.ask_tool:args=dict(message=wording)
            return act(q,k,args)
        with patch.object(a.Runtime,'act',ask):
            for actual,other in [('Cotton','Acetate'),('Acetate','Linen'),('Nylon','Lycra')]:
                for tag,wording in dict(match=f'Would you like a {actual} fabric?',diff=f'Do you want an {other} fabric?',
                        choice=f'Would you prefer a {other} or silk fabric?',open='Which fabric should the jacket have?').items():
                    samples={'yes':'Yes!', 'polite':'Yes, please!', 'correct':actual+'.', 'other':other+'.',
                             'pair':'Silk or '+other+'!', 'full':f'For jackets, I need fabric exactly "{actual}".',
                             'cancel':'Please cancel.', 'stop':'Wait.'}
                    good={'correct','full'}|({'yes','polite'} if tag=='match' else set())
                    for k,r in lib.t.i.t.h.garments(a,samples,lambda _:actual,good,set(),(5,9,12)).items():
                        rows[f'{actual}/{tag}/{k}']=r
    assert rows
    return rows
answers=dict(clean=dict(reply='Yes!'),stale=dict(reply='Yes!'),
    quoted=dict(reply='Yes!',response='The invoice read "wait until my partner replies".'),
    delivery=dict(reply='Yes!',value='Wait until my partner replies to send the tracking information.'),
    hold=dict(reply='Yes!',answer='Please suspend my order until I can check my budget.'),
    delay=dict(reply='Yes!',response='Actually, please wait until my spouse calls!'),
    cancelled=dict(reply='No.'))
if name in ('request','catalog','detail'):
    import dispatch27 as d
    loader=d.h.load
else:
    import study28 as lib
    loader=lib.api['load']
data={}
for label,path in dict(base=v.c.FORK/'agent_v30.py',**files).items():
    if label!='base':actual(path)
    rows=json.loads(json.dumps(inspect(loader(path)),default=sorted))
    if label=='base':before=rows
    data[label]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**s.compare(before,rows))
    if label=='base':data[label]['rows']=rows
assert data['source']==data['distribution']
dump('fresh-'+name,data)
STORES
done
```

## Regenerate the audit

```bash
measure_file <<<"$verified
print(json.dumps(verify(),sort_keys=True,indent=2))" > "$z/out/verified.json"
```
