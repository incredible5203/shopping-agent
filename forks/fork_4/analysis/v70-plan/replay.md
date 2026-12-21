# Reproduce the fork_4 v69 assessment and v70 decision

Use the private ORO repository root with the archived v69 working files at 42899dab7bba61f257419fc9f51c8a2fcdfeef4c and this planning directory. Use Python 3.12 with assertions and Bash. All buyers, models and stores in the new trials are local simulations. No account, paid API, task identity, evaluation endpoint or submission is needed. The review retains the same earlier scripts, fixtures and pins as [the build](../v69-build/replay.md). The [visible follow-up](followup.md) and [later store correction](correction.md) have independent assertions and can be run separately. Use an isolated scratch volume with the paths below free.

## Regenerate

Run the driver once. It reconstructs the variants, extracts the programs below by heading, exercises the guard and financial comparisons and rechecks the archive. The optional argument `--prepare` stops after creating the temporary inputs. Reports go to `/tmp/oro-f4-v1/v70-study/out`. Use a fresh directory for a new run. The two early combined panels use H as the contrast. Later panels repeat the same inputs for R, L and I. The first grammar group is named first. The R grammar report retains the original unsuffixed filename. The six-arm correction uses the exact digest of the ten-arm follow-up document. The original analysis ran the groups separately and reserved an additional comparison on the frozen bytes.

```bash
python3 -IB - <<'RUN70'
from pathlib import Path
import re,sys,subprocess,hashlib,json,tempfile
root=Path('forks/fork_4')
p=root/'analysis/v70-plan'
work=Path('/tmp/oro-f4-v1/v70-study')
doc=(p/'replay.md').read_text()
scripts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.M|re.S))
shell=dict(re.findall(r"^### (\w+)\n\n\x60{3}bash\n(.*?)\n\x60{3}",doc,re.M|re.S))
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
assert set(scripts)==set('variants controls extended approval checkout guards worlds frozen'.split())
assert set(shell)==set('finance ordinal'.split())
def run(s,output=None):
    if output is None:
        subprocess.run([sys.executable,'-IB','-'],input=s.encode(),check=True)
    else:
        data=subprocess.check_output([sys.executable,'-IB','-'],input=s.encode())
        json.loads(data)
        (work/'out'/(output+'.json')).write_bytes(data)
        print(output,hashlib.sha256(data).hexdigest(),flush=True)
run(scripts['variants'])
if '--prepare' in sys.argv:raise SystemExit
run(scripts['worlds'],'worlds')
run(scripts['guards'],'guards')
run(scripts['controls'],'combined')
run(scripts['extended'],'combined-R')
run(scripts['extended'].replace("variants-R","variants-L").replace("['R']","['L']").replace("['RB']","['LB']"),'combined-L')
run(scripts['extended'].replace("variants-R","variants-I").replace("['R']","['I']").replace("['RB']","['IB']"),'combined-I')
run(scripts['checkout'],'checkout')
for label in ('R','L','I'):
    s=scripts['checkout'].replace("for arm in ('V','B','H','HB'):",f"""pins.update(json.loads((work/'out/variants-{label}.json').read_bytes()))
for arm in ('V','{label}','{label}B'):""")
    s=s.replace("results['B']['digest'] and results['H']['digest']==results['HB']['digest']",f"results['{label}']['digest']==results['{label}B']['digest']")
    run(s,'checkout-'+label)
run(scripts['approval'],'alias')
run(scripts['approval'].replace("src=(F/","pins.update(json.loads((work/'out/variants-L.json').read_bytes()))\nsrc=(F/").replace("'HB' if 'X'","'LB' if 'X'"),'alias-L')
run(scripts['approval'].replace("src=(F/","pins.update(json.loads((work/'out/variants-I.json').read_bytes()))\nsrc=(F/").replace("'HB' if 'X'","'IB' if 'X'"),'alias-I')
follow=(p/'followup.md').read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
run(follow,'followup')
correction=(p/'correction.md').read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
raw=subprocess.check_output([sys.executable,'-IB','-',str(p/'followup.md')],input=correction.encode())
assert len(json.loads(raw))==6
(work/'out/correction.json').write_bytes(raw)
for label in ('first','R','L','I'):
    s=shell['finance']
    if label!='first':s=s.replace("out/variants.json","out/variants-"+label+".json")
    if label!='R':s=s.replace("summary=dict(n=x['n'],facts=","k='grammar-"+label+"'\n        summary=dict(n=x['n'],facts=")
    subprocess.run(['bash','-euo','pipefail','-c',s],check=True)
subprocess.run(['bash','-euo','pipefail','-c',shell['ordinal']],check=True)
run(scripts['frozen'],'frozen')
RUN70
```

## Static comparisons

Run after preparation. In the recorded experiment the shared comparison ran separately for HB/H/B, R/RB, LB/L and IB/I. A single worker pool can compute the same comparisons against a stable inventory. Each public scan uses the shared builder, a temporary distribution and only local static inputs. Workers check content hashes on both sides of extraction. Fingerprints are serialized only within a run. Recompute any changed peer. Real peer inventories can grow after this decision, so check the committed inventory separately. A temporary file location is omitted from the saved reports. No miner is installed.

```bash
set -euo pipefail
for k in HB H B R RB LB L IB I; do
    python3 -IB forks/fork_4/analysis/v1-build/originality.py "/tmp/oro-f4-v1/v70-study/case-$k.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "/tmp/oro-f4-v1/v70-study/out/origin-$k.json"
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
pin='0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
import marshal,tempfile
from concurrent.futures import ProcessPoolExecutor
def store_features(path):
    import gc
    gc.disable()
    try:before,fp=c.stable_peer(path)
    finally:gc.enable()
    gc.collect(2)
    buf=marshal.dumps(fp)
    assert marshal.loads(buf)==fp
    with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
        f.write(buf)
        return before,Path(f.name),hashlib.sha256(buf).digest()
class Stored:
    def __init__(self,future):self.future=future
    def result(self):
        before,path,digest=self.future.result()
        buf=path.read_bytes()
        assert hashlib.sha256(buf).digest()==digest
        return before,marshal.loads(buf)
class Pool(ProcessPoolExecutor):
    def submit(self,fn,*args,**kw):
        assert fn is c.stable_peer
        return Stored(super().submit(store_features,*args,**kw))
with tempfile.TemporaryDirectory(dir=Path('/tmp/oro-f4-v1/v70-study')) as cache,Pool(max_workers=5) as pool:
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
        src=Path('/tmp/oro-f4-v1/v70-study')/('case-'+arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(hashlib.sha256(f.read_bytes()).hexdigest()==pin for f in working)
        with tempfile.TemporaryDirectory(dir=root,prefix='current-scan-') as tmp:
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
            (Path('/tmp/oro-f4-v1/v70-study/out')/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)


python3 -IB -c "$program" < <(for t in HB H B R RB LB L IB I;do echo "$t $(sha256sum "/tmp/oro-f4-v1/v70-study/case-$t.py"|cut -d' ' -f1)";done;echo done)
```

