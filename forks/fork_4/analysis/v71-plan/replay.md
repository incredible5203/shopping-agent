# v71 decision replay

Use Bash and isolated Python from the private ORO Git root, at the pinned v70 freeze with these study documents. Use a disposable working tree. Keep the historical tests and world inputs from [the build](../v70-build/replay.md) in place. The scripts use local simulated stores and model fixtures. No live requests are needed. Reproduction writes diagnostic candidates outside Git. Only the comparison builder uses temporary output directories inside the analysis directory.

## Regenerate

Start from an empty /tmp/oro-f4-v1/v71-study. This driver reads the named Python programs further down this page, runs the three independent fixtures, regenerates the candidates and repeats all behavioral comparisons. The timing samples can differ across machines. The final verifier below is read-only and uses the committed records without any scratch files. The verifier checks the current v70 file identities, so use the frozen checkout when reviewing this version later.

```bash
set -euo pipefail
mkdir -p forks/fork_4/analysis/v71-plan/out
python3 -IB - <<'REGENERATE71'
from pathlib import Path
import sys,re,subprocess
lab=Path('forks/fork_4/analysis/v71-plan')
w=Path('/tmp/oro-f4-v1/v71-study')
doc=(lab/'replay.md').read_text()
programs=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc,re.S|re.M))
def run(name,dest=None):
    if name in ('cross','helpers','cancel'):
        text=(lab/(name+'.md')).read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    else:text=programs[name]
    data=subprocess.check_output([sys.executable,'-IB','-'],input=text.encode())
    if dest is not None:(dest/(name+'.json')).write_bytes(data)
run('variants')
for k in ('cross','helpers','cancel'):run(k,lab/'out')
for k in ('post71','helper71','cancel71','joint71','joint71de','path71','path71de','check71','check71de','repeat71','more71','chain71'):
    run(k,w/'out')
REGENERATE71
```

## Financial comparisons

Run the following blocks after regeneration. Each reads pinned v68 and v70 recipes and checks complete ordered rows against the actual v70 records. These sets overlap. The ledger study explicitly includes the eight recognized repeats missed by the earlier short list.

```bash
python3 -IB - <<'FINANCIAL70'
from pathlib import Path
import re,subprocess
folder=Path('forks/fork_4/analysis')
p=folder/'v68-build/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(p)])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",p.read_text(),re.S)
assert len(s)==18 and "measure58 <<'EVENT68'" in s[11]
setup=(folder/'v70-build/replay.md').read_text().split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
adapter=r"""from pathlib import Path
w70=Path('/tmp/oro-f4-v1/v71-study')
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
        assert not changed,(k,list(changed))
        summary=dict(n=len(b),sha256=x['pin'],digest=hashlib.sha256(json.dumps(b,sort_keys=True).encode()).hexdigest(),changed=changed)
        print(k,len(changed),list(changed)[:9],flush=True)
    (w70/'out'/('fin-'+k+'.json')).write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
def tested68(k):return out(k,'v70-build')"""
batch=s[11]+'\n'+s[10][s[10].index("measure58 <<'FUNDS67'"):].split('\nFUNDS67')[0]+'\nFUNDS67'
batch=batch.replace("for label in ('source','distribution'):","for label in files:")
batch=re.sub(r"^(measure58 <<'.*?')$",lambda m:m.group(0)+'\n'+adapter,batch,flags=re.M)
assert batch.count('def write59(')==9
subprocess.run(['bash','-euo','pipefail','-c',setup+'\n'+batch],check=True)
FINANCIAL70
```

```bash
python3 -IB - <<'FINANCIAL70'
from pathlib import Path
import re,subprocess
folder=Path('forks/fork_4/analysis')
p=folder/'v68-build/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(p)])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",p.read_text(),re.S)
assert len(s)==18 and "measure58 <<'EVENT68'" in s[11]
setup=(folder/'v70-build/replay.md').read_text().split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
adapter=r"""from pathlib import Path
w70=Path('/tmp/oro-f4-v1/v71-study')
ids70=json.loads((w70/'out/variants.json').read_bytes())
ids70={**json.loads((w70/'out/variants-D.json').read_bytes()),**json.loads((w70/'out/variants-E.json').read_bytes())}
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
        assert not changed,(k,list(changed))
        summary=dict(n=len(b),sha256=x['pin'],digest=hashlib.sha256(json.dumps(b,sort_keys=True).encode()).hexdigest(),changed=changed)
        print(k,len(changed),list(changed)[:9],flush=True)
    (w70/'out'/('fin-'+k+('-de' if k=='grammar' else '')+'.json')).write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
def tested68(k):return out(k,'v70-build')"""
batch=s[11]+'\n'+s[10][s[10].index("measure58 <<'FUNDS67'"):].split('\nFUNDS67')[0]+'\nFUNDS67'
batch=batch.replace("for label in ('source','distribution'):","for label in files:")
batch=re.sub(r"^(measure58 <<'.*?')$",lambda m:m.group(0)+'\n'+adapter,batch,flags=re.M)
assert batch.count('def write59(')==9
subprocess.run(['bash','-euo','pipefail','-c',setup+'\n'+batch],check=True)
FINANCIAL70
```

```bash
python3 -IB - <<'FINANCIAL70'
from pathlib import Path
import re,subprocess
folder=Path('forks/fork_4/analysis')
p=folder/'v68-build/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(p)])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",p.read_text(),re.S)
assert len(s)==18 and "measure58 <<'EVENT68'" in s[11]
setup=(folder/'v70-build/replay.md').read_text().split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
adapter=r"""from pathlib import Path
w70=Path('/tmp/oro-f4-v1/v71-study')
ids70=json.loads((w70/'out/variants.json').read_bytes())
for tag in ("D","E"):ids70.update(json.loads((w70/("out/variants-"+tag+".json")).read_bytes()))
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
        assert not changed,(k,list(changed))
        summary=dict(n=len(b),sha256=x['pin'],digest=hashlib.sha256(json.dumps(b,sort_keys=True).encode()).hexdigest(),changed=changed)
        print(k,len(changed),list(changed)[:9],flush=True)
    (w70/'out'/('fin-'+k+'.json')).write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
def tested68(k):return out(k,'v70-build')"""
p=folder/'v67-plan/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','b50d3ef861a23cb96eeb3330a4309247cea18fd6:'+str(p)])
batch=p.read_text().split("measure58 <<'LEDGER67'\n",1)[1].split('\nLEDGER67')[0]
batch="measure58 <<'LEDGER67'\n"+adapter+'\n'+batch+'\nLEDGER67'
subprocess.run(['bash','-euo','pipefail','-c',setup+'\n'+batch],check=True)
FINANCIAL70
```

