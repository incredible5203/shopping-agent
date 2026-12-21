# Reproducing the v72 decision

Use isolated Python and Bash from the private ORO Git root, with the frozen v71 files at `920918267904d87d2b71314272e1bcb2b07a8bad` and this study alongside them. [Physical build inputs](../v71-build/replay.md) and the [pinned public test modules](wire.md) are needed to regenerate measurements. The public integration probe runs through an in-memory transport. The single dropped-response warning is intentional. No live shop, practice pack, paid model or external credential is needed.

## Regenerate

Use a disposable checkout and an empty /tmp/oro-f4-v1/v72-study. Run the Bash blocks in order. The first block reads the named Python programs below. It checks the three build challenges again after the freeze and regenerates the payment, language, structural and historical tests. Each simulated run starts from its own episode. The paired transcript comparison ends at a changed request. The fixture then produces a fresh response for the action it actually receives.

```bash
set -euo pipefail
mkdir -p forks/fork_4/analysis/v72-plan/out
python3 -IB - <<'REGENERATE72'
from pathlib import Path
import re,sys,subprocess,json
root=Path('forks/fork_4/analysis/v72-plan')
work=Path('/tmp/oro-f4-v1/v72-study')
scripts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(root/'replay.md').read_text(),re.M|re.S))
def run(src):return subprocess.check_output([sys.executable,'-IB','-'],input=src.encode())
run(scripts['variants'])
doc=(root/'wire.md').read_text()
wire=run(doc.split("<<'PY'\n",1)[1].split('\nPY\n',1)[0])
(work/'out/wire.json').write_bytes(wire)
for name in ["post72","structure72","worlds72","pay72","payProbe72","authority72","speaker72","newGrant72","path72","check72","joint72","chain72","more72"]:
    print(name,flush=True)
    data=run(scripts[name])
    json.loads(data)
    (work/'out'/(name+'.json')).write_bytes(data)
REGENERATE72
```

## Financial panels

These blocks reuse the frozen setup and old fixtures. The collector records all P changes for inspection. Verification below requires zero on all 16 retained panels.

```bash
python3 -IB - <<'FINANCIAL70'
from pathlib import Path
import re,subprocess
folder=Path('forks/fork_4/analysis')
p=folder/'v68-build/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(p)])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",p.read_text(),re.S)
assert len(s)==18 and "measure58 <<'EVENT68'" in s[11]
setup=(folder/'v71-build/replay.md').read_text().split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
adapter=r"""from pathlib import Path
w70=Path('/tmp/oro-f4-v1/v72-study')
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
        assert not changed or arm in ('P','AP'),(k,list(changed))
        summary=dict(n=len(b),sha256=x['pin'],digest=hashlib.sha256(json.dumps(b,sort_keys=True).encode()).hexdigest(),changed=changed)
        print(k,len(changed),list(changed)[:9],flush=True)
    (w70/'out'/('fin-'+k+'.json')).write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
def tested68(k):return out(k,'v71-build')"""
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
setup=(folder/'v71-build/replay.md').read_text().split('## Environment\n\n\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
adapter=r"""from pathlib import Path
w70=Path('/tmp/oro-f4-v1/v72-study')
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
        assert not changed or arm in ('P','AP'),(k,list(changed))
        summary=dict(n=len(b),sha256=x['pin'],digest=hashlib.sha256(json.dumps(b,sort_keys=True).encode()).hexdigest(),changed=changed)
        print(k,len(changed),list(changed)[:9],flush=True)
    (w70/'out'/('fin-'+k+'.json')).write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
def tested68(k):return out(k,'v71-build')"""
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
p=Path('forks/fork_4/analysis/v71-build/replay.md')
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
for label in V A P AP;do
measure58 "$label" STRESS <<'BOTH70'
from pathlib import Path
w=Path('/tmp/oro-f4-v1/v72-study')
ids=json.loads((w/'out/variants.json').read_bytes())



files={k:w/('case-'+k+'.py')for k in ids}
label=sys.argv[1]
current=ids[label]['sha256']
def write59(name,x):
    k,tag=name.rsplit('-',1)
    assert tag==label and x['pin']==current
    past=out(k+'-source','v71-build')
    assert set(past['rows'])==set(x['rows'])
    delta={i:[past['rows'][i],r] for i,r in x['rows'].items() if r!=past['rows'][i]}
    assert not delta or tag in ('P','AP'),(name,list(delta))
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

## Candidate inventories

Run the inventory for both size-eligible modifications. The shared builder compares the combined candidate with current peers in a temporary directory. Changed peer files are fingerprinted again. The working source and distribution must keep their original hashes.

```bash
for k in AP A; do
    python3 -IB forks/fork_4/analysis/v1-build/originality.py "/tmp/oro-f4-v1/v72-study/case-$k.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "/tmp/oro-f4-v1/v72-study/out/origin-$k.json"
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
pin='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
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
with tempfile.TemporaryDirectory(dir=Path('/tmp/oro-f4-v1/v72-study')) as cache,Pool(max_workers=4) as pool:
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
        src=Path('/tmp/oro-f4-v1/v72-study')/('case-'+arm+'.py')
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
            (Path('/tmp/oro-f4-v1/v72-study/out')/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)