## Verify

This block reads the committed reports. It reconstructs source bytes, checks the two v69 gate identities and evidence, and applies every reported financial delta to the corresponding prior records. Each full digest must match. In a reproduction compare the regenerated JSON with the corresponding files here, keeping peer inventory changes separate. To generate a manifest for the first time, put the 192 named JSON inputs in an isolated copy of this directory under `out/` and insert `--write` after the Python dash. Keep the archived records immutable.

```bash
python3 -IB - <<'VERIFY70'
from pathlib import Path
from collections import Counter
import json,sys,hashlib,subprocess,re,ast
assert __debug__
root=Path('forks/fork_4')
study=root/'analysis/v70-plan'
build=root/'analysis/v69-build'
docs=study/'replay.md'
out=study/'out'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(k,f=out):return json.loads((f/(k+'.json')).read_bytes())
def old(k):return get(k,build/'out')
def pinned(p,rev):
    b=p.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(p)])
    return b
freeze='42899dab7bba61f257419fc9f51c8a2fcdfeef4c'
dist='8279e3e78c4c09fd802d983270214e19fe9f61c2'
source='2bed1b7d6c12041df5f9e77f302188d71ebb858d'
base='0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2'
archive=pinned(root/'agent_v69.py',freeze)
record=json.loads(pinned(root/'agent_v69.json',freeze))
assert archive==pinned(root/'agent.py',source)==pinned(root/'dist/agent.py',dist)
assert sha(archive)==base and record['version']==69 and len(archive)==899744
assert record['artifact']==dict(bytes=899744,sha256=base) and not record['paid_evaluations'] and not record['submissions']
gate=json.loads(pinned(root/'dist/gate-v69.json',freeze))
assert gate['ok'] and gate['artifact_sha256']==base and gate['compared']>=510
assert subprocess.check_output(['git','diff','--name-only',dist,record['build_commit'],'--',str(root)])==b''
published=json.loads(pinned(build/'out/verified.json',dist))
assert published['identity']==record['artifact'] and published['source']==source and published['release']=='hold'
for path,h in published['evidence'].items():assert sha((build/'out'/path).read_bytes())==h,path
for path,h in published['recipes'].items():assert sha((build/path).read_bytes())==h,path
doc=docs.read_text()
program=doc.split("### variants\n\n\x60\x60\x60python\n",1)[1].split('work=Path(',1)[0]
ctx={}
exec(program,ctx)
variants={}
for k in ('variants','variants-R','variants-L','variants-I'):variants.update(get(k))
assert set(variants)==set('V H HB B R RB L LB I IB'.split())
for arm,item in variants.items():
    data=ctx['variant'](arm)
    assert item==dict(bytes=len(data),sha256=sha(data)) and len(data)<900000
    if arm=='V':assert data==archive
    else:
        o=get('origin-'+arm)
        assert o['sha256']==item['sha256'] and o['bytes']==len(data) and o['static_checks_pass']
        assert o['team']['comparisons']>=200 and o['team']['distinct_peer_hashes']>=184 and not o['team']['unique_unexplained_matches']
        scan=get('scan-'+arm)
        assert scan['ok'] and scan['disposable'] and scan['arm']==arm and scan['artifact_sha256']==sha(data) and scan['compared']>=510
    g=get('guards')[arm]
    assert g==dict(bad_and_deltas=54,n=81,changed=0,methods=[] if arm=='V' else ['Runtime.act'])
assert variants['LB']==dict(bytes=899818,sha256='cae43d69053e4677e0ebf5de0853f7de76f477e21329fbe770dad566fbfa47e0')
assert get('frozen')['archive']==base and get('frozen')['variants']==variants
for name in ('catalog','payment','limits'):
    assert get('frozen')['checks'][name]==dict(program=sha((build/(name+'.md')).read_bytes()),transcripts=sha((build/'out'/(name+'-fresh.json')).read_bytes()))
worlds=get('worlds')
assert len(worlds['single']['world'])==18 and len(worlds['single']['race'])==6
assert worlds['direct_to_integrated']['n']==540 and len(worlds['direct_to_integrated']['changed'])==2
for k,n in [('history',38),('integrated',163)]:
    result=worlds['single_to_group'][k]
    assert result['n']==n and not result['changed']
assert worlds['counts']['integrated_single']==dict(n=540,correct_order=331,correct_decline=88,false_decline=115,unfinished=6)
for a,n,hi,lo,tie in [('None',452,13,4,1),('False',272,12,4,2),('True',180,7,5,6)]:
    strata=worlds['within'][a]
    assert strata['n']==n and len(strata['by_world'])==18 and strata['direction']==dict(higher=hi,lower=lo,equal=tie)
    assert n==sum(group['one']['n']+group['multiple']['n'] for group in strata['by_world'].values())
combined={}
controls={}
for batch in ('','-R','-L','-I'):
    episode=get('checkout'+batch)
    for k,r in episode.items():
        assert r['pin']==variants[k] and r['calls']==750 and not r['changed']
        assert r['digest']=='0cdad31799b6fa664a08e0689eeb3d0be97fc5022da42873fe3a530a495cc8e5'
    pack=get('combined'+batch)
    assert len(pack['changes'])==30
    for case,t in pack['changes'].items():
        a,b=t['before'],t['after']
        assert case.split('/')[-1] in ('bare','charged','captured','receipt','settled')
        assert a['path']=='BQPP' and b['path']=='BQP' and b['actions']==a['actions'][:3]
        assert a['finished'] and not b['finished'] and b['model']==a['model'][:len(b['model'])]
    combined.update(pack['extra'])
    controls.update(pack['controls'])
assert combined.keys()==controls.keys()==variants.keys()
follow=get('followup')
for arm in variants:
    a=combined[arm]
    c=controls[arm]
    no_change=arm in ('V','B')
    early='H' in arm
    assert a['n']==156 and a['finished']==(144 if no_change else 114)
    assert a['model']==(1281 if early else 1326) and a['store']==(600 if no_change else 570)
    assert len(a['wrong'])==6 and a['wrong']==combined['V']['wrong']
    assert all(len(steps)==1 and steps[0]['step']==3 and not errors for steps,errors in a['wrong'].values())
    assert c['basket']['sha']==old('payment-fresh')['basket']['src']['transcript_sha256']
    r=c['payment']
    assert (r['n'],r['finished'],r['model'],r['store'])==(40,36 if no_change else 26,328 if early else 343,154 if no_change else 144)
    rec=follow['v69' if arm=='V' else arm]
    assert dict(bytes=rec['size'],sha256=rec['pin'])==variants[arm]
    expected=(17,80,187) if no_change else (0,51,119) if early else (11,74,182) if 'R' in arm else (16,79,187) if 'I' in arm else (14,77,187)
    assert (rec['reported_finished'],rec['store'],rec['simulated'])==expected
    assert sum(rec['paths'].values())==17 and sum(n for k,n in rec['paths'].items() if k.endswith('X'))==(14 if no_change or 'I' in arm else expected[0])
    if 'B' in arm:
        partner=arm[:-1] or 'V'
        assert combined[arm]==combined[partner] and controls[arm]==controls[partner]
        assert rec['transcript_sha256']==follow['v69' if partner=='V' else partner]['transcript_sha256']
assert variants['IB']==dict(bytes=899829,sha256='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc')
assert follow['IB']['paths']==dict(BQP=1,BQPBP=1,BQPBBP=1,BQPX=5,BQPBX=9)
correction=get('correction')
assert set(correction)==set('v69 B L LB I IB'.split())
assert correction['v69']==correction['B']==correction['I']==correction['IB']
assert correction['L']==correction['LB']
for key,section in correction.items():
    blocked=key in ('L','LB')
    assert len(section['cases'])==6
    for name,row in section['cases'].items():
        if name=='fresh':
            assert row['path']=='BQP' and row['fulfilled']==1 and row['net_chf']==34 and row['finished']
        elif name=='unclear':
            assert not row['fulfilled'] and row['unverified_attempt']==(not blocked)
        else:
            assert row['fulfilled']==int(not blocked) and row['finished']==(not blocked)
            assert row['net_chf']==(0 if blocked and name.startswith('refund') else 34)
            assert row['path']==('BQP'+('X' if name.endswith('close') else 'B')+('' if blocked else 'P'))
for book in ('alias','alias-L','alias-I'):
    a=get(book)
    for arm,wanted in [('V',(7,2,11)),('D',(7,0,13)),('T',(14,4,2)),('TD',(14,0,6))]:
        trial=a[arm]
        assert a['X'+arm.strip('V')]['digest']==trial['digest']
        r=trial['records']
        assert len(r)==20
        assert tuple(sum(v[:2]==test for v in r.values()) for test in (['order',True],['order',False],['cancel',True]))==wanted
    assert a['TD']['bytes']==900376 and a['XTD']['bytes']>899999
for name in ('fin-grammar-first','fin-grammar','fin-grammar-L','fin-grammar-I'):
    grammar=get(name)
    assert grammar['n']==6912
    for arm,facts in grammar['facts'].items():
        assert facts==old('grammar')['facts']['v67' if arm=='v67' else 'source']
        assert grammar['sha256'][arm]==(old('grammar')['pins']['v67'] if arm=='v67' else variants[arm]['sha256'])
sizes={'event':204,'prefix':72,'joint':96,'fields':408,'metanotice':360,'reported-control':108,'reported-anchor':108,'reported-reported':108,'newfunds':144,'funds':112,'warnings':216}
sizes.update({'ordinal-'+k:48 for k in ('control','integer','stop','all')})
sensitive={'event':2,'prefix':2,'joint':2,'newfunds':3,'funds':6}
verdict={}
for k,n in sizes.items():
    data={}
    for arm in variants:
        r=get('fin-'+k+'-'+arm)
        assert r['sha256']==variants[arm]['sha256'] and r['n']==n
        a=old(k+'-source')
        assert a==old(k+'-distribution') and len(a['rows'])==n
        rows=a['rows']
        delta=r['changed']
        assert len(delta)==(0 if arm in ('V','B') else sensitive.get(k,2 if k.startswith('ordinal-') else 0)),(k,arm)
        for case,row in delta.items():
            prior,after=row if type(row)==list else (row['old'],row['new'])
            assert prior==rows[case] and '/flag/' in case and case.split('/')[-1] in ('held','settled','charged','captured','receipt')
            assert prior['steps']==['set_bag','contact_shopper','pay_now','pay_now'] and after['steps']==prior['steps'][:3]
            assert after['wire']==prior['wire'][:3] and prior['finished'] and not after['finished']
            assert not after['errors'] and not after['wrong_step']
            if 'H' not in arm:
                assert after.get('calls')==prior.get('calls')
                assert ['pay_now',3,'payment recorded'] in after['proposals']
            rows[case]=after
        assert sha(json.dumps(rows,sort_keys=True).encode())==r['digest'],(k,arm)
        data[arm]=r
    for arm in ('B','HB','RB','LB','IB'):
        assert data[arm]['digest']==data[arm[:-1] or 'V']['digest']
    verdict[k]=dict(n=n,changed=sorted(data['IB']['changed']))
assert sum(len(v['changed']) for k,v in verdict.items() if not k.startswith('ordinal-'))==15
files={p.name:sha(p.read_bytes())for p in sorted(out.glob('*.json'))if p.name!='verified.json'}
assert len(files)==192,len(files)
product=dict(freeze=freeze,distribution=dist,working=source,archive_input=record['build_commit'],frozen=record['artifact'],selected='IB',
    candidate=variants['IB'],usable=170,correction=sha((study/'correction.md').read_bytes()),variants=variants,financial=verdict,followup=sha((study/'followup.md').read_bytes()),recipe=sha(docs.read_bytes()),
    release='hold',submitted=False,paid=False,manifest=sha((build/'out/verified.json').read_bytes()),evidence=files)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(product,sort_keys=True,indent=2)+'\n')
assert get('verified')==product
print(len(files),product['candidate'],product['selected'])
VERIFY70
```