```bash
python3 -IB - <<'SENSITIVE'
import re,subprocess
from pathlib import Path
p=Path('forks/fork_4/analysis/v70-build/replay.md')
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
for label in V A B AB C AC BC ABC;do
measure58 "$label" STRESS <<'BOTH70'
from pathlib import Path
w=Path('/tmp/oro-f4-v1/v71-study')
ids=json.loads((w/'out/variants.json').read_bytes())



files={k:w/('case-'+k+'.py')for k in ids}
label=sys.argv[1]
current=ids[label]['sha256']
def write59(name,x):
    k,tag=name.rsplit('-',1)
    assert tag==label and x['pin']==current
    past=out(k+'-source','v70-build')
    assert set(past['rows'])==set(x['rows'])
    delta={i:[past['rows'][i],r] for i,r in x['rows'].items() if r!=past['rows'][i]}
    assert not delta,(name,list(delta))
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

```bash
python3 -IB - <<'SENSITIVE'
import re,subprocess
from pathlib import Path
p=Path('forks/fork_4/analysis/v70-build/replay.md')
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
for label in D AD BD ABD E AE BE ABE;do
measure58 "$label" STRESS <<'BOTH70'
from pathlib import Path
w=Path('/tmp/oro-f4-v1/v71-study')
ids=json.loads((w/'out/variants.json').read_bytes())



ids={**json.loads((w/'out/variants-D.json').read_bytes()),**json.loads((w/'out/variants-E.json').read_bytes())}
files={k:w/('case-'+k+'.py')for k in ids}
label=sys.argv[1]
current=ids[label]['sha256']
def write59(name,x):
    k,tag=name.rsplit('-',1)
    assert tag==label and x['pin']==current
    past=out(k+'-source','v70-build')
    assert set(past['rows'])==set(x['rows'])
    delta={i:[past['rows'][i],r] for i,r in x['rows'].items() if r!=past['rows'][i]}
    assert not delta,(name,list(delta))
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

## Static comparisons

The local inventory uses the established peer cache. The shared builder compares the saved candidate files in separate batches against the public and other-line sources visible at the time. It checks every reused input within a batch. An updated inventory can produce different counts and digests.

```bash
set -euo pipefail
for k in ABC AB A B; do
    python3 -IB forks/fork_4/analysis/v1-build/originality.py "/tmp/oro-f4-v1/v71-study/case-$k.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "/tmp/oro-f4-v1/v71-study/out/origin-$k.json"
done
for k in ABD ABE; do
    python3 -IB forks/fork_4/analysis/v1-build/originality.py "/tmp/oro-f4-v1/v71-study/case-$k.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "/tmp/oro-f4-v1/v71-study/out/origin-$k.json"
done
```

```bash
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
pin='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc'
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
        digest=hashlib.sha256(buf).digest()
        with Path(f.name+'.record').open('w') as log:
            log.write(json.dumps([str(path),before.hex(),digest.hex()]))
        return before,Path(f.name),digest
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
with tempfile.TemporaryDirectory(dir=Path('/tmp/oro-f4-v1/v71-study')) as cache,Pool(max_workers=4) as pool:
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
        src=Path('/tmp/oro-f4-v1/v71-study')/('case-'+arm+'.py')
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
            (Path('/tmp/oro-f4-v1/v71-study/out')/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)


for batch in 'ABC AB' 'ABD ABE';do
    python3 -IB -c "$program" < <(for t in $batch;do echo "$t $(sha256sum "/tmp/oro-f4-v1/v71-study/case-$t.py"|cut -d' ' -f1)";done;echo done)
done
```

## Copy reports

After all jobs pass, copy the diagnostic reports. Regeneration after a new run may require a new timing and peer inventory manifest. Preserve the committed version for comparison.

```bash
cp /tmp/oro-f4-v1/v71-study/out/*.json forks/fork_4/analysis/v71-plan/out/
```

## Verification

Run without options for a saved study. Only when generating a new study, add --write after the lone dash and repeat without it.