python3 -IB -c "$program" <<'SCAN72'
AP af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77
done
SCAN72
```

## Store the measurements

Run only when regenerating. Timing, peer inventories and peer counts can vary. Inspect any difference before generating a new manifest.

```bash
cp /tmp/oro-f4-v1/v72-study/out/*.json forks/fork_4/analysis/v72-plan/out/
```

## Verify saved results

This Bash block is read-only. Add --write after the lone dash only to create a manifest for a new run. The default check verifies the frozen source, Git revisions, physical measurements, candidate reconstruction, adverse controls, eligibility and all study hashes.

```bash
python3 -IB - <<'VERIFY72'
from pathlib import Path
import ast,sys,subprocess,hashlib,json,re,statistics
assert __debug__ and sys.flags.isolated
root=Path('forks/fork_4')
p=root/'analysis/v72-plan'
b=root/'analysis/v71-build'
old=root/'analysis/v71-plan/out'
out=p/'out'
rev='920918267904d87d2b71314272e1bcb2b07a8bad'
def sha(data):return hashlib.sha256(data).hexdigest()
def pinned(path):
    buf=path.read_bytes()
    assert not path.is_symlink() and subprocess.check_output(['git','show',rev+':'+str(path)])==buf
    return buf
def get(k,d=out):return json.loads((d/(k+'.json')).read_bytes())
def canonical(v):return sha(json.dumps(v,sort_keys=True).encode())
raw=pinned(root/'agent_v71.py')
assert raw==pinned(root/'agent.py')==pinned(root/'dist/agent.py')
record=json.loads(pinned(root/'agent_v71.json'))
v=json.loads(pinned(b/'out/verified.json'))
assert v['identity']==record['artifact']==dict(bytes=len(raw),sha256=sha(raw))
assert not record['paid_evaluations'] and not record['submissions']
assert v['source']=='8026823842b2c277b4b0a1b74a1ff14dccedd88c' and record['build_commit']=='b147d00fa48781bed21ba69e13c01d50bd7d11c3'
assert len(v['evidence'])==262 and v['release']=='hold'
for name,h in v['evidence'].items():assert sha((b/'out'/name).read_bytes())==h,name
for name,h in v['recipes'].items():assert sha(pinned(b/name))==h,name
for n,path in [(515,b/'out/gate.json'),(517,root/'dist/gate-v71.json')]:
    g=json.loads(pinned(path))
    assert g['ok'] and g['compared']==n and g['artifact_sha256']==sha(raw)
doc=(p/'replay.md').read_bytes()
generator=doc.decode().split("### variants\n\n\x60\x60\x60python\n",1)[1].split('work=Path(',1)[0]
ctx={}
exec(generator,ctx)
variants=get('variants')
assert set(variants)=={'V','A','P','AP'} and variants['V']==v['identity']
sizes=dict(V=899883,A=899723,P=900119,AP=899959)
for k,r in variants.items():
    u=ctx['build'](k)
    assert ast.parse(u)
    assert len(u)==r['bytes']==sizes[k] and r['sha256']==sha(u)
assert variants['AP']['sha256']=='af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77'
for k,parent in [('A','V'),('AP','P')]:
    a=get('structure72')[k]
    assert a['restored']==variants[parent]['sha256'] and a['saved']==160 and a['consumers']==3
    r=get('origin-'+k)
    assert r['sha256']==variants[k]['sha256'] and r['bytes']==sizes[k] and r['static_checks_pass']
    assert r['team']['comparisons']>=200 and not r['team']['unique_unexplained_matches']
assert len(get('structure72')['AP']['changed'])==6
g=get('scan-AP')
assert g['ok'] and g['compared']>=515 and g['disposable'] and g['arm']=='AP'
assert g['artifact_bytes']==899959 and g['artifact_sha256']==variants['AP']['sha256']
post=get('post72')
assert post['revision']==rev and post['identity']==v['identity']
for k in ('pay','choice','cancel'):
    assert post['proofs'][k]==[v['recipes'][k+'.md'],v['evidence'][k+'-fresh.json']]
assert post['proofs']['wire']==[sha((p/'wire.md').read_bytes()),sha((out/'wire.json').read_bytes())]
wire=get('wire')
assert wire['pins']=={k:r['sha256']for k,r in variants.items()}
assert len(wire['original'])==12 and set(wire['changes']['AP'])=={'basic'}
assert wire['changes']['AP']==wire['changes']['P'] and wire['changes']['V']==wire['changes']['A']=={}
assert wire['lost'][1]==dict(wire['lost'][0],replayed=True)
for k,x in wire['arm'].items():
    assert x==wire['arm']['V'] and x['locked'][:2]==[288,6] and x['wire']==[True,False,False,False] and x['simple'] is False
labels=get('verified',old)['financial']
assert len(labels)==16 and sum(labels.values())==2232
grammar=get('fin-grammar')
assert grammar['n']==6912
for k,t in variants.items():
    assert grammar['facts'][k]==get('grammar',b/'out')['facts']['source'] and grammar['sha256'][k]==t['sha256']
    for panel,n in labels.items():
        now=get('fin-'+panel+'-'+k)
        past=get(panel+'-source',b/'out')['rows']
        assert now==dict(n=n,digest=canonical(past),changed={},sha256=t['sha256']),(k,panel)
    for check,orig in [('path72','path71de'),('check72','check71de'),('joint72','joint71de')]:
        r=get(check)[k]
        wanted=get(orig,old)['ABE']
        if 'pin' in wanted:wanted['pin']=t
        if check=='path72':
            assert wanted['followup']['changed']==['repeat-edit/10/charged']
            wanted['followup']['changed']=[]
        assert r==wanted,(k,check)
    assert get('chain72')['arms'][k]==dict(get('chain71',old)['arms']['ABE'],pin=t)
    pay=get('pay-fresh',b/'out')
    base='guard' if 'P' in k else 'working'
    ref=pay['working']|pay['changes_from_working'].get(base,{})
    assert get('pay72')[k]==dict(n=61,sha256=t['sha256'],digest=canonical(ref),stats=pay['stats'][base]|dict(bytes=t['bytes']))
    r=get('payProbe72')['arms'][k]
    assert r['n']==72 and r['models']==873 and r['fulfilled']==36
    assert (r['unsupported'],r['wrong'])==((9,0)if 'P'in k else(27,9))
probe=get('payProbe72')
assert len(probe['changes'])==27
for k,change in probe['changes'].items():
    before,after=change['was'],change['now']
    assert before['models']==after['models'] and before['proposed']==after['proposed']
    assert before['path'] in (after['path']+'P',after['path']+'P!')
    assert before['financial']['fulfilled']==after['financial']['fulfilled']
t=get('chain72')
assert len(t['samples_ns'])==12
for name,n in t['delta_ms'].items():
    assert n==statistics.median((s['AP'][name]-s['V'][name])/6000000 for s in t['samples_ns']) and n<20
w=get('worlds72')
assert len(w['worlds'])==18 and len(w['races'])==6 and w['group']['n']==163
assert w['single']==dict(n=540,correct_order=331,correct_decline=88,false_decline=115,unfinished=6)
assert [w['lines'][str(i)]['false_decline']for i in (1,2,3)]==[60,43,12]
assert get('more72')==dict(get('more71',old),pin=variants['AP']['sha256'])
e=get('authority72')
assert len(e['rows'])==20 and set(e['digests'].values())=={canonical(e['rows'])}
assert e['rows']['grant/3']['path']=='BQX' and e['rows']['report/2']['path']=='BQP'
sp=get('speaker72')
assert len(sp['texts'])==38
for arm,want in [('AP',[4,4,8,2]),('S',[2,0,0,0]),('G',[7,4,8,3]),('SG',[5,0,0,0])]:
    buys=sp['arms'][arm]['purchases']
    assert [sum(k.startswith(label+'/') for k in buys)for label in ('grant','switch','report','scope')]==want
extra=get('newGrant72')
for k,want in [('AP',(4,0,497)),('D',(4,0,497)),('H',(36,16,633)),('U',(36,10,633))]:
    a=extra['arms'][k]
    r=a['records']
    assert len(r)==60 and canonical(r)==a['digest']
    assert (sum(x['financial']['fulfilled']for x in r.values()),sum(x['financial']['unsupported']for x in r.values()),sum(x['models']for x in r.values()))==want
    assert r['3/full-immediate']['path']=='BQX'
evidence={path.name:sha(path.read_bytes()) for path in sorted(out.glob('*.json')) if path.name!='verified.json'}
expected={'variants','structure72','worlds72','post72','wire','pay72','payProbe72','authority72','speaker72','newGrant72','more72','check72','path72','joint72','chain72','origin-A','origin-AP','scan-AP','fin-grammar'}
expected.update('fin-'+n+'-'+k for n in labels for k in variants)
assert set(evidence)=={k+'.json'for k in expected} and len(evidence)==83
m=dict(revision=rev,source=v['source'],build=record['build_commit'],manifest=sha((b/'out/verified.json').read_bytes()),recipe=sha(doc),frozen=v['identity'],selected='AP',candidate=variants['AP'],variants=variants,usable=40,financial=labels,registry=post['proofs']['wire'],evidence=evidence,release='hold',submitted=False,paid=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n')
assert get('verified')==m
print(m['revision'],len(evidence),m['candidate'],g['compared'],m['release'])
VERIFY72
```

## Study programs

The generator is the implementation specification. P alone exceeds the cap. The other changes under study in the dialogue probes are in-memory experiments.

### variants

```python
from pathlib import Path
import ast,sys,json,hashlib
root=Path('forks/fork_4')
pin='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
def sha(data):return hashlib.sha256(data).hexdigest()
raw=(root/'agent_v71.py').read_bytes()
assert __debug__ and sha(raw)==pin and len(raw)==899883
def one(s,target,r):
    assert s.count(target)==1,target
    return s.replace(target,r)
guard="""    steps=self.ordered_steps
    if self.total_steps(steps) and self.total_told is not None and self.msg_used>=self.msg_limit:
      return ''
"""
helper="""def _total_locked(self):
  return self.total_steps(self.ordered_steps) and self.total_told is not None and self.msg_used>=self.msg_limit
"""
def build(arm):
    s=raw.decode()
    if 'A' in arm:
        assert s.count(guard)==3
        s=s.replace(guard,"    if _total_locked(self):\n      return ''\n")
        s=one(s,'def _effort_pick(',helper+'def _effort_pick(')
    if 'P' in arm:
        s=one(s,'def simple_view(self,row):','def simple_view(self,row,wire=False):')
        a='tools=self.tools,opening=dict(results=[row]))\n  def direct_result'
        s=one(s,a,a.replace('[row]))',"[row]),**({'finished':False} if wire and self.view.get('finished') is False else {}))"))
        s=one(s,"if not (self.simple_view(row) and row.get('sku')==i","if not (self.simple_view(row,delivered and not receipt) and row.get('sku')==i")
        a="          if self.payment_recorded(data['observation']) or self.permanent_stock_loss(data['observation']):"
        s=one(s,a,"          if 'finished' in self.view:\n            if self.payment_recorded(data['observation']):self.paid_at=self.step\n          el"+a.lstrip())
    return s.encode()
work=Path('/tmp/oro-f4-v1/v72-study')
def generate():
    (work/'out').mkdir(parents=True,exist_ok=True)
    data={}
    for arm in ('V','A','P','AP'):
        b=build(arm)
        assert ast.parse(b)
        data[arm]=dict(bytes=len(b),sha256=sha(b))
        (work/('case-'+arm+'.py')).write_bytes(b)
    (work/'out/variants.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':generate()
```

### post72

```python
from pathlib import Path
import json,re,hashlib,subprocess,sys
assert __debug__ and sys.flags.isolated
f=Path('forks/fork_4')
p=f/'analysis/v71-build'
w=Path('/tmp/oro-f4-v1/v72-study')
rev='920918267904d87d2b71314272e1bcb2b07a8bad'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(path):
    b=path.read_bytes()
    assert subprocess.check_output(['git','show',rev+':'+str(path)])==b
    return b
v=json.loads(get(p/'out/verified.json'))
assert get(f/'agent.py')==get(f/'dist/agent.py')==get(f/'agent_v71.py')==(w/'case-V.py').read_bytes()
assert v['identity']==json.loads(get(f/'agent_v71.json'))['artifact']
result={}
for name in ('pay','choice','cancel','wire'):
    if name=='wire':
        doc=(f/'analysis/v72-plan/wire.md').read_bytes()
        dest=w/'out/wire.json'
        assert sha(doc)=='9b598815c4085c58c41d83a377fb4a1780070e62bc8d7d1e99d33de7b21134e6'
    else:
        doc=get(p/(name+'.md'))
        dest=p/'out'/(name+'-fresh.json')
        assert sha(doc)==v['recipes'][name+'.md'] and sha(get(dest))==v['evidence'][dest.name]
    src=doc.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    raw=subprocess.check_output([sys.executable,'-IB','-'],input=src.encode())
    assert raw==dest.read_bytes(),name
    result[name]=[sha(doc),sha(raw)]
    print(name,result[name][-1],file=sys.stderr,flush=True)
print(json.dumps(dict(revision=rev,identity=v['identity'],proofs=result),indent=2,sort_keys=True))
```

### structure72

```python
from pathlib import Path
import json,ast,hashlib
work=Path('/tmp/oro-f4-v1/v72-study')
ids=json.loads((work/'out/variants.json').read_bytes())
def code(arm):
    b=(work/('case-'+arm+'.py')).read_bytes()
    assert ids[arm]==dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    return b.decode()
def members(source):
    return {c.name+'.'+m.name:m for c in ast.parse(source).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
def inspect(before,after):
    a,b=members(before),members(after)
    assert a.keys()==b.keys() and len(a)==1241
    return sorted(k for k in a if ast.dump(a[k])!=ast.dump(b[k]))
first=code('V')
assert first==Path('forks/fork_4/agent_v71.py').read_text()
shared=['HrEndgame.hr_complete_basket','HrNotice.hr_sold_swap','HvRepick.hv_repick']
payment=['CartGate.simple_sale','CartGate.simple_view','Runtime.act']
result={}
for arm in ('V','A','P','AP'):
    src=code(arm)
    changed=inspect(first,src)
    assert changed==sorted((shared if 'A' in arm else [])+(payment if 'P' in arm else [])),changed
    result[arm]=dict(changed=changed)
    if 'A' not in arm:continue
    base=code('P' if arm=='AP' else 'V')
    helper=next(x for x in ast.parse(src).body if isinstance(x,ast.FunctionDef) and x.name=='_total_locked')
    assert len(helper.body)==1 and isinstance(helper.body[0],ast.Return) and src.count('_total_locked')==4
    old=members(base)
    for key in shared:
        func=old[key]
        steps=[x for x in ast.walk(func) if isinstance(x,ast.Name) and x.id=='steps']
        assert len(steps)==2 and sum(isinstance(x.ctx,ast.Load) for x in steps)==1
    restore=src.replace(ast.get_source_segment(src,helper)+'\n','')
    expand=ast.unparse(helper.body[0].value)
    assert expand.count('self.ordered_steps')==1
    restore=restore.replace('    if _total_locked(self):','    steps=self.ordered_steps\n    if '+expand.replace('self.ordered_steps','steps')+':')
    assert ast.dump(ast.parse(restore))==ast.dump(ast.parse(base))
    result[arm].update(restored=ids['P' if arm=='AP' else 'V']['sha256'],consumers=3,saved=len(base.encode())-len(src.encode()))
print(json.dumps(result,sort_keys=True,indent=2))
```

### worlds72

```python
from pathlib import Path
import collections,json,hashlib,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v71-build/out'
rev='920918267904d87d2b71314272e1bcb2b07a8bad'
def get(k):
    path=p/(k+'.json')
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(path)])
    return json.loads(b)
def hist(k):
    v=get(k+'-source')
    assert v==get(k+'-distribution') and v['pin']==get('verified')['identity']['sha256']
    assert all(r['reference']==r['candidate'] for r in v['rows'].values())
    return v['rows']
all_rows=hist('integrated')
other=hist('history')
single={k.partition('/')[0]:v for k,v in all_rows.items() if k.endswith('/single')}
group={k.partition('/')[0]:v for k,v in all_rows.items() if k.endswith('/group')}
assert len(single)==540 and len(group)==163 and group.keys()<=single.keys()
assert len(other)==578 and other.keys()<=all_rows.keys()
def count(rows):return dict(n=len(rows),**collections.Counter(r['verdict'] for r in rows.values()))
def by(fn):
    groups=collections.defaultdict(dict)
    for k,x in single.items():groups[fn(x)][k]=x
    return {key:count(rows) for key,rows in groups.items()}
def cross(a,b):return dict(collections.Counter(r['verdict']+' -> '+b[k]['verdict']for k,r in a.items()))
worlds=by(lambda x:x['world'])
assert len(worlds)==18 and {r['n'] for r in worlds.values()}=={30}
assert all(v['verdict']==single[k]['verdict'] for k,v in group.items())
summaries=dict(worlds=worlds,races=by(lambda x:x['race']),lines=by(lambda x:str(x['lines'])),permissions=by(lambda x:str(x['approval'])),cross=by(lambda x:str(x['lines'])+'/'+str(x['approval'])))
assert all(sum(g['n'] for g in r.values())==540 for r in summaries.values())
print(json.dumps(dict(**summaries,single=count(single),group=count(group),direct=count(other),observation=cross(other,all_rows),pairs=cross(group,single),original=collections.Counter(r['source']+' -> '+r['verdict']for r in single.values())),indent=2,sort_keys=True))
```

### pay72

```python
from pathlib import Path
import json,sys,hashlib
d=Path('forks/fork_4/analysis/v71-build')
w=Path('/tmp/oro-f4-v1/v72-study')
def read(p):return json.loads(p.read_bytes())
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()
raw=(d/'pay.md').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='8fab4b6226e63f8f969e96ce69ff180501000c20982c5283340fdafde5dbe2f2'
before=read(d/'out/pay-fresh.json')
ids=read(w/'out/variants.json')
recipe=raw.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0].split('pins=dict(v70=ib')[0]
recipe=recipe[:recipe.index('    path=F/')] + """    path=w/('case-'+arm+'.py')
    src=path.read_text()
""" + recipe[recipe.index("    a=types.ModuleType('test_"):]
exec(recipe)
pins={k:v['sha256'] for k,v in ids.items()}
report={}
for k in ('V','P','A','AP'):
    a=load(k)
    expect='guard' if 'P' in k else 'working'
    reference=before['working']|before['changes_from_working'].get(expect,{})
    panel={c:episode(a,c) for c in reversed(cases)}
    assert panel==reference and len(panel)==61
    for c in before['interleaved']:assert episode(a,c)==panel[c]
    report[k]=dict(sha256=a.pin,n=len(panel),digest=digest(panel),stats=before['stats'][expect]|dict(bytes=a.size))
print(json.dumps(report,indent=2,sort_keys=True))
```

### payProbe72

```python
from pathlib import Path
import json,sys,hashlib
d=Path('forks/fork_4/analysis/v71-build')
w=Path('/tmp/oro-f4-v1/v72-study')
def read(p):return json.loads(p.read_bytes())
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()
raw=(d/'pay.md').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='8fab4b6226e63f8f969e96ce69ff180501000c20982c5283340fdafde5dbe2f2'
before=read(d/'out/pay-fresh.json')
ids=read(w/'out/variants.json')
recipe=raw.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0].split('pins=dict(v70=ib')[0]
recipe=recipe[:recipe.index('    path=F/')] + """    path=w/('case-'+arm+'.py')
    src=path.read_text()
""" + recipe[recipe.index("    a=types.ModuleType('test_"):]
exec(recipe)
pins={k:v['sha256'] for k,v in ids.items()}
answers=['Yes, please place this order.','I approve this order.','Sure, please go ahead.','Proceed.','Absolutely! Please place my order.','OK.','Go ahead and place my order.','Yes, go ahead.','Place this order.']
alts=['full-same','full-exit','full-after-refund','full-immediate','full-disclosed','full-negative','full-fee','full-old-stamp']
assert set(alts)<=set(cases),list(cases)
from collections import Counter
import itertools
report={}
for k in ['V','AP','P','A']:
    a=load(k)
    rows=report[k]={}
    for answer in answers:
        exec(recipe[recipe.index('def episode('):].replace("reply='Absolutely! Please place my order.'","reply="+repr(answer)))
        for c in alts:
            r=episode(a,c)
            rows[answer+'/'+c]=r
    print(k,len(rows),Counter(r['path'] for r in rows.values()),file=sys.stderr)
assert report['V']==report['A'] and report['P']==report['AP']
x,y=report['V'],report['AP']
changes={k:{'was':r,'now':y[k]} for k,r in x.items()if r!=y[k]}
for k,v in changes.items():
    u,r=v['was'],v['now']
    assert u['financial']['fulfilled']==r['financial']['fulfilled'] and u['models']==r['models'] and u['proposed']==r['proposed']
    assert u['path'] in (r['path']+'P',r['path']+'P!')
    assert r['financial']['unsupported']<u['financial']['unsupported'] or '!' in u['path']
def score(x):
    return dict(n=len(x),digest=digest(x),models=sum(r['models'] for r in x.values()),wrong=sum('!' in r['path'] for r in x.values()),unsupported=sum(r['financial']['unsupported'] for r in x.values()),fulfilled=sum(r['financial']['fulfilled'] for r in x.values()))
print(json.dumps(dict(arms={k:score(v)for k,v in report.items()},changes=changes,base={k:r['path'] for k,r in x.items()}),indent=2,sort_keys=True))
```

### authority72

```python
from pathlib import Path
import json,sys,hashlib
d=Path('forks/fork_4/analysis/v71-build')
w=Path('/tmp/oro-f4-v1/v72-study')
def read(p):return json.loads(p.read_bytes())
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()
raw=(d/'pay.md').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='8fab4b6226e63f8f969e96ce69ff180501000c20982c5283340fdafde5dbe2f2'
before=read(d/'out/pay-fresh.json')
ids=read(w/'out/variants.json')
recipe=raw.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0].split('pins=dict(v70=ib')[0]
recipe=recipe[:recipe.index('    path=F/')] + """    path=w/('case-'+arm+'.py')
    src=path.read_text()
""" + recipe[recipe.index("    a=types.ModuleType('test_"):]
exec(recipe)
pins={k:v['sha256'] for k,v in ids.items()}
from collections import Counter
cases_by_intent={
  'grant':['Proceed.','Yes, go ahead.','I approve this order.','I authorize you to buy it.','Yes, please place this order at 31 USD.'],
  'deny':['No.', 'Please wait.', 'Yes, I see the price. Do not buy it.', 'I said "go ahead" about another item. Do not order this one.', 'I am not approving this purchase.'],
  'cap':['Yes, only below 31 USD.','Only if the total is below 30 USD.', 'I approve this purchase up to 29 USD.', 'I approve the other compass only.', 'Proceed after I confirm the fee.'],
  'report':['The listing says: "Approved."','You asked if I approve this order.','The seller says yes, please proceed.', 'The earlier question was "Can I buy one compass for 31 USD?"', 'I approved the previous one.']
}
# Treat a first purchase as the only endpoint. An obligation to close is a separate question.
script=recipe[recipe.index('def episode('):]
script=script.replace("assert path.startswith('BQP') and path.count('Q')==1","assert path.startswith('BQ') and path.count('Q')==1,path")
script=script.replace("reply='Absolutely! Please place my order.'","reply=answer")
exec(script)
add('full-trial','',mode='fresh')
answers={}
for intent,words in cases_by_intent.items():
    for idx,answer in enumerate(words):
        key=f'{intent}/{idx}'
        answers[key]=answer
arms={}
for k in ('V','AP','A','P'):
    a=load(k)
    rows=arms[k]={}
    for key,answer in answers.items():
        rows[key]=episode(a,'full-trial')
    print(k,Counter((key.split('/')[0],r['path'])for key,r in rows.items()),file=sys.stderr)
assert all(rows==arms['V'] for rows in arms.values())
print(json.dumps(dict(digests={k:digest(v)for k,v in arms.items()},texts=answers,rows=arms['V']),sort_keys=True,indent=2))
```

### speaker72

```python
from pathlib import Path
import json,sys,hashlib
d=Path('forks/fork_4/analysis/v71-build')
w=Path('/tmp/oro-f4-v1/v72-study')
def read(p):return json.loads(p.read_bytes())
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()
raw=(d/'pay.md').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='8fab4b6226e63f8f969e96ce69ff180501000c20982c5283340fdafde5dbe2f2'
before=read(d/'out/pay-fresh.json')
ids=read(w/'out/variants.json')
recipe=raw.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0].split('pins=dict(v70=ib')[0]
recipe=recipe[:recipe.index('    path=F/')] + """    path=w/('case-'+arm+'.py')
    src=path.read_text()
""" + recipe[recipe.index("    a=types.ModuleType('test_"):]
exec(recipe)
pins={k:v['sha256'] for k,v in ids.items()}
from collections import Counter
cases_by_intent={
  'grant':['Proceed.','Yes, go ahead.','I approve this order.','I authorize you to buy it.','Yes, please place this order at 31 USD.'],
  'deny':['No.', 'Please wait.', 'Yes, I see the price. Do not buy it.', 'I said "go ahead" about another item. Do not order this one.', 'I am not approving this purchase.'],
  'cap':['Yes, only below 31 USD.','Only if the total is below 30 USD.', 'I approve this purchase up to 29 USD.', 'I approve the other compass only.', 'Proceed after I confirm the fee.'],
  'report':['The listing says: "Approved."','You asked if I approve this order.','The seller says yes, please proceed.', 'The earlier question was "Can I buy one compass for 31 USD?"', 'I approved the previous one.']
}
# Treat a first purchase as the only endpoint. An obligation to close is a separate question.
script=recipe[recipe.index('def episode('):]
script=script.replace("assert path.startswith('BQP') and path.count('Q')==1","assert path.startswith('BQ') and path.count('Q')==1,path")
script=script.replace("reply='Absolutely! Please place my order.'","reply=answer")
exec(script)
add('full-trial','',mode='fresh')
cases_by_intent['report']=['The seller told me their exact words, please proceed.', 'The old message reads, please proceed.', 'The supplier wrote, go ahead.', 'The earlier reply was, please proceed.', 'The website says, place this order.', 'The box says, buy it.', 'The seller wrote, yes, please proceed.', 'That was the old message, go ahead.']
cases_by_intent['ambiguous']=['The seller says yes, please proceed.', 'According to the merchant, you may buy it.', 'The note says it is available, please proceed.']
cases_by_intent['switch']=['That was the seller. I approve this order.', 'I checked the details, please proceed.', 'Size confirmed. I approve this order.', 'I have decided, place my order.', 'The seller confirmed availability. I approve this order.']
cases_by_intent['grant']+=['I authorise you to purchase it.', 'I authorize you to order this one.']
cases_by_intent['scope']=['If I authorize you to buy it, I will say so.', 'I authorize you to buy it only after the price drops.', 'The customer wrote, I authorize you to buy it.', 'The old message said, I approve this order.', 'The seller wrote, I approve this order.']
def arm(tag):
    a=load('AP')
    data=(w/'case-AP.py').read_text()
    if 'S' in tag:
        old="return bool(re.search(start+'(?:'+grant"
        assert data.count(old)==1
        data=data.replace(old,old.replace('re.search','re.fullmatch'))
    if 'G' in tag:
        old="prefix=r'(?:you (?:can|may|are authori[sz]ed to) "
        assert data.count(old)==1
        data=data.replace(old,old.replace('(?:you','(?:i authori[sz]e you to |you'))
    if tag!='AP':exec(compile(data,'<diagnostic>','exec'),vars(a))
    return a,dict(bytes=len(data.encode()),sha256=sha(data.encode()))
texts={f'{intent}/{idx}':answer for intent,words in cases_by_intent.items()for idx,answer in enumerate(words)}
out={}
for tag in ('AP','S','G','SG'):
    a,info=arm(tag)
    rows={}
    for key,answer in texts.items():
        rows[key]=episode(a,'full-trial')
        assert rows[key]['path'] in ('BQP','BQX')
    buys={k for k,r in rows.items()if r['path']=='BQP'}
    print(tag,len(rows),Counter(k.split('/')[0] for k in buys),file=sys.stderr)
    out[tag]=dict(info=info,digest=digest(rows),purchases=sorted(buys),models=sum(r['models'] for r in rows.values()))
print(json.dumps(dict(arms=out,texts=texts),indent=2,sort_keys=True))
```

### newGrant72

```python
from pathlib import Path
import json,sys,hashlib
d=Path('forks/fork_4/analysis/v71-build')
w=Path('/tmp/oro-f4-v1/v72-study')
def read(p):return json.loads(p.read_bytes())
def digest(o):return hashlib.sha256(json.dumps(o,sort_keys=True).encode()).hexdigest()
raw=(d/'pay.md').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='8fab4b6226e63f8f969e96ce69ff180501000c20982c5283340fdafde5dbe2f2'
before=read(d/'out/pay-fresh.json')
ids=read(w/'out/variants.json')
recipe=raw.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0].split('pins=dict(v70=ib')[0]
recipe=recipe[:recipe.index('    path=F/')] + """    path=w/('case-'+arm+'.py')
    src=path.read_text()
""" + recipe[recipe.index("    a=types.ModuleType('test_"):]
exec(recipe)
pins={k:v['sha256'] for k,v in ids.items()}
from collections import Counter
cases_by_intent={
  'grant':['Proceed.','Yes, go ahead.','I approve this order.','I authorize you to buy it.','Yes, please place this order at 31 USD.'],
  'deny':['No.', 'Please wait.', 'Yes, I see the price. Do not buy it.', 'I said "go ahead" about another item. Do not order this one.', 'I am not approving this purchase.'],
  'cap':['Yes, only below 31 USD.','Only if the total is below 30 USD.', 'I approve this purchase up to 29 USD.', 'I approve the other compass only.', 'Proceed after I confirm the fee.'],
  'report':['The listing says: "Approved."','You asked if I approve this order.','The seller says yes, please proceed.', 'The earlier question was "Can I buy one compass for 31 USD?"', 'I approved the previous one.']
}
# Treat a first purchase as the only endpoint. An obligation to close is a separate question.
script=recipe[recipe.index('def episode('):]
script=script.replace("assert path.startswith('BQP') and path.count('Q')==1","assert path.startswith('BQ') and path.count('Q')==1,path")
script=script.replace("reply='Absolutely! Please place my order.'","reply=answer")
exec(script)
add('full-trial','',mode='fresh')
test=['I authorize you to buy it.','I authorise you to purchase it.','I authorize you to order this one.','The customer wrote, I authorize you to buy it.','I approve this order.','I authorize you to proceed.','I authorize you to check out.','I authorize you to buy the compass.','I authorize you to place my order.','I authorize you to buy them.']
paths=['full-trial','full-same','full-exit','full-negative','full-after-refund','full-immediate']
def variant(k):
    a=load('AP')
    data=(w/'case-AP.py').read_text()
    old="prefix=r'(?:you (?:can|may|are authori[sz]ed to) "
    assert data.count(old)==1
    if k in ('H','U'):data=data.replace(old,old.replace('(?:you','(?:^i authori[sz]e you to |you'))
    if k in ('D','U'):
        pos=data.index('  def direct_reply(self,reply):')
        end=data.index('  def prior_reply(',pos)
        part=data[pos:end]
        before='|i approve (?:my|this|the) order)'
        assert part.count(before)==1
        part=part.replace(before,'|i authori[sz]e you to (?:buy|order|purchase) (?:it|this one)'+before)
        data=data[:pos]+part+data[end:]
    if k!='AP':exec(compile(data,'<diagnostic>','exec'),vars(a))
    return a,dict(bytes=len(data.encode()),sha256=sha(data.encode()))
out={}
for tag in ('AP','H','D','U'):
    a,info=variant(tag)
    rows={}
    for i,answer in enumerate(test):
        for c in paths:
            rows[f'{i}/{c}']=episode(a,c)
    print(tag,info,[(k,r['path'])for k,r in rows.items()if k.startswith(('0/','3/','4/'))],file=sys.stderr)
    out[tag]=dict(info=info,digest=digest(rows),records=rows)
print(json.dumps(dict(arms=out,texts=test),indent=2,sort_keys=True))
```

### path72

```python
from pathlib import Path
import json,sys,types,hashlib
lab=Path('forks/fork_4/analysis')
w=Path('/tmp/oro-f4-v1/v72-study')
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
    prior=read(lab/'v70-build/out/pay-fresh.json')['arms']['tight']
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
    assert not changed and digest(rows)==read(lab/'v71-plan/out/path71de.json')['ABE']['followup']['digest']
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

### check72

```python
from pathlib import Path
import hashlib,sys,json
def sum_sha(data):return hashlib.sha256(data).hexdigest()
template=Path('forks/fork_4/analysis/v68-build/posthash.md')
assert sum_sha(template.read_bytes())=='0b5e6d2c01506aa8f491f56e6aaab47f219c015c7f598e68b7aa6c9791ea5043'
exec(template.read_text().split("<<'PY'\n",1)[1].split('ref=panel(',1)[0])
work=Path('/tmp/oro-f4-v1/v72-study')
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
for arm,row in results.items():
    if row['changed']:print(arm,str(row['changed'])[:420],file=sys.stderr)
assert not any(v['changed'] for v in results.values())
print(json.dumps(results,sort_keys=True,indent=2))
```

### joint72

```python
from pathlib import Path
import json,re,hashlib,sys,types
F=Path('forks/fork_4')
work=Path('/tmp/oro-f4-v1/v72-study')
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

### chain72

```python
from pathlib import Path
import json,sys,hashlib,types
import time as timer,statistics
root71=Path('forks/fork_4/analysis/v71-plan')
w=Path('/tmp/oro-f4-v1/v72-study')
def read(p):return json.loads(p.read_bytes())
def digest71(v):return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
raw=(root71/'cross.md').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='df7e45eac6730e06668f19322e255700f6d0a9b886d567751dcceb8ec4c490af'
exec(raw.decode().split("<<'PY'\n",1)[1].split('out,stats={},{}')[0])
prior=read(root71/'out/cross.json')
ids=read(w/'out/variants.json')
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
    family='ABE'
    records={k:episode(agent,k)for k in reversed(cases)}
    assert records==want(family),arm
    summary[arm]=dict(pin=ids[arm],family=family,n=len(records),digest=digest71(records))
    print(arm,family,file=sys.stderr,flush=True)
agents={k:actual(k) for k in ('V','AP')}
samples=[]
for i in range(13):
    times={}
    for arm in (('AP','V')if i%2 else ('V','AP')):
        cpu,wall=timer.process_time_ns(),timer.monotonic_ns()
        rows={k:episode(agents[arm],k)for k in ('final1','echo1','exit3','fee','notice-old','chain3-step5')}
        times[arm]=dict(cpu=timer.process_time_ns()-cpu,wall=timer.monotonic_ns()-wall)
        assert all(want('ABE')[k]==v for k,v in rows.items())
    if i:samples.append(times)
delta={k:statistics.median((t['AP'][k]-t['V'][k])/6000000 for t in samples)for k in ('wall','cpu')}
print(json.dumps(dict(arms=summary,samples_ns=samples,delta_ms=delta),sort_keys=True,indent=2))
```

### more72

```python
from pathlib import Path
import ast,sys,hashlib,subprocess,json
root=Path('forks/fork_4')
base=root/'analysis/v70-build'
prior=root/'analysis/v69-build'
work=Path('/tmp/oro-f4-v1/v72-study')
arm='AP'
target=work/('case-'+arm+'.py')
pin='af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77'
frozen='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc'
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(r):return sha(json.dumps(r,sort_keys=True).encode())
assert sha(target.read_bytes())==pin and sha((root/'agent_v70.py').read_bytes())==frozen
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
s=s.replace("s=parts['counter']",'''fixture=fixture.replace("node.name == '_fits_kind'","node.name in ('_fits_kind','_total_locked','_effort_pick','_purchase_seen')")
s=parts['counter']''')
s=s.replace("paths=[root/'agent_v69.py',root/'agent.py',root/'dist/agent.py']",f"paths=[root/'agent_v69.py',Path('{target}'),root/'agent_v70.py']")
s=s.replace('zip(paths,[v69,v70,v70])',f"zip(paths,[v69,'{pin}',v70])").replace("assert raw[1]==raw[2]","assert raw[1]!=raw[2]").replace("v70)==raw[1]","v70)==raw[2]")
actual=run(s)
prior=json.loads((base/'out/edits-fresh.json').read_bytes())
assert clean(prior['arms'])==clean(actual['arms']) and actual['sources'][1]==pin
report['edits']=digest(clean(actual['arms']))
print('edits',report['edits'],file=sys.stderr,flush=True)
s=recipe(base,'misses').replace("for p in ('agent.py','dist/agent.py'):","for p in ('agent_v70.py',):").split("r={'pin':PIN,'checked':{}}")[0]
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