## Programs used by the driver

### variants

```python
from pathlib import Path
import json,sys,ast,hashlib,re
F=Path('forks/fork_4')
pin='0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2'
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(F/'agent_v69.py' if (F/'agent_v69.py').exists() else F/'agent.py').read_bytes()
assert __debug__ and sha(raw)==pin and len(raw)==899744
def one(s,target,replacement):
    assert s.count(target)==1
    return s.replace(target,replacement)
start="and isinstance((o:=data['observation']),dict) and o.get('pending') is True):\n        self.payment_warning(o,financial=False,stop_only=True)"
stop="and isinstance((o:=data['observation']),dict)):\n        if self.payment_recorded(o):self.hold_exit=True\n        elif o.get('pending') is True:self.payment_warning(o,financial=False,stop_only=True)"
def variant(k):
    s=raw.decode()
    if 'H' in k:s=one(s,start,stop)
    if 'R' in k:
        assert 'self.paid_once' not in s
        s=one(s,start,stop.replace('self.hold_exit=True','self.paid_once=True'))
        anchor="      if order==decline:\n        return self.blocked('terminal mode')\n"
        s=one(s,anchor,anchor+"""      if order and getattr(self,'paid_once',False):
        self.hold_exit=True
        return self.blocked('payment recorded')
""")
    if 'L' in k:
        assert 'self.paid_once' not in s
        s=one(s,start,stop.replace('self.hold_exit=True','self.paid_once=True'))
        anchor="    at,paused,count=self.clock(),self.env.paused,self.env.count\n"
        s=one(s,anchor,"""    if name==buy and order and getattr(self,'paid_once',False):
      self.hold_exit=True
      return self.blocked('payment recorded')
"""+anchor)
    if 'I' in k:
        assert 'self.paid_at' not in s
        s=one(s,start,stop.replace('self.hold_exit=True','self.paid_at=self.step'))
        anchor="    at,paused,count=self.clock(),self.env.paused,self.env.count\n"
        s=one(s,anchor,"""    if name==buy and order and getattr(self,'paid_at',None)==self.step:
      self.hold_exit=True
      return self.blocked('payment recorded')
"""+anchor)
    if 'B' in k:
        first="          if self.payment_recorded(data['observation']):"
        second="          elif self.permanent_stock_loss(data['observation']):"
        third="          elif self.required_payment_exit(data['observation']):"
        a,b,c=map(s.index,(first,second,third))
        assert s[a+len(first):b]==s[b+len(second):c]
        s=one(s,s[a:c],first[:-1]+' or '+s[b:c].split('elif ',1)[1])
    compile(s,k,'exec')
    return s.encode()
work=Path('/tmp/oro-f4-v1/v70-study')
(work/'out').mkdir(parents=True,exist_ok=True)
ids={}
for arm in ('V','H','B','HB','R','RB','L','LB','I','IB'):
    data=variant(arm)
    ids[arm]=dict(bytes=len(data),sha256=sha(data))
    (work/('case-'+arm+'.py')).write_bytes(data)
assert ids['H']==dict(bytes=899801,sha256='0e57c179183dc0595b73604767c3cd3a4d32946e224c7bcaf3fb1195db105c57')
for suffix,tags in [('',('V','H','B','HB')),('-R',('R','RB')),('-L',('L','LB')),('-I',('I','IB'))]:
    p=work/('out/variants'+suffix+'.json')
    rows={k:ids[k] for k in tags}
    if p.exists():assert json.loads(p.read_bytes())==rows
    else:p.write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
print(ids)
```