```bash
python3 -IB - <<'VERIFY71'
from pathlib import Path
import ast,sys,hashlib,subprocess,re,json,statistics
root=Path('forks/fork_4')
lab=root/'analysis/v71-plan'
prior=root/'analysis/v70-build'
rev='beef88b809f98a2b539b09f19588ffbed0500750'
pin='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc'
dist='f7e0fa09e30d2ee9ab149a952c078dcaa1126fb9'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(k,d=lab):return json.loads((d/'out'/(k+'.json')).read_bytes())
def digest(o):return sha(json.dumps(o,sort_keys=True).encode())
def original(path,commit=rev):
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show',commit+':'+str(path)])
    return b
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
base=original(root/'agent_v70.py')
assert sha(base)==pin and base==original(root/'agent.py')==original(root/'dist/agent.py')
version=json.loads(original(root/'agent_v70.json'))
assert version['version']==70 and not version['paid_evaluations'] and not version['submissions']
archive=json.loads(original(root/'dist/gate-v70.json'))
assert archive['ok'] and archive['artifact_sha256']==pin and archive['compared']>=514
subprocess.run(['git','diff','--exit-code',dist,version['build_commit'],'--',str(root)],check=True)
manifest=original(prior/'out/verified.json',dist)
verified=json.loads(manifest)
assert verified['identity']==version['artifact']==dict(bytes=len(base),sha256=pin)
assert verified['release']=='hold' and len(verified['evidence'])==262
for name,h in verified['evidence'].items():assert sha((prior/'out'/name).read_bytes())==h,name
for name,h in verified['recipes'].items():assert sha((prior/name).read_bytes())==h,name
post=get('post71')
assert post['frozen']==rev and post['identity']==verified['identity']
for name in ('pay','edits','misses'):assert post['checks'][name]==verified['evidence'][name+'-fresh.json']
receipts={'cross':('df7e45eac6730e06668f19322e255700f6d0a9b886d567751dcceb8ec4c490af','ffe693c9f98b2844ca81ff5dc70c904a9aac2ab59d597019965234c933fe4254'),
'helpers':('17c0ccececdcc44ed82d537bbfec6be3784cce344212fb14879f7f6865891698','c2386a0717da40ef6db6fd921061cbb7f999184c7219d3a306c302866ae58ea2'),
'cancel':('779dbd1d5d73137c8a7fd5b163d46b45642e16651f5b9e65180d569df69757f4','9e572e9dd819c0a1f9f014a9898110fccc35b073d804b9ef321a8ddb16c2381e')}
for name,(doc,value) in receipts.items():
    assert sha((lab/(name+'.md')).read_bytes())==doc
    assert sha((lab/'out'/(name+'.json')).read_bytes())==post['checks'][name]==value
recipe=(lab/'replay.md').read_bytes()
variants=recipe.decode().split('### variants\n\n\x60\x60\x60python\n',1)[1].split('work=Path(',1)[0]
ctx={}
exec(variants,ctx)
pins={k:v for t in ('','-D','-E') for k,v in get('variants'+t).items()}
assert set(pins)=={'V','A','B','AB'}|{x+y for x in ('','A','B','AB')for y in 'CDE'}
assert pins['V']==version['artifact']
assert pins['ABE']==dict(bytes=899883,sha256='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12')
helpers=get('helper71')
original_helpers=get('helpers')
assert helpers['counts']==dict(purchase=109,selection=94)
assert all(helpers[k]==original_helpers[k]for k in helpers if k!='arms')
assert {k:v['count']for k,v in helpers['negative'].items()}=={'cheap-first':50,'last-tie':48,'late-count':55,'late-refusal':40,'observe-finished':7}
assert set(helpers['unchanged'])==set('CartFill.carry_plan Ending.finish Ending.rescue_checkout HrCore.hr_carry_books HvRepick.hr_recheckout HvRepick.hv_repick HxDeclineNote.hx_decline_note HxTwin.hr_sold_swap Loom.swap_checkout'.split())
for arm,identity in pins.items():
    b=ctx['build'](arm)
    assert identity==dict(bytes=len(b),sha256=sha(b))
    h=helpers['arms'][arm]
    assert h['sha']==identity['sha256'] and h['size']==len(b)
    assert h['trials']==helpers['arms']['V']['trials']
    assert len(h['inlined'])==2*('A'in arm)+4*('B'in arm)
    assert h['ast_sha']==helpers['arms'][h['family']]['ast_sha']
    if arm in original_helpers['arms']:assert h==original_helpers['arms'][arm]
    assert (len(b)<900000)==(arm in ('V','A','B','AB','ABC','ABD','ABE'))
    if arm!='V' and len(b)<900000:
        g=get('origin-'+arm)
        assert g['static_checks_pass'] and g['sha256']==sha(b) and g['bytes']==len(b)
        assert g['team']['comparisons']>=200 and g['team']['distinct_peer_hashes']>=187 and not g['team']['unique_unexplained_matches']
scans={}
for arm in ('AB','ABC','ABD','ABE'):
    g=get('scan-'+arm)
    assert g['ok'] and g['agent_main'] and not g['security_faults'] and g['similarity_ok']
    assert g['artifact_sha256']==pins[arm]['sha256'] and g['artifact_bytes']==pins[arm]['bytes']
    assert g['arm']==arm and g['disposable'] and g['compared']>=514
    scans[arm]=g['compared']
def merge(a,b):
    x,y=get(a),get(b)
    assert x['V']==y['V'] and set(x)&set(y)=={'V'} and set(x)|set(y)==set(pins)
    return x|y
cross=get('cross')
for a,stats in cross['stats'].items():
    key='V' if a=='v70' else a
    assert cross['pins'][a]==pins[key]['sha256']
    assert stats['fulfilled']==10 and stats['models']==386 and stats['bytes']==pins[key]['bytes']
    assert (stats['unsupported'],stats['wrong_step'])=={'v70':(7,10),'AB':(7,10),'ABC':(5,10),'ABD':(5,6),'ABE':(5,3)}[a]
chain=get('chain71')
assert len(chain['samples_ns'])==12
for k in ('cpu','wall'):
    t=statistics.median((v['ABE'][k]-v['V'][k])/6000000 for v in chain['samples_ns'])
    assert chain['delta_ms'][k]==t and t<20
better={}
for a,delta in cross['changes_from_v70'].items():
    orig=cross['v70']
    changes={k:[orig[k]['path'],x['path']]for k,x in delta.items()}
    new=[k for k,(b,c) in changes.items()if c.endswith('P!')and not b.endswith('P!')]
    assert len(new)==(4 if a=='ABC' else 0)
    better[a]=dict(worse=sorted(new),changed=changes)
    for k,row in delta.items():
        assert not orig[k]['financial']['fulfilled'] and row['proposed']==orig[k]['proposed'] and row['models']==orig[k]['models']
        if a=='ABE':
            assert row['sent']==orig[k]['sent'][:-1] and row['incoming']==orig[k]['incoming'][:-1]
            assert 'payment recorded' in row['blocked'] and not row['finished']
assert len(better['ABE']['changed'])==9
old=get('pay-fresh',prior)['arms']
checkout=merge('check71','check71de')
follow=merge('path71','path71de')
public=merge('joint71','joint71de')
assert checkout['V']['digest']=='0cdad31799b6fa664a08e0689eeb3d0be97fc5022da42873fe3a530a495cc8e5'
assert public['V']['payment']['store']==144 and public['V']['basket']['store']==135
for arm,identity in pins.items():
    record=chain['arms'][arm]
    assert record['pin']==identity and record['n']==31
    family='AB'+arm[-1] if arm[-1] in 'CDE' else 'AB'
    assert record['family']==family and record['digest']==digest(cross['v70']|cross['changes_from_v70'][family])
    assert public[arm]==public['V']
    assert checkout[arm]==dict(checkout['V'],pin=identity) and not checkout[arm]['changed']
    result=follow[arm]
    assert result['pin']==identity
    assert result['correction']==follow['V']['correction'] and result['correction']['fulfilled']==5 and result['correction']['unverified']==1
    key='src' if family=='AB' else 'tight'
    assert result['pay']=={k:v for k,v in old[key].items()if k not in ('pin','size')}
    f=result['followup']
    assert f['legal']==14 and f['model']==187 and f['n']==17
    assert f['changed']==([] if family=='AB' else ['repeat-edit/10/charged'])
    assert f==follow['V' if family=='AB' else 'C']['followup']
for arm,t in get('repeat71').items():
    assert t['pin']==pins[arm] and len(t['digests'])==1 and not t['changed'] and t['n']==90
    assert t['reference']==get('repeat71')['V']['reference']
families='event fields funds joint ledger-control metanotice newfunds ordinal-all ordinal-control ordinal-integer ordinal-stop prefix reported-anchor reported-control reported-reported warnings'.split()
financial={}
for n in families:
    x=get(n+'-source',prior)
    assert x==get(n+'-distribution',prior)
    h=digest(x['rows'])
    for arm,identity in pins.items():
        assert get('fin-'+n+'-'+arm)==dict(sha256=identity['sha256'],n=len(x['rows']),digest=h,changed={}), (n,arm)
    financial[n]=len(x['rows'])
assert sum(financial.values())==1608+112+104+216+192
for key in ('fin-grammar','fin-grammar-de'):
    grammar=get(key)
    assert grammar['n']==6912
    for a,h in grammar['sha256'].items():
        if a=='v67':continue
        assert h==pins[a]['sha256'] and grammar['facts'][a]==get('grammar',prior)['facts']['source']
more=get('more71')
assert more['pin']==pins['ABE']['sha256']
history=more['unchanged']['history']
assert history['verdicts']==dict(correct_order=331,correct_decline=88,false_decline=115,unfinished=6)
def clean(x):
    if isinstance(x,dict):return {k:clean(t) for k,t in x.items()if k not in ('pin','sha256','sha','bytes')}
    if isinstance(x,list):return list(map(clean,x))
    return x
for n in ('limits','catalog','edits'):
    o=get(n+'-physical',prior) if n!='edits' else get('edits-fresh',prior)['arms']
    assert digest(clean(o))==more['unchanged'][n]
cancel=get('cancel')
assert cancel['pin']==pin and [cancel['adverse'][a]['bought']for a in ('base','all','pairs','guarded')]==[0,19,5,0]
assert cancel['adverse']['guarded']==dict(n=40,changed=3,bought=0)
combo=get('cancel71')
for arm,row in combo.items():
    assert row['pin']==pins[arm]['sha256'] and row['n']==540 and len(row['changes'])==2
    assert all(v[:2]==['false_decline','correct_order'] for v in row['changes'].values())
    assert row['sizes']['guarded']['bytes']==pins[arm]['bytes']+560
assert combo['AB']['changes']==combo['ABE']['changes']
assert combo['AB']['sizes']['guarded']['bytes']==899830 and combo['ABE']['sizes']['guarded']['bytes']==900443
names={'helpers','cross','cancel','variants','variants-D','variants-E','fin-grammar','fin-grammar-de',
       'post71','chain71','repeat71','more71','helper71','cancel71','check71','check71de','path71','path71de','joint71','joint71de'}
names.update('fin-'+n+'-'+arm for arm in pins for n in families)
names.update('origin-'+a for a in ('A','B','AB','ABC','ABD','ABE'))
names.update('scan-'+a for a in scans)
evidence={p.name:sha(p.read_bytes())for p in (lab/'out').glob('*.json') if p.stem!='verified'}
assert {p+'.json'for p in names}==set(evidence),sorted({p+'.json'for p in names}^set(evidence))
summary=dict(freeze=rev,source=verified['source'],distribution=dist,frozen=version['artifact'],manifest=sha(manifest),recipe=sha(recipe),variants=pins,
             selected='ABE',candidate=pins['ABE'],usable=899999-pins['ABE']['bytes'],release='hold',paid=False,submitted=False,comparisons=scans,
             financial=financial,records_per_arm=sum(financial.values()),cross=cross['stats'],effects=better,cancel=cancel['adverse'],delta_ms=chain['delta_ms'],evidence=evidence)
if sys.argv[1:]==['--write']:(lab/'out/verified.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
assert get('verified')==summary
print(summary['selected'],summary['candidate'],len(evidence),sum(financial.values()))
VERIFY71
```

## Programs

The sole production candidate is reconstructed by build('ABE') below. All other combinations are counterfactuals. The post-freeze probe verifies original archive bytes. The independent helper checks reverse substitutions and ordered observations, including the two different refusal paths. A dynamic fixture that extracts only named methods must also import both helpers. The additional replay changes that selector only. It retains all graders and the old evidence. The repeat study was added after one transient BD comparison failed on 9/ack-then-ok. That first run logged the key only.

### variants

```python
from pathlib import Path
import ast,sys,json,hashlib,textwrap
root=Path('forks/fork_4')
pin='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc'
def sha(data):return hashlib.sha256(data).hexdigest()
raw=(root/'agent_v70.py').read_bytes()
assert __debug__ and sha(raw)==pin and len(raw)==899829
def one(s,target,r):
    assert s.count(target)==1,target
    return s.replace(target,r)
def build(arm):
    s=raw.decode()
    if 'A' in arm:
        start=s.index('      best=None\n      for ident in self.named_ids(number):')
        end=s.index('      if best is None:',start)
        body=s[start:end]
        helper='def _effort_pick(self,number,picks,avoid,capped,each):\n'+textwrap.indent(textwrap.dedent(body),'  ')+'  return best\n'
        token='best=_effort_pick(self,number,picks,avoid,capped,each)\n'
        s=one(s,body,'      '+token)
        s=one(s,textwrap.indent(body,'  '),'        '+token)
        s=one(s,'class HvBestEffort:',helper+'class HvBestEffort:')
    if 'B' in arm:
        body="""    self.buys+=1
    seen=reply.get('observation')
    if not reply.get('finished'):
      self.refused_at=self.step
      self.observe(buy,seen)
"""
        assert s.count(body)==5
        chunks=s.split(body)
        for i in [1,2,4,5]:assert not chunks[i].startswith('      ')
        assert chunks[3].startswith('      return done+')
        helper='def _purchase_seen(self,buy,reply):\n'+textwrap.indent(textwrap.dedent(body),'  ')+'  return seen\n'
        s=chunks[0]+''.join((body if i==3 else '    seen=_purchase_seen(self,buy,reply)\n')+chunks[i] for i in range(1,6))
        s=one(s,'class HvBestEffort:',helper+'class HvBestEffort:')
    if arm[-1] in 'CDE':
        anchor='      data=self.env.call(name,args)'
        s=one(s,anchor,anchor+"""
      if (name==edit and count==self.step-1==len(self.step_rows)==getattr(self,'paid_at',-1) and data
      and (self.direct_result(data) or self.wire_reply(data)) and self.env.count==data['step']==self.step
      and (o:=data['observation'])==self.cart_view==dict(ok=True,cart=[args],currency=self.money,total=self.payable)
      and o['ok'] is True and args.get('qty')==1 and type(args['qty']) is type(o['cart'][0]['qty']) is int
      and type(o['total']) is type(self.cart_view['total']) in(int,float)):self.paid_at=self.step""")
    if arm[-1] in 'DE':
        s=one(s,"==getattr(self,'paid_at',-1) and data","in (getattr(self,'paid_at',-1),getattr(self,'paid_echo',-1)) and data")
        s=one(s,":self.paid_at=self.step\n      if (data and len(self.tools)",":self.paid_echo=self.step\n      if (data and len(self.tools)")
        s=one(s,"if name==buy and order and getattr(self,'paid_at',None)==self.step:","if name==buy and order and self.step in (getattr(self,'paid_at',None),getattr(self,'paid_echo',None)):")
    if arm.endswith('E'):
        s=one(s,"if name==buy and order and self.step in (getattr(self,'paid_at',None),getattr(self,'paid_echo',None)):","if name==buy and order and (paid:=getattr(self,'paid_at',None)) and paid<=self.step<=getattr(self,'paid_echo',paid):")
    return s.encode()
work=Path('/tmp/oro-f4-v1/v71-study')
def generate():
    (work/'out').mkdir(parents=True,exist_ok=True)
    for suffix in ('','-D','-E'):
        arms=['V','A','B','AB','C','AC','BC','ABC'] if not suffix else [k+suffix[1] for k in ('','A','B','AB')]
        data={}
        for arm in arms:
            b=build(arm)
            data[arm]=dict(bytes=len(b),sha256=sha(b))
            (work/('case-'+arm+'.py')).write_bytes(b)
        (work/'out'/('variants'+suffix+'.json')).write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':generate()
```