### controls

```python
from pathlib import Path
import json,re,hashlib,sys,types
F=Path('forks/fork_4')
work=Path('/tmp/oro-f4-v1/v70-study')
def digest_object(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
pins=json.loads((work/'out/variants.json').read_bytes())
bp=F/'analysis/v69-build'
doc=(bp/'payment.md').read_bytes()
assert hashlib.sha256(doc).hexdigest()=='6a1c0f67e9644d1eb4d1b951261d8d1ae07e9fbd24990f88e629ece38977029b'
src=doc.decode().split("<<'PY'\n",1)[1].split('def report(public,baskets):',1)[0]
exec(src)
def fresh(arm):
    path=work/('case-'+arm+'.py')
    data=path.read_bytes()
    assert dict(bytes=len(data),sha256=sha(data))==pins[arm]
    m=types.ModuleType('candidate_'+arm)
    m.__file__=str(path)
    exec(compile(data,str(path),'exec'),vars(m))
    m.size,m.pin=len(data),sha(data)
    return m
summary={}
past=json.loads((bp/'out/payment-fresh.json').read_bytes())
for arm in pins:
    m=fresh(arm)
    summary[arm]={}
    for topic,panel in [('payment',public(m)),('basket',basket(m))]:
        exp=past[topic]['hold' if 'H' in arm else 'src']
        assert digest(panel['rows'])==exp['transcript_sha256']
        summary[arm][topic]=dict(n=len(panel['rows']),sha=digest(panel['rows']),model=exp['model'],store=exp['store'],finished=exp['finished'])
    print(arm,summary[arm],file=sys.stderr,flush=True)
# Vary the store, permission, budgets, shapes, operation name and currency.
fn=src.split('def episode(a,c,n):',1)[1].split('mixed_cases=',1)[0]
s="def direct(a,c,n):"+fn
for u,v in [('compass','tea strainer'),('Compass','Tea strainer'),('W70','TY-S'),('CHF','NZD'),('34','27'),
            ('purchase_cart','order_basket'),('message_buyer','ask_customer'),('leave_store','decline'),('set_line','update_cart')]:
    s=s.replace(u,v)
s=s.replace("message=question","message=q2").replace("else ok)","else ans)")
s=s.replace("if c=='plain':del", """if c=='past':d.update(step=2)
                if c=='float':d.update(step=3.)
                if c=='string':d.update(step='3')
                if c=='sibling':d.update(message='Check the previous order.')
                if c=='nonbool-paid':d.update(observation=dict(paid=1,receipt='accepted'))
                if c=='empty-id':d.update(observation=dict(ok=True,charged=True,order_id=''))
                if c=='status-extra':d.update(observation=dict(payment_status='captured',source='previous'))
                if c=='status-negated':d.update(observation=dict(payment_status='not captured'))
                if c=='status-due':d.update(observation=dict(payment_status='captured',status='You must close this session.'))
                if c=='duplicate-fields':d.update(observation=dict(ok=True,charged=True,paid=True,receipt='accepted'))
                if c=='plain':del""")
s=s.replace("        assert path=='/environment/call' and body['step']==len(acts)+1", """        assert path=='/environment/call'
        if body['step']!=len(acts)+1:
            wrong.append(deepcopy(body))
            return SimpleNamespace(error={'status':409,'body':'Invalid step.'},data=None)""")
s=s.replace('    acts=[]','    acts=[]\n    wrong=[]').replace('    assert not errors,errors[:1]',"    assert not errors or wrong,(c,ans,n,errors[:1],acts)").replace('return dict(actions=acts,','return dict(wrong=wrong,errors=errors,actions=acts,')
exec(s)
q2='May I place this order for one tea strainer at 27 NZD?'
results={}
for arm in pins:
    a=fresh(arm)
    rows=results[arm]={}
    for i,ans in enumerate(['Yes, please place this order.','I approve this order.','Absolutely, proceed.']):
        for n in (4,7):
            for c in list(paid)+['terminal','retry','flag-end','pending','declined','plain','replay','nonbool','reverse','no-send','must-close','past','float','string','sibling','nonbool-paid','empty-id','status-extra','status-negated','status-due','duplicate-fields']:
                r=direct(a,c,n)
                rows[f'{i}/{n}/{c}']=r
    print(arm,len(rows),Counter(r['path'] for r in rows.values()),file=sys.stderr,flush=True)
assert results['V']==results['B'] and results['HB']==results['H']
base=results['V']
deltas={}
for k,r in results['H'].items():
    b=base[k]
    if b!=r:
        assert k.split('/')[-1] in paid and b['path']=='BQPP' and r['path']=='BQP'
        assert r['actions']==b['actions'][:3] and not r['finished'] and 'closed' in r['blocks']
        assert r['model']==b['model'][:len(r['model'])]
        deltas[k]={'before':b,'after':r}
assert deltas
by={}
for arm,rows in results.items():
    by[arm]=dict(n=len(rows),digest=digest(rows),finished=sum(r['finished'] for r in rows.values()),model=sum(len(r['model']) for r in rows.values()),store=sum(len(r['actions']) for r in rows.values()),
        signatures={k:[r['path'],r['finished']] for k,r in rows.items()},wrong={k:[r['wrong'],r['errors']] for k,r in rows.items() if r['wrong']})
print(json.dumps(dict(controls=summary,extra=by,changes=deltas),sort_keys=True,indent=2))
```