### post71

```python
from pathlib import Path
import json,sys,subprocess,hashlib
root=Path('forks/fork_4')
lab=root/'analysis/v70-build'
nextlab=root/'analysis/v71-plan'
rev='beef88b809f98a2b539b09f19588ffbed0500750'
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(p):
    data=p.read_bytes()
    assert data==subprocess.check_output(['git','show',rev+':'+str(p)])
    return data
identity=json.loads(pinned(root/'agent_v70.json'))['artifact']
for p in ('agent_v70.py','dist/agent.py','agent.py'):
    content=pinned(root/p)
    assert identity==dict(bytes=len(content),sha256=sha(content))
evidence=json.loads(pinned(lab/'out/verified.json'))['evidence']
checks={}
for name in ('pay','edits','misses','cross','helpers','cancel'):
    if name in ('pay','edits','misses'):
        doc=pinned(lab/(name+'.md'))
        key=name+'-fresh.json'
        expected=evidence[key]
    else:
        doc=(nextlab/(name+'.md')).read_bytes()
        expected=sha((nextlab/('out/'+name+'.json')).read_bytes())
    script=doc.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    if name=='pay':script=script.replace("else 'agent.py')","else 'agent_v70.py')")
    elif name in ('edits','misses','cancel'):
        script=script.replace("root/'agent.py'","root/'agent_v70.py'")
    raw=subprocess.check_output([sys.executable,'-IB','-'],input=script.encode())
    assert sha(raw)==expected,(name,sha(raw),expected)
    checks[name]=expected
    print(name,expected,file=sys.stderr,flush=True)
print(json.dumps(dict(frozen=rev,identity=identity,checks=checks),sort_keys=True,indent=2))
```

### helper71

```python
from pathlib import Path
import json,sys,hashlib
file=Path('forks/fork_4/analysis/v71-plan/helpers.md')
raw=file.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='17c0ccececdcc44ed82d537bbfec6be3784cce344212fb14879f7f6865891698'
work=Path('/tmp/oro-f4-v1/v71-study')
s=raw.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
s=s.replace('for tag in pin:',"""for letter in ('D','E'):
    ids=json.loads((work/('out/variants-'+letter+'.json')).read_bytes())
    for pair in ('','A','B','AB'):
        tag=pair+letter
        pin[tag]=ids[tag]['sha256']
for tag in pin:""").replace("family='C' if 'C' in tag else 'V'","family=tag[-1] if tag[-1] in 'CDE' else 'V'").replace("if tag=='C':","if tag in ('C','D','E'):").replace("    b=build(tag)","    b=build(tag) if tag in ('V','A','B','AB','C','AC','BC','ABC') else (work/('case-'+tag+'.py')).read_bytes()\n    assert sha(b)==pin[tag]")
sys.argv=['-',str(work)]
exec(s)
```

### cancel71

```python
from pathlib import Path
import sys,hashlib,subprocess,json
study=Path('forks/fork_4/analysis/v71-plan')
w=Path('/tmp/oro-f4-v1/v71-study')
md=(study/'cancel.md').read_bytes()
assert hashlib.sha256(md).hexdigest()=='779dbd1d5d73137c8a7fd5b163d46b45642e16651f5b9e65180d569df69757f4'
s=md.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
before=json.loads((study/'out/cancel.json').read_bytes())
s=s.replace("ids=sorted(",'''src=check(Path(sys.argv[1]),sys.argv[2]).decode()
ids=sorted(''')
s=s.replace("print(json.dumps(report,",'''if True:
    a=build(arms['guarded'])
    changes={}
    for k,x in sorted(integrated.items()):
        y=replay(a,cases[k],copy.deepcopy(trials[k]['actions']),debug=True)
        y['trace']=[]
        if x!=y:changes[k]=[x['verdict'],y['verdict'],[v['name']for v in y['wire']]]
    report['changes']=changes
print(json.dumps(report,''')
out={}
for arm,p in [('AB','variants'),('ABE','variants-E')]:
    pin=json.loads((w/('out/'+p+'.json')).read_bytes())[arm]['sha256']
    r=json.loads(subprocess.check_output([sys.executable,'-IB','-',str(w/('case-'+arm+'.py')),pin],input=s.encode()))
    assert all(r[k]==before[k]for k in ('positives','contrasts','adverse','baseline_exceptions','synthetic'))
    assert len(r['changes'])==2 and all(v[:2]==['false_decline','correct_order'] for v in r['changes'].values()),r['changes']
    out[arm]=dict(pin=pin,sizes=r['sizes'],changes=r['changes'],n=540)
    print(arm,r['changes'],file=sys.stderr,flush=True)
print(json.dumps(out,sort_keys=True,indent=2))
```

### joint71

```python
from pathlib import Path
import json,re,hashlib,sys,types
F=Path('forks/fork_4')
work=Path('/tmp/oro-f4-v1/v71-study')
def digest_object(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
pins=json.loads((work/'out/variants.json').read_bytes())
bp=F/'analysis/v69-build'
doc=(bp/'payment.md').read_bytes()
assert hashlib.sha256(doc).hexdigest()=='6a1c0f67e9644d1eb4d1b951261d8d1ae07e9fbd24990f88e629ece38977029b'
src=doc.decode().split("<<'PY'\n",1)[1].split('def report(public,baskets):',1)[0]
src=src.replace("else 'agent.py')","else 'agent_v69.py')")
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

expected=json.loads((F/'analysis/v70-plan/out/combined-I.json').read_bytes())
for arm,rows in results.items():
    assert digest(rows)==expected['extra']['IB']['digest']
    assert json.loads(json.dumps(summary[arm]))==expected['controls']['IB']
    summary[arm]={k:{nm:t for nm,t in score.items() if nm!='changes'}for k,score in summary[arm].items()}
    summary[arm]['extra']=dict(n=len(rows),digest=digest(rows))
print(json.dumps(summary,sort_keys=True,indent=2))
```

### joint71de

```python
from pathlib import Path
import json,re,hashlib,sys,types
F=Path('forks/fork_4')
work=Path('/tmp/oro-f4-v1/v71-study')
def digest_object(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
pins=json.loads((work/'out/variants.json').read_bytes())
pins={'V':pins['V'],**json.loads((work/'out/variants-D.json').read_bytes()),**json.loads((work/'out/variants-E.json').read_bytes())}
bp=F/'analysis/v69-build'
doc=(bp/'payment.md').read_bytes()
assert hashlib.sha256(doc).hexdigest()=='6a1c0f67e9644d1eb4d1b951261d8d1ae07e9fbd24990f88e629ece38977029b'
src=doc.decode().split("<<'PY'\n",1)[1].split('def report(public,baskets):',1)[0]
src=src.replace("else 'agent.py')","else 'agent_v69.py')")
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

expected=json.loads((F/'analysis/v70-plan/out/combined-I.json').read_bytes())
for arm,rows in results.items():
    assert digest(rows)==expected['extra']['IB']['digest']
    assert json.loads(json.dumps(summary[arm]))==expected['controls']['IB']
    summary[arm]={k:{nm:t for nm,t in score.items() if nm!='changes'}for k,score in summary[arm].items()}
    summary[arm]['extra']=dict(n=len(rows),digest=digest(rows))
print(json.dumps(summary,sort_keys=True,indent=2))
```

### path71

```python
from pathlib import Path
import json,sys,types,hashlib
lab=Path('forks/fork_4/analysis')
w=Path('/tmp/oro-f4-v1/v71-study')
def read(p):return json.loads(p.read_bytes())
def code(p):
    return p.read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
ids=read(w/'out/variants.json')
d=lab/'v70-plan'
f=d/'followup.md'
sys.argv=['-',str(f)]
def expected(k):return read(d/'out'/(k+'.json'))['IB']
def fresh(arm):
    path=w/('case-'+arm+'.py')
    data=path.read_bytes()
    assert dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())==ids[arm]
    m=types.ModuleType('candidate_'+arm)
    m.__file__=str(path)
    exec(compile(data,str(path),'exec'),vars(m))
    m.size,m.pin=len(data),ids[arm]['sha256']
    return m
report={}
exec(code(lab/'v70-build/pay.md').split('\nruns={}\n',1)[0])
for arm in ids:
    a=fresh(arm)
    rows={k:episode(a,k)for k in cases}
    prior=read(lab/'v70-build/out/pay-fresh.json')['arms']['tight' if 'C' in arm else 'src']
    assert digest(rows)==prior['sha256']
    report[arm]=dict(pin=ids[arm],pay={k:r for k,r in prior.items()if k not in ('pin','size')})
    print('pay',arm,file=sys.stderr,flush=True)
exec(code(f).split('reports={}')[0])
reports={}
for arm in ['V']+sorted(set(ids)-{'V'}):
    a=fresh(arm)
    rows=reports[arm]={}
    for policy,k,n in plans:
        proposed=[]
        row=episode(a,k,n)
        row['proposals']=proposed
        rows[f'{policy}/{n}/{k}']=row
    changed=[i for i in rows if rows[i]!=reports['V'][i]]
    assert changed==(['repeat-edit/10/charged'] if 'C' in arm else []),(arm,changed)
    if not changed:assert digest(rows)==expected('followup')['transcript_sha256']
    for i in changed:
        x,y=reports['V'][i],rows[i]
        assert x['path']=='BQPBP' and y['path']=='BQPB' and x['actions'][:-1]==y['actions']
        assert 'payment recorded' in y['blocks'] and not y['finished'] and x['model']==y['model'] and x['proposals']==y['proposals']
    report[arm]['followup']=dict(n=len(rows),digest=digest(rows),finished=sum(r['finished']for r in rows.values()),
        legal=sum(r['finished']and r['path'].endswith('X') for r in rows.values()),
        store=sum(len(r['actions'])for r in rows.values()),model=sum(len(r['model'])for r in rows.values()),
        changed=changed,paths={k:r['path'] for k,r in rows.items()})
    print('followup',arm,file=sys.stderr,flush=True)
script=code(d/'correction.md')
exec(script.split('result={}')[0])
result={}
for arm in ids:
    a=fresh(arm)
    rows=result[arm]={}
    for policy in (*notices,'fresh'):
        proposed,visible=[],[]
        ledger=dict(net_chf=0,fulfilled=0,unverified_attempt=False)
        row=episode(a,'charged',10)
        row.update(proposed=proposed,visible=visible,ledger=ledger)
        rows[policy]=row
    assert digest(rows)==expected('correction')['transcript_sha256']
    report[arm]['correction']=dict(n=len(rows),digest=digest(rows),fulfilled=sum(x['ledger']['fulfilled'] for x in rows.values()),unverified=sum(x['ledger']['unverified_attempt'] for x in rows.values()))
    print('correction',arm,file=sys.stderr,flush=True)
print(json.dumps(report,indent=2,sort_keys=True))
```

### path71de