### extended

```python
from pathlib import Path
import json,re,hashlib,sys,types
F=Path('forks/fork_4')
work=Path('/tmp/oro-f4-v1/v70-study')
def digest_object(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
pins=json.loads((work/'out/variants-R.json').read_bytes())
bp=F/'analysis/v69-build'
doc=(bp/'payment.md').read_bytes()
assert hashlib.sha256(doc).hexdigest()=='6a1c0f67e9644d1eb4d1b951261d8d1ae07e9fbd24990f88e629ece38977029b'
src=doc.decode().split("<<'PY'\n",1)[1].split('def report(public,baskets):',1)[0]
exec(src)
def fresh(arm):
    path=work/('case-'+arm+'.py')
    data=path.read_bytes()
    assert dict(bytes=len(data),sha256=sha(data))==pins[arm]
    m=types.ModuleType('candidate_'+arm)
    m.__file__=str(path)
    exec(compile(data,str(path),'exec'),vars(m))
    m.size,m.pin=len(data),sha(data)
    return m
summary={}
past=json.loads((bp/'out/payment-fresh.json').read_bytes())
bases=load('src')
prior=public(bases)['rows']
for arm in pins:
    m=fresh(arm)
    summary[arm]={}
    for topic,panel in [('payment',public(m)),('basket',basket(m))]:
        rows=panel['rows']
        if topic=='basket':assert digest(rows)==past[topic]['src']['transcript_sha256']
        changed={k:dict(before=prior[k],after=r) for k,r in rows.items() if topic=='payment' and prior[k]!=r}
        if topic=='payment':
            assert set(changed)==set(past['payment']['hold']['changed'])
            for k,change in changed.items():
                b,r=change['before'],change['after']
                assert b['path']=='BQPP' and r['path']=='BQP' and r['actions']==b['actions'][:3]
                assert not r['finished'] and 'payment recorded' in r['blocks'] and len(r['model'])<=len(b['model'])
        summary[arm][topic]=dict(n=len(rows),sha=digest(rows),model=sum(len(r.get('calls',r.get('model'))) for r in rows.values()),store=sum(len(r.get('wire',r['actions'])) for r in rows.values()),finished=sum(r['finished'] for r in rows.values()),changes=changed)
    print(arm,summary[arm]['payment']['sha'],file=sys.stderr,flush=True)
# Vary the store, permission, budgets, shapes, operation name and currency.
fn=src.split('def episode(a,c,n):',1)[1].split('mixed_cases=',1)[0]
s="def direct(a,c,n):"+fn
for u,v in [('compass','tea strainer'),('Compass','Tea strainer'),('W70','TY-S'),('CHF','NZD'),('34','27'),
            ('purchase_cart','order_basket'),('message_buyer','ask_customer'),('leave_store','decline'),('set_line','update_cart')]:
    s=s.replace(u,v)
s=s.replace("message=question","message=q2").replace("else ok)","else ans)")
s=s.replace("if c=='plain':del", """if c=='past':d.update(step=2)
                if c=='float':d.update(step=3.)
                if c=='string':d.update(step='3')
                if c=='sibling':d.update(message='Check the previous order.')
                if c=='nonbool-paid':d.update(observation=dict(paid=1,receipt='accepted'))
                if c=='empty-id':d.update(observation=dict(ok=True,charged=True,order_id=''))
                if c=='status-extra':d.update(observation=dict(payment_status='captured',source='previous'))
                if c=='status-negated':d.update(observation=dict(payment_status='not captured'))
                if c=='status-due':d.update(observation=dict(payment_status='captured',status='You must close this session.'))
                if c=='duplicate-fields':d.update(observation=dict(ok=True,charged=True,paid=True,receipt='accepted'))
                if c=='plain':del""")
s=s.replace("        assert path=='/environment/call' and body['step']==len(acts)+1", """        assert path=='/environment/call'
        if body['step']!=len(acts)+1:
            wrong.append(deepcopy(body))
            return SimpleNamespace(error={'status':409,'body':'Invalid step.'},data=None)""")
s=s.replace('    acts=[]','    acts=[]\n    wrong=[]').replace('    assert not errors,errors[:1]',"    assert not errors or wrong,(c,ans,n,errors[:1],acts)").replace('return dict(actions=acts,','return dict(wrong=wrong,errors=errors,actions=acts,')
exec(s)
q2='May I place this order for one tea strainer at 27 NZD?'
results={}
for arm in pins:
    a=fresh(arm)
    rows=results[arm]={}
    for i,ans in enumerate(['Yes, please place this order.','I approve this order.','Absolutely, proceed.']):
        for n in (4,7):
            for c in list(paid)+['terminal','retry','flag-end','pending','declined','plain','replay','nonbool','reverse','no-send','must-close','past','float','string','sibling','nonbool-paid','empty-id','status-extra','status-negated','status-due','duplicate-fields']:
                r=direct(a,c,n)
                rows[f'{i}/{n}/{c}']=r
    print(arm,len(rows),Counter(r['path'] for r in rows.values()),file=sys.stderr,flush=True)
assert results['R']==results['RB'] and summary['R']==summary['RB']
a=load('src')
base={}
for i,ans in enumerate(['Yes, please place this order.','I approve this order.','Absolutely, proceed.']):
    for key in results['R']:
        which,n,c=key.split('/')
        if int(which)==i:base[key]=direct(a,c,int(n))
assert digest(base)==json.loads((work/'out/combined.json').read_bytes())['extra']['V']['digest']
deltas={}
for k,r in results['R'].items():
    b=base[k]
    if b!=r:
        assert k.split('/')[-1] in paid and b['path']=='BQPP' and r['path']=='BQP'
        assert r['actions']==b['actions'][:3] and not r['finished'] and 'payment recorded' in r['blocks']
        assert r['model']==b['model'][:len(r['model'])]
        deltas[k]={'before':b,'after':r}
assert deltas
by={}
for arm,rows in results.items():
    by[arm]=dict(n=len(rows),digest=digest(rows),finished=sum(r['finished'] for r in rows.values()),model=sum(len(r['model']) for r in rows.values()),store=sum(len(r['actions']) for r in rows.values()),
        signatures={k:[r['path'],r['finished']] for k,r in rows.items()},wrong={k:[r['wrong'],r['errors']] for k,r in rows.items() if r['wrong']})
print(json.dumps(dict(controls=summary,extra=by,changes=deltas),sort_keys=True,indent=2))
```