```python
from pathlib import Path
import json,sys,types,hashlib
lab=Path('forks/fork_4/analysis')
w=Path('/tmp/oro-f4-v1/v71-study')
def read(p):return json.loads(p.read_bytes())
def code(p):
    return p.read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
ids=read(w/'out/variants.json')
ids={'V':ids['V'],**read(w/'out/variants-D.json'),**read(w/'out/variants-E.json')}
d=lab/'v70-plan'
f=d/'followup.md'
sys.argv=['-',str(f)]
def expected(k):return read(d/'out'/(k+'.json'))['IB']
def fresh(arm):
    path=w/('case-'+arm+'.py')
    data=path.read_bytes()
    assert dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())==ids[arm]
    m=types.ModuleType('candidate_'+arm)
    m.__file__=str(path)
    exec(compile(data,str(path),'exec'),vars(m))
    m.size,m.pin=len(data),ids[arm]['sha256']
    return m
report={}
exec(code(lab/'v70-build/pay.md').split('\nruns={}\n',1)[0])
for arm in ids:
    a=fresh(arm)
    rows={k:episode(a,k)for k in cases}
    prior=read(lab/'v70-build/out/pay-fresh.json')['arms']['tight' if arm.endswith(('D','E')) else 'src']
    assert digest(rows)==prior['sha256']
    report[arm]=dict(pin=ids[arm],pay={k:r for k,r in prior.items()if k not in ('pin','size')})
    print('pay',arm,file=sys.stderr,flush=True)
exec(code(f).split('reports={}')[0])
reports={}
for arm in ['V']+sorted(set(ids)-{'V'}):
    a=fresh(arm)
    rows=reports[arm]={}
    for policy,k,n in plans:
        proposed=[]
        row=episode(a,k,n)
        row['proposals']=proposed
        rows[f'{policy}/{n}/{k}']=row
    changed=[i for i in rows if rows[i]!=reports['V'][i]]
    assert changed==(['repeat-edit/10/charged'] if arm.endswith(('D','E')) else []),(arm,changed)
    if not changed:assert digest(rows)==expected('followup')['transcript_sha256']
    for i in changed:
        x,y=reports['V'][i],rows[i]
        assert x['path']=='BQPBP' and y['path']=='BQPB' and x['actions'][:-1]==y['actions']
        assert 'payment recorded' in y['blocks'] and not y['finished'] and x['model']==y['model'] and x['proposals']==y['proposals']
    report[arm]['followup']=dict(n=len(rows),digest=digest(rows),finished=sum(r['finished']for r in rows.values()),
        legal=sum(r['finished']and r['path'].endswith('X') for r in rows.values()),
        store=sum(len(r['actions'])for r in rows.values()),model=sum(len(r['model'])for r in rows.values()),
        changed=changed,paths={k:r['path'] for k,r in rows.items()})
    print('followup',arm,file=sys.stderr,flush=True)
script=code(d/'correction.md')
exec(script.split('result={}')[0])
result={}
for arm in ids:
    a=fresh(arm)
    rows=result[arm]={}
    for policy in (*notices,'fresh'):
        proposed,visible=[],[]
        ledger=dict(net_chf=0,fulfilled=0,unverified_attempt=False)
        row=episode(a,'charged',10)
        row.update(proposed=proposed,visible=visible,ledger=ledger)
        rows[policy]=row
    assert digest(rows)==expected('correction')['transcript_sha256']
    report[arm]['correction']=dict(n=len(rows),digest=digest(rows),fulfilled=sum(x['ledger']['fulfilled'] for x in rows.values()),unverified=sum(x['ledger']['unverified_attempt'] for x in rows.values()))
    print('correction',arm,file=sys.stderr,flush=True)
print(json.dumps(report,indent=2,sort_keys=True))
```

### check71

```python
from pathlib import Path
import hashlib,sys,json
def sum_sha(data):return hashlib.sha256(data).hexdigest()
template=Path('forks/fork_4/analysis/v68-build/posthash.md')
assert sum_sha(template.read_bytes())=='0b5e6d2c01506aa8f491f56e6aaab47f219c015c7f598e68b7aa6c9791ea5043'
exec(template.read_text().split("<<'PY'\n",1)[1].split('ref=panel(',1)[0])
work=Path('/tmp/oro-f4-v1/v71-study')
pins=json.loads((work/'out/variants.json').read_bytes())
results={}
for arm in ['V']+sorted(set(pins)-{'V'}):
    path=work/('case-'+arm+'.py')
    rows=panel(path,pins[arm]['sha256'])
    if arm=='V':
        base=rows
        assert digest(base)=='0cdad31799b6fa664a08e0689eeb3d0be97fc5022da42873fe3a530a495cc8e5'
    changes={k:dict(before=base[k],after=r) for k,r in rows.items() if base[k]!=r}
    results[arm]=dict(pin=pins[arm],calls=sum(r['calls'] for r in rows.values()),digest=digest(rows),changed=changes,**grade(rows))
    print(arm,len(changes),list(changes),file=sys.stderr,flush=True)
assert not any(v['changed'] for v in results.values())
print(json.dumps(results,sort_keys=True,indent=2))
```

### check71de

```python
from pathlib import Path
import hashlib,sys,json
def sum_sha(data):return hashlib.sha256(data).hexdigest()
template=Path('forks/fork_4/analysis/v68-build/posthash.md')
assert sum_sha(template.read_bytes())=='0b5e6d2c01506aa8f491f56e6aaab47f219c015c7f598e68b7aa6c9791ea5043'
exec(template.read_text().split("<<'PY'\n",1)[1].split('ref=panel(',1)[0])
work=Path('/tmp/oro-f4-v1/v71-study')
pins=json.loads((work/'out/variants.json').read_bytes())
pins={'V':pins['V'],**json.loads((work/'out/variants-D.json').read_bytes()),**json.loads((work/'out/variants-E.json').read_bytes())}
results={}
for arm in ['V']+sorted(set(pins)-{'V'}):
    path=work/('case-'+arm+'.py')
    rows=panel(path,pins[arm]['sha256'])
    if arm=='V':
        base=rows
        assert digest(base)=='0cdad31799b6fa664a08e0689eeb3d0be97fc5022da42873fe3a530a495cc8e5'
    changes={k:dict(before=base[k],after=r) for k,r in rows.items() if base[k]!=r}
    results[arm]=dict(pin=pins[arm],calls=sum(r['calls'] for r in rows.values()),digest=digest(rows),changed=changes,**grade(rows))
    print(arm,len(changes),list(changes),file=sys.stderr,flush=True)
for arm,row in results.items():
    if row['changed']:print(arm,str(row['changed'])[:420],file=sys.stderr)
assert not any(v['changed'] for v in results.values())
print(json.dumps(results,sort_keys=True,indent=2))
```

### repeat71

```python
from pathlib import Path
import hashlib,sys,json
def sum_sha(data):return hashlib.sha256(data).hexdigest()
template=Path('forks/fork_4/analysis/v68-build/posthash.md')
assert sum_sha(template.read_bytes())=='0b5e6d2c01506aa8f491f56e6aaab47f219c015c7f598e68b7aa6c9791ea5043'
exec(template.read_text().split("<<'PY'\n",1)[1].split('ref=panel(',1)[0])
work=Path('/tmp/oro-f4-v1/v71-study')
pins=json.loads((work/'out/variants.json').read_bytes())
pins={'V':pins['V'],**json.loads((work/'out/variants-D.json').read_bytes()),**json.loads((work/'out/variants-E.json').read_bytes())}

from collections import Counter
out={}
sample=json.loads((work/'out/check71.json').read_bytes())['V']['digest']
for arm in ('V','BD','ABE'):
    path=work/('case-'+arm+'.py')
    rows=panel(path,pins[arm]['sha256'])
    assert digest(rows)==sample
    a=e.load(path)
    base=rows['9/ack-then-ok']
    repeats=[run(a,9,'ack-then-ok') for _ in range(90)]
    frequencies=Counter(digest(r)for r in repeats)
    out[arm]=dict(pin=pins[arm],reference=base,n=len(repeats),digests=frequencies,
        changed=[r for r in repeats if r!=base][:2])
    print(arm,frequencies,file=sys.stderr,flush=True)
print(json.dumps(out,sort_keys=True,indent=2))
```

### more71

```python
from pathlib import Path
import ast,sys,hashlib,subprocess,json
root=Path('forks/fork_4')
base=root/'analysis/v70-build'
prior=root/'analysis/v69-build'
work=Path('/tmp/oro-f4-v1/v71-study')
arm='ABE'
target=work/('case-'+arm+'.py')
pin='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
frozen='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc'
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(r):return sha(json.dumps(r,sort_keys=True).encode())
assert sha(target.read_bytes())==pin and sha((root/'agent.py').read_bytes())==frozen
def recipe(d,name):return (d/(name+'.md')).read_text().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
def run(s):return json.loads(subprocess.check_output([sys.executable,'-IB','-'],input=s.encode()))
def clean(x):
    if isinstance(x,dict):return {k:clean(v) for k,v in x.items()if k not in ('sha','sha256','bytes','pin')}
    if isinstance(x,list):return list(map(clean,x))
    return x
report={}
for k in ('limits','catalog'):
    s=recipe(prior,k).replace('0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2',pin).replace("agent_v69.py","unused_archive.py")
    s=s.replace("archive if archive.exists() else root/'agent.py'","root/'agent.py'").replace("['v68','v69','dist']","['v68','source','dist']").replace("builds['v69']","builds['source']")
    for p in ('agent.py','dist/agent.py'):s=s.replace("root/"+repr(p),'Path('+repr(str(target))+')')
    actual=run(s)
    assert pin in str(actual)
    assert clean(actual)==clean(json.loads((base/'out'/(k+'-physical.json')).read_bytes()))
    report[k]=digest(clean(actual))
    print(k,report[k],file=sys.stderr,flush=True)
s=recipe(base,'edits')
s=s.replace("s=parts['counter']",'''fixture=fixture.replace("node.name == '_fits_kind'","node.name in ('_fits_kind','_effort_pick','_purchase_seen')")
s=parts['counter']''')
s=s.replace("paths=[root/'agent_v69.py',root/'agent.py',root/'dist/agent.py']",f"paths=[root/'agent_v69.py',Path('{target}'),root/'dist/agent.py']")
s=s.replace('zip(paths,[v69,v70,v70])',f"zip(paths,[v69,'{pin}',v70])").replace("assert raw[1]==raw[2]","assert raw[1]!=raw[2]").replace("v70)==raw[1]","v70)==raw[2]")
actual=run(s)
prior=json.loads((base/'out/edits-fresh.json').read_bytes())
assert clean(prior['arms'])==clean(actual['arms']) and actual['sources'][1]==pin
report['edits']=digest(clean(actual['arms']))
print('edits',report['edits'],file=sys.stderr,flush=True)
s=recipe(base,'misses').split("r={'pin':PIN,'checked':{}}")[0]
s=s.replace("exec(compile(check(path,PIN)",f"exec(compile(check(path,'{pin}')")
s+=f"""
a=load(Path('{target}'))
records={{}}
for k,x in sorted(integrated.items()):
    y,o=trace(a,k)
    assert x==y,k
    records[k]=digest(y)
print(json.dumps(dict(digest=digest(records),verdicts=count(x['verdict'] for x in integrated.values()),n=len(records))))
"""
report['history']=run(s)
assert report['history']['n']==540
print(json.dumps(dict(pin=pin,unchanged=report),sort_keys=True,indent=2))
```

### chain71

```python
from pathlib import Path
import json,sys,hashlib,types
import time as timer,statistics
root71=Path('forks/fork_4/analysis/v71-plan')
w=Path('/tmp/oro-f4-v1/v71-study')
def read(p):return json.loads(p.read_bytes())
def digest71(v):return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
raw=(root71/'cross.md').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='df7e45eac6730e06668f19322e255700f6d0a9b886d567751dcceb8ec4c490af'
exec(raw.decode().split("<<'PY'\n",1)[1].split('out,stats={},{}')[0])
prior=read(root71/'out/cross.json')
ids={k:v for t in ('','-D','-E') for k,v in read(w/('out/variants'+t+'.json')).items()}
summary={}
def actual(arm):
    path=w/('case-'+arm+'.py')
    data=path.read_bytes()
    assert dict(bytes=len(data),sha256=sha(data))==ids[arm]
    m=types.ModuleType('candidate_'+arm)
    m.__file__=str(path)
    exec(compile(data,str(path),'exec'),vars(m))
    m.size,m.pin=len(data),sha(data)
    return m
def want(family):return prior['v70']|prior['changes_from_v70'].get(family,{})
for arm in ids:
    agent=actual(arm)
    family='AB'+arm[-1] if arm[-1] in 'CDE' else 'AB'
    records={k:episode(agent,k)for k in reversed(cases)}
    assert records==want(family),arm
    summary[arm]=dict(pin=ids[arm],family=family,n=len(records),digest=digest71(records))
    print(arm,family,file=sys.stderr,flush=True)
agents={k:actual(k) for k in ('V','ABE')}
samples=[]
for i in range(13):
    times={}
    for arm in (('ABE','V')if i%2 else ('V','ABE')):
        cpu,wall=timer.process_time_ns(),timer.monotonic_ns()
        rows={k:episode(agents[arm],k)for k in ('final1','echo1','exit3','fee','notice-old','chain3-step5')}
        times[arm]=dict(cpu=timer.process_time_ns()-cpu,wall=timer.monotonic_ns()-wall)
        assert all(want('ABE' if arm=='ABE' else 'AB')[k]==v for k,v in rows.items())
    if i:samples.append(times)
delta={k:statistics.median((t['ABE'][k]-t['V'][k])/6000000 for t in samples)for k in ('wall','cpu')}
print(json.dumps(dict(arms=summary,samples_ns=samples,delta_ms=delta),sort_keys=True,indent=2))
```