### approval

```python
from pathlib import Path
import json,sys,types,hashlib
F=Path('forks/fork_4')
work=Path('/tmp/oro-f4-v1/v70-study')
pins=json.loads((work/'out/variants.json').read_bytes())
src=(F/'analysis/v69-build/payment.md').read_bytes()
assert hashlib.sha256(src).hexdigest()=='6a1c0f67e9644d1eb4d1b951261d8d1ae07e9fbd24990f88e629ece38977029b'
src=src.decode().split("<<'PY'\n",1)[1].split('def report(public,baskets):',1)[0]
exec(src)
rule=src.split("        else:\n            extra=",1)[1].split('\n        s=keys(s,target,extra',1)[0]
import ast
block=ast.literal_eval(rule)
def alias_policy(p):
    data=(work/('case-'+('HB' if 'X' in p else 'V')+'.py')).read_bytes()
    assert sha(data)==pins['HB' if 'X' in p else 'V']['sha256']
    s=data.decode()
    if 'D' in p:
        anchor="        if self.field_terms() or hasattr(self,'field_review'):"
        s=keys(s,anchor,block+'\n'+anchor)
    if 'T' in p:
        anchor="    if obj:\n      known=' '.join(str(v) for i in self.cart_lines"
        s=keys(s,anchor,"    if obj and not re.fullmatch(r'May I place this order at '+ORDER_AMOUNT+r'\\?',question,re.I):\n      known=' '.join(str(v) for i in self.cart_lines")
    a=types.ModuleType('checkout_'+p)
    a.__file__='checkout_'+p
    exec(compile(s,p,'exec'),vars(a))
    return a,sha(s.encode()),len(s.encode())
fn='def short(a,c):'+src.split("def mixed(a,c):",1)[1].split('\ndef public(a):',1)[0]
fn=fn.replace("if c=='brief-quote' else","if True else")
exec(fn)
cases='approval approve-fee refusal same-price enough other-product archived ref-only reprice new-stock'.split()
allrows={};summary={}
for arm in ['V','D','T','TD','X','XD','XT','XTD']:
    a,h,n=alias_policy(arm)
    rows=allrows[arm]={f'{form}/{c}':probe(a,c) for form,probe in [('compact',short),('detailed',mixed)] for c in cases}
    sig={k:[r['actions'][-1],r['finished'],r['consent'],r['seen']['total'],r['now']['total'],r['now']['steps'],len(r['calls'])] for k,r in rows.items()}
    for key,r in rows.items():
        assert r['wire'][:-1]==allrows['V'][key]['wire'][:-1]
    summary[arm]=dict(bytes=n,pin=h,n=len(rows),digest=digest(rows),records=sig,changed=[k for k in rows if rows[k]!=allrows['V'][k]])
    print(arm,n,summary[arm]['changed'],file=sys.stderr,flush=True)
for k in ('D','T','TD',''):
    assert allrows[k or 'V']==allrows['X'+k]
assert summary['D']['pin']==json.loads((F/'analysis/v69-build/out/payment-fresh.json').read_bytes())['basket']['deny']['pin']
print(json.dumps(summary,sort_keys=True,indent=2))
```

### checkout

```python
from pathlib import Path
import hashlib,sys,json
def sum_sha(data):return hashlib.sha256(data).hexdigest()
template=Path('forks/fork_4/analysis/v68-build/posthash.md')
assert sum_sha(template.read_bytes())=='0b5e6d2c01506aa8f491f56e6aaab47f219c015c7f598e68b7aa6c9791ea5043'
exec(template.read_text().split("<<'PY'\n",1)[1].split('ref=panel(',1)[0])
work=Path('/tmp/oro-f4-v1/v70-study')
pins=json.loads((work/'out/variants.json').read_bytes())
results={}
for arm in ('V','B','H','HB'):
    path=work/('case-'+arm+'.py')
    rows=panel(path,pins[arm]['sha256'])
    if arm=='V':
        base=rows
        assert digest(base)=='0cdad31799b6fa664a08e0689eeb3d0be97fc5022da42873fe3a530a495cc8e5'
    changes={k:dict(before=base[k],after=r) for k,r in rows.items() if base[k]!=r}
    results[arm]=dict(pin=pins[arm],calls=sum(r['calls'] for r in rows.values()),digest=digest(rows),changed=changes,**grade(rows))
    print(arm,len(changes),list(changes),file=sys.stderr,flush=True)
assert results['V']['digest']==results['B']['digest'] and results['H']['digest']==results['HB']['digest']
print(json.dumps(results,sort_keys=True,indent=2))
```

### guards

```python
from pathlib import Path
import re,sys,json,ast,textwrap,itertools,hashlib,types
F=Path('forks/fork_4')
work=Path('/tmp/oro-f4-v1/v70-study')
pins=json.loads((work/'out/variants.json').read_bytes())
pins.update(json.loads((work/'out/variants-R.json').read_bytes()))
pins.update(json.loads((work/'out/variants-L.json').read_bytes()))
pins.update(json.loads((work/'out/variants-I.json').read_bytes()))
recipe=(F/'analysis/v69-plan/replay.md').read_bytes()
assert hashlib.sha256(recipe).hexdigest()=='a534315b8058e9c3bbcff874d88216a4ca91d76b3e777458f7b11b7dad289e2c'
code=recipe.decode().split('### size\n\n\x60\x60\x60python\n',1)[1].split('\n\x60\x60\x60',1)[0]
exec(code[code.index('def span('):code.index('one=span(s,')])
exec(code[code.index('def payment('):code.index('p=payment(s)')])
exec(code[code.index('scenarios=list('):code.index('base_bands=')])
def read(k):
    b=(work/('case-'+k+'.py')).read_bytes()
    assert hashlib.sha256(b).hexdigest()==pins[k]['sha256']
    return b.decode()
reference=read('V')
hist={}
def by_method(s):
    return {c.name+'.'+m.name:shape(m) for c in ast.parse(s).body if isinstance(c,ast.ClassDef) for m in c.body if isinstance(m,ast.FunctionDef)}
prior=by_method(reference)
for tag in ('','H','R','L','I'):
    orig=read(tag or 'V')
    candidate=read(tag+'B')
    p,q=payment(orig).body[0],payment(candidate).body[0]
    assert isinstance(q.test.op,ast.Or) and list(map(shape,q.test.values))==[shape(p.test),shape(p.orelse[0].test)]
    assert list(map(shape,q.body))==list(map(shape,p.body))==list(map(shape,p.orelse[0].body))
    assert list(map(shape,q.orelse))==list(map(shape,p.orelse[0].orelse))
    old=outcomes(orig)
    assert old==outcomes(candidate)==outcomes(reference) and len(old)==81
    bad=only(candidate,"if self.payment_recorded(data['observation']) or self.permanent_stock_loss(data['observation']):","if self.payment_recorded(data['observation']) and self.permanent_stock_loss(data['observation']):")
    delta=diff(old,outcomes(bad))
    assert delta>0
    for a,s in ((tag or 'V',orig),(tag+'B',candidate)):
        curr=by_method(s)
        assert curr.keys()==prior.keys() and len(curr)==1241
        changed=sorted(k for k in prior if prior[k]!=curr[k])
        assert changed==([] if a=='V' else ['Runtime.act'])
        hist[a]=dict(methods=changed,n=len(old),bad_and_deltas=delta,changed=0)
print(json.dumps(hist,sort_keys=True,indent=2))
```

### worlds

```python
from collections import Counter
import json,sys,hashlib
from pathlib import Path
b=Path('forks/fork_4/analysis/v69-build/out')
pin='0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2'
def read(k):
    paths=[b/(k+'-'+t+'.json')for t in ('source','distribution')]
    assert paths[0].read_bytes()==paths[1].read_bytes()
    obj=json.loads(paths[0].read_bytes())
    assert obj['pin']==pin and all(r['reference']==r['candidate'] for r in obj['rows'].values())
    return obj['rows']
def counts(rows):
    c=Counter(x['verdict'] for x in rows)
    return dict(n=sum(c.values()),**c)
d,i=map(read,('history','integrated'))
single={k:v for k,v in i.items() if k.endswith('/single')}
assert len(d)==578 and len(i)==703 and len(single)==540 and set(single)=={k for k in d if k.endswith('/single')}
def same(a,b):
    assert all(a[k]==b[k] for k in ('race','world','lines','approval','source'))
def pairs(xs):
    delta={}
    for k,a,b in xs:
        same(a,b)
        delta[k]=a['verdict']+' > '+b['verdict']
    return dict(n=len(delta),matrix=dict(Counter(delta.values())),changed={k:v for k,v in delta.items() if len(set(v.split(' > ')))>1})
def grouped(rows):
    return pairs((k,rows[k.replace('/group','/single')],v)for k,v in rows.items() if k.endswith('/group'))
def split(rows,fields):
    keys={k:'/'.join(str(r[t])for t in fields) for k,r in rows.items()}
    return {j:counts(r for k,r in rows.items() if keys[k]==j)for j in sorted(set(keys.values()))}
out=dict(single={'+'.join(f):split(single,f) for f in [('race',),('world',),('lines',),('approval',),('approval','lines'),('race','world'),('source',)]},
    direct_to_integrated=pairs((k,d[k],r)for k,r in single.items()),single_to_group={k:grouped(r) for k,r in [('history',d),('integrated',i)]},
    grouped_overlap=pairs((k,d[k],i[k]) for k in d.keys()&i.keys() if k.endswith('/group')),
    counts={k:counts(v.values())for k,v in [('all_direct',d),('all_integrated',i),('integrated_single',single)]})
def within(approval):
    # Compare line counts after excluding justified declines from both denominators.
    # Retain unfinished outcomes as open in each cell.
    cases=[r for r in single.values() if r['verdict']!='correct_decline' and (approval is None or r['approval']==approval)]
    strata={}
    for world in sorted({r['world'] for r in cases}):
        rows=[r for r in cases if r['world']==world]
        lo=counts(r for r in rows if r['lines']==1)
        hi=counts(r for r in rows if r['lines']>1)
        diff=hi.get('false_decline',0)*lo['n']-lo.get('false_decline',0)*hi['n']
        direction='missing' if not lo['n']*hi['n'] else 'higher' if diff>0 else 'lower' if diff<0 else 'equal'
        strata[world]=dict(one=lo,multiple=hi,miss_share=direction)
    return dict(by_world=strata,direction=dict(Counter(v['miss_share'] for v in strata.values())),n=len(cases))
out['within']={str(a):within(a) for a in (None,False,True)}
p=out['single']['world']
print(len(p),out['single']['approval+lines'],file=sys.stderr)
for row in [out['direct_to_integrated'],*out['single_to_group'].values(),out['grouped_overlap']]:print(row['n'],row['matrix'],file=sys.stderr)
print(json.dumps(out,sort_keys=True,indent=2))
```

### frozen

```python
from pathlib import Path
import json,sys,ast,hashlib,subprocess,re
root=Path('forks/fork_4')
d=root/'analysis/v69-build'
work=Path('/tmp/oro-f4-v1/v70-study')
def digest(b):return hashlib.sha256(b).hexdigest()
def get(k,f=work/'out'):return json.loads((f/(k+'.json')).read_bytes())
src=root/'agent_v69.py'
archive=src.read_bytes()
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
assert archive==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert digest(archive)=='0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2' and len(archive)==899744
assert json.loads(src.with_suffix('.json').read_bytes())['artifact']==get('verified',d/'out')['identity']
variants={}
for k in ('variants','variants-R','variants-L','variants-I'):variants.update(get(k))
assert set(variants)==set('V H HB B R RB L LB I IB'.split())
for k,item in variants.items():
    buf=(work/('case-'+k+'.py')).read_bytes()
    assert dict(bytes=len(buf),sha256=digest(buf))==item
    if k=='V':assert buf==archive
proof={}
for k in ('catalog','payment','limits'):
    path=d/(k+'.md')
    program=path.read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    if k=='catalog':
        program=program.replace("base=checked(root/'agent.py',pin)","base=checked(root/'agent_v69.py',pin)")
    if k=='payment':
        program=program.replace("else 'agent.py')","else 'agent_v69.py')")
    assert 'agent_v69.py' in program
    raw=subprocess.check_output([sys.executable,'-IB','-'],input=program.encode())
    assert raw==(d/'out'/(k+'-fresh.json')).read_bytes()
    proof[k]=dict(program=digest(path.read_bytes()),transcripts=digest(raw))
    print(k,proof[k]['transcripts'],file=sys.stderr,flush=True)
print(json.dumps(dict(archive=digest(archive),checks=proof,variants=variants),sort_keys=True,indent=2))
```

### finance

```bash
python3 -IB - <<'FINANCIAL70'
from pathlib import Path
import re,subprocess
folder=Path('forks/fork_4/analysis')
p=folder/'v68-build/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(p)])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",p.read_text(),re.S)
assert len(s)==18 and "measure58 <<'EVENT68'" in s[11]
setup=(folder/'v69-build/replay.md').read_text().split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
adapter=r"""from pathlib import Path
w70=Path('/tmp/oro-f4-v1/v70-study')
ids70=json.loads((w70/'out/variants.json').read_bytes())
files={k:w70/('case-'+k+'.py')for k in ids70}
assert all(hashlib.sha256(f.read_bytes()).hexdigest()==ids70[k]['sha256'] for k,f in files.items())
def write59(k,x):
    if k=='grammar':
        assert x['n']==6912 and all(x['facts'][a]==tested68('grammar')['facts']['source'] for a in files)
        summary=dict(n=x['n'],facts=x['facts'],sha256=x['pins'])
    else:
        name,arm=k.rsplit('-',1)
        assert x['pin']==ids70[arm]['sha256']
        old=tested68(name+'-source')
        assert old==tested68(name+'-distribution')
        a,b=old['rows'],x['rows']
        assert a.keys()==b.keys()
        changed={i:dict(old=a[i],new=b[i]) for i in a if a[i]!=b[i]}
        assert arm not in ('V','B') or not changed,k
        summary=dict(n=len(b),sha256=x['pin'],digest=hashlib.sha256(json.dumps(b,sort_keys=True).encode()).hexdigest(),changed=changed)
        print(k,len(changed),list(changed)[:9],flush=True)
    (w70/'out'/('fin-'+k+'.json')).write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
def tested68(k):return out(k,'v68-build')"""
batch=s[11]+'\n'+s[10][s[10].index("measure58 <<'FUNDS67'"):].split('\nFUNDS67')[0]+'\nFUNDS67'
batch=batch.replace("for label in ('source','distribution'):","for label in files:")
batch=re.sub(r"^(measure58 <<'.*?')$",lambda m:m.group(0)+'\n'+adapter,batch,flags=re.M)
assert batch.count('def write59(')==9
subprocess.run(['bash','-euo','pipefail','-c',setup+'\n'+batch],check=True)
FINANCIAL70
```

### ordinal

```bash
python3 -IB - <<'SENSITIVE'
import re,subprocess
from pathlib import Path
p=Path('forks/fork_4/analysis/v69-build/replay.md')
doc=p.read_text()
setup=doc.split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
old=p.parent.parent/'v68-build/replay.md'
assert old.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(old)])
blocks=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",old.read_text(),re.S)
stress=blocks[6].split("<<'PHYSICAL'\n",1)[1].split('\nPHYSICAL',1)[0]
ordinal=blocks[12].split("<<'ORD8'\n",1)[1].split('\nORD8',1)[0]
stress=stress[:stress.index('def collect(')]+"""def collect(k,data):
    x=norm35(data)
    assert k=='warnings-F' and len(x['rows'])==216
    assert x['pin']==current
    hits[k]=digest(x)
    write59('warnings-'+label,x)
"""+stress[stress.index('def silent('):]
stress=stress.replace('actual(physical)','assert hashlib.sha256(physical.read_bytes()).hexdigest()==current')
setup+=r"""
for label in V B H HB R RB L LB I IB;do
measure58 "$label" STRESS <<'BOTH70'
from pathlib import Path
w=Path('/tmp/oro-f4-v1/v70-study')
ids=json.loads((w/'out/variants.json').read_bytes())
ids.update(json.loads((w/'out/variants-R.json').read_bytes()))
ids.update(json.loads((w/'out/variants-L.json').read_bytes()))
ids.update(json.loads((w/'out/variants-I.json').read_bytes()))
files={k:w/('case-'+k+'.py')for k in ids}
label=sys.argv[1]
current=ids[label]['sha256']
def write59(name,x):
    k,tag=name.rsplit('-',1)
    assert tag==label and x['pin']==current
    past=out(k+'-source','v68-build')
    assert set(past['rows'])==set(x['rows'])
    delta={i:[past['rows'][i],r] for i,r in x['rows'].items() if r!=past['rows'][i]}
    assert label not in ('V','B') or not delta
    result=dict(n=len(x['rows']),sha256=current,digest=digest(x['rows']),changed=delta)
    (w/'out'/('fin-'+name+'.json')).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(name,len(delta),list(delta)[:12],flush=True)
"""
setup+="""
old_trial=trial58
def trial58(k):
    body=old_trial(k)
    if k=='capacity':body['arms'][arm]['sha256']=current
    return body
"""
batch=setup+ordinal+'\n'+stress+'\nBOTH70\ndone\n'
subprocess.run(['bash','-euo','pipefail','-c',batch],check=True)
SENSITIVE
```
