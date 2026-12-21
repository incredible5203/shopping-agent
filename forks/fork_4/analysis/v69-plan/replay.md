# Reproduce the v69 decision from v68

Use the private ORO checkout at the v68 archive with this study directory available. Run from the repository root with Bash, Python 3.12, assertions enabled and the original local fixtures. There is no live environment, paid inference, network request or execution of downloaded agents. Pin the v68 source, distribution and archive before loading. The only candidate files are disposable. The script bodies below are test fixtures and never enter the miner.

## Paired experiments

Run the first block to reconstruct the candidates, rerun the ten paired reports and compare their exact bytes with the saved results. Append generate after the Python stdin dash to stage new outputs under /tmp/oro-f4-v1/v69-study/out. Use prepare to reconstruct only the disposable copies. The scope and amount experiments each use a private probe.py with its own digest. The independent [ending program](ending.md) is verified before use.

```bash
python3 -IB - <<'RUN69'
from pathlib import Path
import tempfile,re,subprocess,sys,json,hashlib
assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
root=Path('forks/fork_4')
archive=root/'agent_v68.py'
base='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
folder=root/'analysis/v69-plan'
w=Path('/tmp/oro-f4-v1/v69-study')
w.mkdir(parents=True,exist_ok=True)
(w/'out').mkdir(exist_ok=True)
def dig(data):return hashlib.sha256(data).hexdigest()
raw=archive.read_bytes()
assert dig(raw)==base and raw==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
assert raw==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(archive)])
assert not (root/'agent_v69.py').exists()
recipe=(folder/'replay.md').read_text()
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",recipe,re.M|re.S))
assert set(parts)==set('variants size probe counter extra limits checkout cache field band'.split())
common=parts['variants'].split("for name in ['A','C','AC','ACE']:",1)[0]
mode=sys.argv[1] if len(sys.argv)>1 else 'check'
assert mode in ('check','generate','prepare')
allresults={}
with tempfile.TemporaryDirectory(dir=w) as temp:
    lab=Path(temp)
    for k,s in parts.items():
        name={'extra':'qa/probe','limits':'qa/limits'}.get(k,k)
        path=lab/(name+'.py')
        path.parent.mkdir(exist_ok=True)
        if k in ('checkout','field','cache'):s=common+s
        path.write_text(s+'\n')
    def execute(name,*args):
        return subprocess.check_output([sys.executable,'-IB',str(lab/(name+'.py')),*map(str,args)])
    print(execute('variants',archive).decode())
    if mode=='prepare':raise SystemExit
    def capture(k,data):
        json.loads(data)
        allresults[k]=dig(data)
        if mode=='generate':(w/'out'/(k+'.json')).write_bytes(data)
        else:assert data==(folder/'out'/(k+'.json')).read_bytes(),k
        print(k,dig(data),flush=True)
    physical=root/'agent_v67.py',root/'agent.py',root/'dist/agent.py',w/'case-AC.py'
    def one(k):
        if k=='ending':
            doc=(folder/'ending.md').read_bytes()
            assert dig(doc)=='dbbdf83c349a99b6936ec413638b4d68c3e863eae74fd24f0485ee5ec9807e59'
            code=doc.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
            rawout=subprocess.check_output([sys.executable,'-IB','-'],input=code.encode())
        elif k in ('extra','limits'):rawout=execute('qa/'+('probe' if k=='extra' else 'limits'),*physical)
        else:rawout=execute(k,w if k=='band' else archive)
        capture(k,rawout)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(one,('size','probe','counter','extra','limits','checkout','cache','field','band','ending')))
    assert len(allresults)==10
RUN69
```

## Payment and authorization controls

Run after candidate reconstruction. The reader and the eight fixture bodies are loaded verbatim from the frozen build. Replace only the candidate paths and the result writer. Compare the complete result to both retained files before saving row counts and digests. Grammar timing samples are machine-dependent. Keep the actual decisions and input count.

```bash
set -euo pipefail
export TEST69=/tmp/oro-f4-v1/v69-study
mkdir -p "$TEST69/out"
python3 -IB - <<'FIN69'
from pathlib import Path
import re,subprocess
folder=Path('forks/fork_4/analysis')
p=folder/'v68-build/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','ed01e71a11fc3ad98094a97da23d147359bf548e:'+str(p)])
s=re.findall(r"\x60{3}bash\n(.*?)\n\x60{3}",p.read_text(),re.S)
assert len(s)==18 and "measure58 <<'EVENT68'" in s[11]
adapter=r"""from pathlib import Path
w9=Path('/tmp/oro-f4-v1/v69-study')
ids9={'A':'d6b07121840907b48c16f5e1190d19521a9526687f996e23123e1083826c44a1','C':'1b029d63bc9130ad53d07d6c32bbba740d009888beb3bb4fdf2952e6a6b5eaa8','AC':'0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2'}
files={k:w9/('case-'+k+'.py')for k in ids9}
assert all(hashlib.sha256(f.read_bytes()).hexdigest()==ids9[k] for k,f in files.items())
def write59(k,x):
    if k=='grammar':
        assert x['n']==6912 and all(x['facts'][a]==tested59('grammar')['facts']['source'] for a in files)
        summary=dict(n=x['n'],facts=x['facts'],sha256=x['pins'])
    else:
        name,arm=k.rsplit('-',1)
        assert x['pin']==ids9[arm]
        old=tested59(name+'-source')
        assert old==tested59(name+'-distribution')
        assert old['pin']==pin and dict(x,pin=pin)==old,k
        summary=dict(n=len(x['rows']),sha256=x['pin'],digest=hashlib.sha256(json.dumps(x['rows'],sort_keys=True).encode()).hexdigest())
    (w9/'out'/('fin-'+k+'.json')).write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')"""
batch=re.sub(r"^(measure58 <<'.*?')$",lambda m:m.group(0)+'\n'+adapter,s[11],flags=re.M)
assert batch.count('def write59(')==8
subprocess.run(['bash','-euo','pipefail','-c',s[3]+'\n'+batch],check=True)
FIN69
```

## Candidate inventories

Run in the v68 tree, before any v69 working edit. A new inventory can include other versions added since this decision. The shared builder requires a temporary distribution path inside the private checkout. Only peer source measurements are read. The candidate itself stays in scratch space.

```bash
set -euo pipefail
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v69-study/case-AC.py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > /tmp/oro-f4-v1/v69-study/out/origin-AC.json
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
pin='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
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
    before,fp=c.stable_peer(path)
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
with tempfile.TemporaryDirectory(dir=Path('/tmp/oro-f4-v1/v69-study')) as cache,Pool(max_workers=8) as pool:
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
        src=Path('/tmp/oro-f4-v1/v69-study')/('case-'+arm+'.py')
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
            (Path('/tmp/oro-f4-v1/v69-study/out')/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)

python3 -IB -c "$program" <<'SCAN69'
AC 0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2
done
SCAN69
```

## Manifest

This block verifies the retained identity and relative paths. For new evidence, copy the independently checked staged JSON files to a separate study tree and add --write after the final dash. Retain the prior negative results.

```bash
python3 -IB - <<'VERIFY69'
from pathlib import Path
import ast,sys,json,subprocess,re,hashlib
assert __debug__
root=Path('forks/fork_4')
p=root/'analysis/v69-plan'
o=p/'out'
study=root/'analysis/v68-build'
archive='ed01e71a11fc3ad98094a97da23d147359bf548e'
def sha(b):return hashlib.sha256(b).hexdigest()
def recorded(file):
    b=file.read_bytes()
    assert b==subprocess.check_output(['git','show',archive+':'+str(file)])
    return b
def read(k):return json.loads((o/(k+'.json')).read_bytes())
def build(k):return json.loads((study/'out'/(k+'.json')).read_bytes())
raw=recorded(root/'agent_v68.py')
record=json.loads(recorded(root/'agent_v68.json'))
assert record['artifact']==dict(bytes=len(raw),sha256=sha(raw)) and record['version']==68
assert raw==recorded(root/'agent.py')==recorded(root/'dist/agent.py')
assert not record['paid_evaluations'] and not record['submissions']
gate=json.loads(recorded(root/'dist/gate-v68.json'))
assert gate['ok'] and gate['artifact_sha256']==sha(raw)
release=json.loads(recorded(study/'out/verified.json'))
assert release['identity']==record['artifact'] and release['release']=='hold'
assert all(sha((study/'out'/k).read_bytes())==h for k,h in release['evidence'].items())
doc=(p/'replay.md').read_text()
tx=doc.split("### variants\n\n"+chr(96)*3+"python\n",1)[1].split("\n"+chr(96)*3,1)[0].split("for name in ['A','C','AC','ACE']:",1)[0]
ctx={}
from unittest.mock import patch
with patch.object(sys,'argv',['verify',str(root/'agent_v68.py')]):exec(tx,ctx)
selected=ctx['variants']('AC')
ids={k:dict(bytes=len(b),sha256=sha(b)) for k in ('v68','A','C','AC') for b in [ctx['variants'](k)]}
assert ids['AC']==dict(bytes=899744,sha256='0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2')
def project(src):
    nodes=ast.parse(src)
    return {getattr(n,'name',str(i)):ast.dump(n)for i,n in enumerate(nodes.body)if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
old,new=project(raw),project(selected)
assert old.keys()-new.keys()=={'_he_band_one'} and not new.keys()-old.keys()
assert {k for k in new if old[k]!=new[k]}=={'CatalogNotes','_he_band_canon'}
assert raw.count(b'_he_band_one')==2 and b'_he_band_one' not in selected
assert len(selected)<900000 and b'added:Names=set()'not in selected
for k in ['v68','A','C','AC']:
    for panel in ['field','checkout','cache']:
        row=read(panel)[k]
        assert all(row[field]==value for field,value in ids[k].items())
    assert read('checkout')[k]['transcript_sha256']==build('posthash')['paths']['agent.py']['transcript_sha256']
    assert read('checkout')[k]['calls']==750 and not read('checkout')[k]['changed']
    assert not read('cache')[k]['changes'] and read('cache')[k]['correct']==20
    assert read('ending')['results'][k]==read('ending')['results']['v68']
    for name,d in read('field')[k]['probes'].items():
        if name!='scope':assert d==read('field')['v68']['probes'][name]
assert len(read('field')['AC']['probes'])==6
for k in ('source','distribution','A','C','AC'):
    b=read('band')[k]
    assert b['cases']==50 and b['changed']==0 and b['digest']==read('band')['source']['digest']
assert read('band')['wrong']['changed']==26
assert read('size')['bad_singular_deltas']==65 and read('size')['bad_and_deltas']==54
assert len(read('cache')['ACI']['losses'])==2 and len(read('cache')['ACI']['gains'])==6
assert read('checkout')['ACE']['calls']==743
assert len(read('ending')['E_lost_internal_summaries'])==4 and len(read('ending')['early_unavailable_orders'])==2
s=read('extra')['summary']
assert s['other_as_expected']==19 and len(s['finish_ask']['wrong'])==5 and len(s['notice']['wrong'])==4
assert sorted(t['new']['correct']+t['previous']['correct']for t in read('limits')['arms'].values())==[17,18,20]
probe=read('probe')
assert {k:[v['summary']['core_pass'],v['summary']['extended_pass']]for k,v in probe.items()}==dict(base=[7,7],clean=[7,7],Z0=[8,7],Z=[8,7],K=[12,16],P=[12,16],R=[13,15])
for route in ('observe','carry'):
    for tag in ('A','B'):
        z=read('counter')['Z'][route+'/'+tag]
        assert z['calls'][-1]==0 and z['hold_if_stale'] and not z['accept_if_new']
sizes=dict(event=204,prefix=72,joint=96,fields=408,metanotice=360,newfunds=144)
sizes.update({'reported-'+name:108 for name in ('control','anchor','reported')})
assert sum(sizes.values())==1608
for name,n in sizes.items():
    orig=build(name+'-source')
    assert orig==build(name+'-distribution')
    assert len(orig['rows'])==n
    for k in ('A','C','AC'):
        assert read('fin-'+name+'-'+k)==dict(n=n,sha256=ids[k]['sha256'],digest=sha(json.dumps(orig['rows'],sort_keys=True).encode()))
for k in ('A','C','AC'):
    g=read('fin-grammar')
    assert g['n']==6912 and g['facts'][k]==build('grammar')['facts']['source'] and g['sha256'][k]==ids[k]['sha256']
origin=read('origin-AC')
scan=read('scan-AC')
assert origin['static_checks_pass'] and origin['sha256']==sha(selected) and not origin['team']['unique_unexplained_matches']
assert scan['ok'] and scan['disposable'] and scan['arm']=='AC' and scan['artifact_sha256']==sha(selected) and scan['compared']>=510
files={src.name:sha(src.read_bytes())for src in sorted(o.glob('*.json'))if src.name!='verified.json'}
assert len(files)==40
build_rev='00c96ac775d2af2ddcf50f0df86c786dbe953c8f'
assert subprocess.check_output(['git','diff','--name-only',build_rev,record['build_commit'],'--',str(root)])==b''
res=dict(freeze=archive,build=build_rev,archive_input=record['build_commit'],working=release['source'],frozen=record['artifact'],selected='AC',variants=ids,release='hold',
         candidate=ids['AC'],usable=899999-len(selected),build_manifest=sha((study/'out/verified.json').read_bytes()),scan=scan['compared'],
         replay=sha(doc.encode()),ending=sha((p/'ending.md').read_bytes()),financial=sizes,observations=files)
if sys.argv[1:]==['--write']:(o/'verified.json').write_text(json.dumps(res,sort_keys=True,indent=2)+'\n')
assert res==read('verified')
print(len(files),res['candidate'],res['scan'])
VERIFY69
```

## Local experiment bodies

The runner prepends the shared variant definitions only to checkout, field and cache. The six programs in the field comparison are bound to their planning commit. The hypothetical observation and reader results are declared in the fixtures.

### variants

```python
from pathlib import Path
import ast,hashlib,sys
def sha(data):return hashlib.sha256(data).hexdigest()
raw=Path(sys.argv[1]).read_bytes()
assert __debug__ and sha(raw)=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
before=raw.decode()
def change(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)
def variants(k):
    s=before
    if 'A' in k:
        i=s.index('def _he_band_one(word):')
        h=s[i:s.index('def _he_band_parts(',i)]
        f=s[s.index('def _he_sing(word):'):s.index('def _he_unit_words(')]
        assert ast.dump(ast.parse(h.replace('_he_band_one','_he_sing')))==ast.dump(ast.parse(f))
        assert s.count('_he_band_one')==2
        s=change(change(s,h,''),'_he_band_one(m.group(0))','_he_sing(m.group(0))')
    if 'C' in k:
        s=change(change(s,'    added:Names=set()\n',''),'      added.add(need)\n','')
    target="          self.observe(refuse,reply.get('observation'))"
    if 'E' in k:
        s=change(s,target,"""          o=reply.get('observation')
          if not (self.direct_result(reply) and reply['step']==self.step==self.max_steps==self.env.count==len(self.step_rows)
          and type(o) is dict and len(o)==2 and o.get('ok') is False and type(o.get('error')) is str):
            self.observe(refuse,o)""")
    if k=='ignore':
        s=change(s,target,"          pass")
    if k=='early':
        s=change(s,target,'          if self.left()>1:'+target.strip())
    compile(s,k,'exec')
    return s.encode()

for name in ['A','C','AC','ACE']:
    data=variants(name)
    print(name,len(data),sha(data))
    (Path('/tmp/oro-f4-v1/v69-study')/('case-'+name+'.py')).write_bytes(data)
```

### size

```python
"""Offline v69 size ablation. Usage: python3 -IB probe.py [frozen agent_v68.py]."""
import ast, hashlib, itertools, json, re, sys, textwrap, types
from pathlib import Path
from unittest.mock import patch

s = Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/oro-f4-v1/v68-plan/case-DOS.py').read_bytes()
sha = lambda b: hashlib.sha256(b).hexdigest()
assert len(s)==899991 and sha(s)=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
s=s.decode()
def span(text,start,end):
    i=text.index(start)
    return text[i:text.index(end,i)]
def only(text,old,new):
    assert text.count(old)==1
    return text.replace(old,new)
def shape(node):
    return ast.dump(node, include_attributes=False)
one=span(s,'def _he_band_one(word):','def _he_band_parts(')
sing=span(s,'def _he_sing(word):','def _he_unit_words(')
assert shape(ast.parse(one.replace('_he_band_one','_he_sing')))==shape(ast.parse(sing))
assert s.count('_he_band_one')==2 and s.index(sing)<s.index('def _he_band_canon(')
def A(text,func='_he_sing'):
    return only(only(text,one,''),'_he_band_one(m.group(0))',func+'(m.group(0))')
first="          if self.payment_recorded(data['observation']):"
second="          elif self.permanent_stock_loss(data['observation']):"
third="          elif self.required_payment_exit(data['observation']):"
old=span(s,first,third)
assert span(s,first,second)[len(first):]==span(s,second,third)[len(second):]
def B(text,join='or'):
    return only(text,old,first[:-1]+' '+join+' '+old.split('elif ',1)[1])
assert A(B(s))==B(A(s))
def payment(text):
    code=span(text,'          if self.payment_recorded(data[',"      if (len(self.step_rows)==getattr(self,'warning_at',None)")
    return ast.parse(textwrap.dedent(code))
p=payment(s).body[0]
q=payment(B(s)).body[0]
assert isinstance(q.test.op,ast.Or) and list(map(shape,q.test.values))==[shape(p.test),shape(p.orelse[0].test)]
assert list(map(shape,q.body))==list(map(shape,p.body))==list(map(shape,p.orelse[0].body))
assert list(map(shape,q.orelse))==list(map(shape,p.orelse[0].orelse))
proxy=types.ModuleType('src.agent.proxy_client')
class NoProxy:
    def __init__(self,*args,**kw): pass
    def __getattr__(self,attr): raise AssertionError(attr)
proxy.ProxyClient=NoProxy
def load(text):
    ns={'__name__':'offline'}
    with patch.dict(sys.modules,{'src.agent.proxy_client':proxy}):
        exec(compile(text,'frozen-candidate','exec'),ns)
    return ns
units=['inches','boxes','washes','classes','glass','ss','xs','lbs','kg','ml','oz','cases','watches','in','s','years','miles','bottles','pcs','x','']
labels=[f'{a} {b}' for a,b in itertools.product(['1–3','2 to 4','12+','over 5','12.5 - 16.3','under 8','9 & up','5/8; 3-7'],units)]+['',None,0,False,'3 boxes, 10–20 inches | 3.5 kg']
def bands(ns):
    class Base:
        def ref_note(self,need): return 'unchanged'
    class Sample(ns['HeBand'],Base):
        def __init__(self,label):
            self.trace=[]
            self.full={'a':{'facts':{'size':label,'other':'blue'}}}
    out=[]
    for label in labels:
        obj=Sample(label)
        need='size: '+str(label)
        out.append((ns['_he_band_canon'](label),ns['_he_band_parts'](label),ns['_he_unit_words'](label),obj.he_band_label(need),obj.ref_note(need)))
        assert not obj.trace
    assert any('the store writes' in x[-1] for x in out)
    return out
# Execute only the affected Runtime.act conditional. Vary predicate values, exceptions and warning eligibility.
scenarios=list(itertools.product([False,True,'raise'],repeat=3))
def outcomes(text):
    code=compile(payment(text),'guard','exec')
    out=[]
    for flags,(same,qty) in itertools.product(scenarios,[(True,1),(False,1),(True,True)]):
        calls=[]
        obj=types.SimpleNamespace(cart_lines={'sku':1},step=3,consent='ok',cart_view={'currency':'USD','cart':[{'qty':qty}]},money='USD',rows={'sku':{'currency':'USD' if same else 'EUR'}})
        def pred(i):
            def check(o):
                assert o=='wire'
                calls.append(i)
                if flags[i]=='raise': raise RuntimeError(i)
                return flags[i]
            return check
        obj.payment_recorded,obj.permanent_stock_loss,obj.required_payment_exit=map(pred,range(3))
        obj.payment_warning=lambda o,**kw:calls.append((o,kw))
        err=None
        try: exec(code,{'self':obj,'data':{'observation':'wire'}})
        except RuntimeError as e: err=e.args
        stale=getattr(obj,'stale_order',None)
        assert stale is not obj.cart_lines
        out.append((calls,stale,getattr(obj,'paid_delivery',None),err))
    return out
def diff(a,b):
    assert len(a)==len(b)
    return sum(i!=j for i,j in zip(a,b))
base_bands=bands(load(s))
base_guards=outcomes(s)
report={'band_cases':len(base_bands),'guard_cases':len(base_guards)}
for k,v in [('base',s),('A',A(s)),('B',B(s)),('AB',B(A(s)))]:
    b=v.encode()
    report[k]=dict(bytes=len(b),free=900000-len(b),sha256=sha(b),band_deltas=diff(base_bands,bands(load(v))),guard_deltas=diff(base_guards,outcomes(v)))
    assert report[k]['band_deltas']==report[k]['guard_deltas']==0
report['bad_singular_deltas']=diff(base_bands,bands(load(A(s,'_singular'))))
report['bad_and_deltas']=diff(base_guards,outcomes(B(s,'and')))
assert report['bad_singular_deltas'] and report['bad_and_deltas']
print(json.dumps(report,indent=2,sort_keys=True))
```

### probe

```python
"""Run python3 -IB probe.py PATH_TO_FROZEN_V68. Real notice methods, fake proxy and reader.
The local store and normalized observations, ranking inputs and preflight are fixtures.
F = unchanged end_episode (work is idle), M = Hx carry_out, U = blindly forwarding
decline_now to hx_decline_note, S = forward only in a narrow proven window.
D decline, W work opportunity, + set_cart, G order gate, B buy request at act,
! fixture refuses a buy request, x rejected edit. These are branch counts only.
"""
import ast, __future__, hashlib, types, json, re
assert __debug__
from types import SimpleNamespace as NS
from pathlib import Path
import sys
p = Path(sys.argv[1])
data = p.read_bytes()
assert hashlib.sha256(data).hexdigest() == 'dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
keep = {
    'HxDeclineNote': 'carry_out hx_decline_note hx_decline_picks',
    'HrNotice': 'hr_snapshot',
    'Ending': 'is_refuse finish cart_holding whole_cart decline_now',
    'Loom': 'end_episode',
    'HrCore': 'gate',
    'Request': 'needs_now',
    'HvBestEffort': 'hv_effort_rank fill_empty_cart hv_effort_fill',
    'CartFill': 'fill_empty_cart cart_stated_fits',
    'Runtime': 'numbered',
}
tree = ast.parse(data)
nodes = []
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name == '_fits_kind':
        nodes.append(node)
    if isinstance(node, ast.ClassDef) and node.name in keep:
        methods = set(keep[node.name].split())
        node.bases = []
        node.body = [f for f in node.body if isinstance(f, ast.FunctionDef) and f.name in methods]
        assert {f.name for f in node.body} == methods
        nodes.append(node)
def _part(f): return f
def _soft_crash(name, exc): raise exc
def _shape(args, *rest): return args
def _clip(obj, n): return str(obj)[:n]
def _buy_args(*args): return {}
HX_CART_NOW = ''
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(p), 'exec',
             flags=__future__.annotations.compiler_flag))
class Store:
    def carry_out(self, calls, index, name, args, *rest):
        result = self.act(name, args)
        if not self.finished:
            self.observe(name, result['observation'])
        return ''
class T(HxDeclineNote, Ending, Loom, HrNotice, HvBestEffort, CartFill, Runtime, HrCore, Request, Store):
    def __init__(self, mode, case, remaining):
        self.mode, self.case, self.total = mode, case, remaining + 1
        self.limits = NS(swap_few=6, gate_steps=2, fill_cart_keep=3,
                         again_calls=1, spend_hard=1, blind_buy_steps=2)
        self.finished = self.broke = self.cancelled = self.no_credit = False
        self.by_measure = self.per_item = self.bound = self.cheapest = False
        self.cart_touched = False
        self.recent_view = self.priced_cap = self.numeric_cap = True
        self.buy_tool, self.cart_tool = 'buy', 'edit'
        self.roles, self.schemas, self.brief = {'refuse': 'end'}, {}, {}
        self.step = self.buys = self.version = self.loop_calls = 0
        self.trace, self.chat, self.notes = [], [], []
        self.prior_edits, self.dropped, self.gone, self.unavailable = set(), set(), set(), set()
        self.pending, self.stale = case == 'process', case == 'stale'
        self.budget = 9 if case == 'raise' else 30
        self.items = [NS(qty=1, musts=['large'], told=[], dropped=set())
                      for _ in range(2 if case in ('partial','pair') else 1)]
        if case != 'raise': self.items[0].told.append('blue')
        if case == 'silent': self.items[0].musts.append('material')
        if case == 'missing': self.items[0].told.append('material')
        self.cart_lines = {'old': 1} if case in ('partial','filled') else {}
        self.full = {'item1', 'item2'}
        self.log = ''
    def left(self): return self.total - self.step
    def cart_ids(self): return list(self.cart_lines)
    def held_units(self, i): return self.cart_lines.get(i)
    def fixed_conflict(self): return self.case == 'filled'
    def can_refuse(self): return True
    def fill_short_cart(self): return False
    def aside(self): return ''
    def work(self, *_): self.log += 'W'
    def quiet(self, name, args): return args
    def show(self, obs): return str(obs)
    def gate(self, stage):
        if stage == 'order': self.log += 'G'
        return super().gate(stage)
    def stopped(self): return self.cancelled
    def choice_ready(self): return not self.pending
    def gate_due(self, stage): return False
    def basket_ready(self): return self.case != 'filled'
    def act(self, name, args):
        assert self.left() > 0
        if name == 'buy':
            self.log += 'B'
            if self.case in ('process','cancel','filled','stale'):
                self.log += '!'
                return None
            self.finished = True
        else:
            self.log += 'D'
            self.finished = self.case == 'accepted'
        self.step += 1
        return {'finished': self.finished, 'observation': self.case}
    def observe(self, name, obs):
        if self.version or obs == 'unchanged': return ''
        self.notes.append(obs)
        self.version += 1
        if obs == 'raise': self.budget = 15
        elif obs != 'same': self.items[0].dropped.add('blue')
        if obs == 'replace': self.items[0].told.append('red')
        if obs == 'cancel': self.cancelled = True
        if obs == 'over': self.budget = 8
        if obs == 'sold': self.unavailable.add('item1')
        return ''
    def know_prices(self): return True
    def price_of(self, i): return 10
    def buyable(self, i): return i not in self.unavailable
    def named_ids(self, n): return ['item'+str(n)] if self.version else []
    def field_conflict(self, i, flags): return False
    def hr_line_report(self, i, n):
        return [('(item name)', True, 'met')] + [
            (need, need in self.items[n-1].told, 'unknown' if need == 'material' else 'met')
            for owner, need in self.needs_now() if owner == n]
    def hr_name_verdict(self, i, n): return 'met'
    def stated_fit(self, n, skip):
        return next((i for i in self.named_ids(n) if self.buyable(i) and i not in skip
                     and all(v == 'met' for _, _, v in self.hr_line_report(i, n))), None)
    def cart_calls(self, picks, faults): return list(picks)
    def set_cart(self, picks, reserve):
        assert self.left() >= len(picks) + reserve
        self.log += '+' * len(picks)
        self.step += len(picks)
        if self.case == 'edit_fail':
            self.log += 'x'
            return False
        self.cart_lines.update(picks)
        return True
    def cart_text(self): return str(self.cart_lines)
    def decline_now(self, refuse):
        if self.mode == 'F':
            return super().decline_now(refuse)
        snap, step = self.hr_snapshot(), self.step
        result = super().decline_now(refuse)
        if self.finished or not result or snap['lines'] or self.cart_lines:
            return result
        if self.mode == 'S':
            # Fixture flags stand for an independent permission and proof check.
            if (self.stopped() or not self.choice_ready() or self.stale or
                self.left() >= len(self.items) + self.limits.fill_cart_keep or
                self.left() < len(self.items) + self.limits.gate_steps or
                getattr(self,'hx_decline_noted',False)):
                return result
            picks = self.hx_decline_picks()
            if not picks or any(v != 'met' for n, i in enumerate(picks, 1)
                                for _,_,v in self.hr_line_report(i,n)):
                return result
        self.hx_decline_note(snap, step)
        return result
    def run(self):
        if self.mode == 'M':
            self.carry_out([], 0, 'end', {}, None, False, False, False, False, [])
        else:
            self.end_episode()
        return self.log


proxy=types.ModuleType('src.agent.proxy_client')
proxy.ProxyClient=type('Offline',(),{'__init__':lambda self,**kw:None})
sys.modules[proxy.__name__]=proxy
lo,hi='height: at least 5 cm','height: at most 12 cm'
new='height: at most 15 cm'
first='You can ignore the twelve centimetre upper limit now.'
again='I no longer need that maximum of twelve centimetres.'
restore='Actually the twelve centimetre ceiling applies again.'
def init(m,seed):
    h=m.Heron(dict(environment=dict(binding={},policy_view=dict(query='Buy a planter',max_steps=24,tools=[]))))
    h.items=[m.Item('planter','planter',1,list(seed))]
    h.brief={}
    h.roles={'refuse':'end','buy':'buy'}
    h.budget=30
    def forbidden(*args,**kwargs):raise SystemExit('unexpected model call')
    h.think=forbidden
    return h
def active(h):
    return [s for n,s in h.needs_now() if n==1]
class Joined(T):
    # Feed the exact live ledger into the previous order fixture.
    # A 3 cm option violates the lower bound. No inference or real order.
    def __init__(self,mode,h,cm):
        super().__init__(mode,'drop',3)
        self.h=h
        self.cm=cm
        self.items=h.items
        self.version=h.version
        self.notes=h.notes
        self.applied=False
    def observe(self,name,obs):
        if not self.applied:
            note(self.h,again,hi)
            self.version=self.h.version
            self.applied=True
        return ''
    def hr_line_report(self,i,n):
        return [('(item name)',True,'met')]+[(s,True,'met' if
          (s==lo and self.cm>=5 or s==hi and self.cm<=12) else 'miss') for _,s in self.needs_now()]
    def named_ids(self,n):return ['item1']
# 0 = base. K = numeric key. P = narrower evidence for refusing fallback and
# effective drop reporting. R = additionally allow matching text after a restoration.
def load(arm):
    src=data.decode()
    def inject(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src=src.replace(old,new)
    if arm in ('clean','Z'):
        inject('    added:Names=set()\n','')
        inject('      added.add(need)\n','')
    if arm in ('Z','Z0'):
        line='      item.dropped.extend(hit or [target])\n'
        inject(line,'      if live or item.dropped!=[target]:\n  '+line)
    if arm in ('K','P','R'):
        header="""    def key(s):
      m=re.fullmatch(r'([^:]+): (minimum|at least|maximum|at most|up to|no more than|no less than) ([0-9]+(?:[.][0-9]+)?) ?([a-zA-Z]*)',s)
      return m and (m[1],m[2] in ('minimum','at least','no less than'),m[3],m[4])
"""
        if arm in ('P','R'):
            header=header.replace("m[3],m[4]", "(m[3].rstrip('0').rstrip('.') if '.' in m[3] else m[3]),m[4]")
            header+='    applied=[]\n'
            inject('    return drops\n  @_soft', '    return applied\n  @_soft')
        if arm=='R':
            header+="    seen=self.__dict__.setdefault('_prior_withdrawals',{})\n"
        inject('    for entry in drops:\n      number=',header+'    for entry in drops:\n      number=')
        anchor='      hit=[m for m in live if m==target]\n'
        patch="""      if not hit and (k:=key(target)):
        hit=[m for m in live if key(m)==k]
        if not hit and any(key(m)==k for m in item.dropped):
"""
        if arm=='K':
            patch+='          continue\n'
        else:
            patch+="""          if all((t:=key(m)) and t[0]==k[0] and (t[1]!=k[1] or t[3]==k[3]) for m in live if _words(m.split(':')[0])==_words(k[0])):continue
      applied.append(entry)
"""
        inject(anchor,anchor+patch)
        if arm=='R':
            anchor='      item.dropped.extend(hit or [target])\n'
            inject(anchor,anchor+"""      if len(lines)==len(drops)==len(hit)==1 and not adds and (k:=key(hit[0])):
        seen.setdefault((number,k),set()).update(lines)
""")
            anchor="      need=str(entry['need']).strip()\n      if need in item.dropped:\n"
            inject(anchor,anchor.replace('      if need in item.dropped:',"""      if k:=key(need):
        self.heard.difference_update(seen.pop((self.entry_item(entry),k),()))
      if need in item.dropped:"""))
    m=types.ModuleType('v68_test')
    exec(compile(src,str(p),'exec'),vars(m))
    return m, len(src.encode()), hashlib.sha256(src.encode()).hexdigest()

def note(h,said,drop=None,add=None,owner=1,route='observe',summary=None,extras=None):
    proposal=dict(kind='change')
    for k,target in [('drop',drop),('add',add)]:
        if target:proposal[k]=[dict(item=owner,need=target)]
    if summary:proposal['summary']=summary
    if extras:proposal.update(extras)
    calls=[]
    def read(key,*args,**kwargs):
        assert key=='note',key
        calls.append(key)
        return proposal
    h.ask=read
    receipt=dict(refusal=[said])
    if route=='observe': h.observe('end',receipt)
    else:
        job=NS(name='end',args={},seen=receipt,reply={'finished':False},text='')
        h.hr_carry_notes(job)
    assert not [r for r in h.trace if r.get('kind')=='soft_crash']
    return dict(live=h.needs_now(), version=h.version, calls=len(calls),
        dropped=[i.dropped[:] for i in h.items], notes=h.notes[:], queued=h.queued[:])

def run(arm):
    m,size,sha=load(arm)
    cases={}
    def one(name,actions,expected,seed=(lo,hi),owner=1):
        outcomes={}
        for route in ('observe','carry'):
            h=init(m,seed)
            if owner==2:
                h.items.insert(0,m.Item('box','box',1,[lo,hi]))
            steps=[]
            for j,(args,live) in enumerate(zip(actions,expected,strict=True)):
                row=note(h,*args,owner=owner,route=route)
                row['correct']=row['live']==([(1,lo),(1,hi)] if owner==2 else [])+[(owner,s) for s in live]
                steps.append(row)
            outcomes[route]=steps
        assert [{k:v for k,v in x.items() if k!='queued'} for x in outcomes['observe']]==[
            {k:v for k,v in x.items() if k!='queued'} for x in outcomes['carry']]
        cases[name]=dict(correct=all(r['correct'] for r in outcomes['observe']),expected=expected,
            steps=outcomes['observe'],carry_queued=[len(r['queued']) for r in outcomes['carry']])
    a,b,c=(first,hi),(again,hi),(restore,None,hi)
    alias='height: maximum 12 cm'
    replace=('Replace the twelve centimetre upper limit with a fifteen centimetre maximum.',hi,new)
    one('one',[a],[[lo]])
    one('same',[a,a],[[lo],[lo]])
    one('rephrase',[a,b],[[lo],[lo]])
    one('reversed',[a,b],[[lo],[lo]],(hi,lo))
    one('reassert-rephrase',[a,c,b],[[lo],[lo,hi],[lo]])
    one('reassert-same',[a,c,a],[[lo],[lo,hi],[lo]])
    one('alias',[a,(again,alias)],[[lo],[lo]])
    one('replace-replay',[replace,b],[[lo,new],[lo,new]])
    one('other-bound',[a,('The five centimetre minimum can go too.',lo)],[[lo],[]])
    one('single-then-restore',[a,b,c],[[],[],[hi]],(hi,))
    one('generic-after-restore',[('Ignore the height requirement on this item.', 'height'),
            ('Set a maximum height of twelve centimetres.',None,hi),
            ('Any height is now okay for this item.','height')],[[],[hi],[]],('height',))
    one('restored-alias',[a,(restore,None,alias),b],[[],[alias],[]],(hi,))
    one('new-value',[a,('Now please use a fifteen centimetre maximum.',None,new),
        ('Remove only the new fifteen centimetre maximum.',new)],[[lo],[lo,new],[lo]])
    assert len(cases)==13
    core=list(cases)
    one('delayed-old-copy',[a,c,a],[[lo],[lo,hi],[lo,hi]])
    one('second-owner',[a,b],[[lo],[lo]],owner=2)
    one('same-property-alias-live',[a,(restore,None,alias),b],[[lo],[lo,alias],[lo]])
    one('first-withdrawal-with-alias',[(first,alias)],[[lo]])
    one('larger-sibling',[a,b],[[new],[new]],(new,hi))
    one('repeated-minimum',[('Forget the original five centimetre minimum.',lo),
        ('The minimum of five centimetres no longer applies.','height: minimum 5 cm')],[[hi],[hi]])
    one('different-field',[a,b],[['width: at most 12 cm'],['width: at most 12 cm']],(hi,'width: at most 12 cm'))
    for tag,x in [('rescaled','height: at most 0.12 m'),('decimal','height: at most 12.0 cm'),
                  ('spelled','height: no higher than 12 cm'),('converted','height: at most 120 mm')]:
        one(tag+'-restore',[a,(restore,None,x),b],[[],[x],[]],(hi,))
    for tag,x in [('strict','height: under 12 cm'),('text','height: suitable for the existing shelf'),
                  ('other-unit','height: at most 12 mm'),('other-scale','height: at most 0.15 m')]:
        one(tag+'-sibling',[a,b],[[x],[x]],(hi,x))
    for prop,unit in [('weight','kg'),('capacity','mL'),('speed','Mbps'),('price','USD'),('quantity','')]:
        left=(prop+': at least 3 '+unit).rstrip()
        right=(prop+': at most 9 '+unit).rstrip()
        off=('Please waive the '+prop+' upper limit of 9 '+unit+'.',right)
        again2=('The '+prop+' maximum of 9 '+unit+' is no longer needed.',right.replace('at most','maximum'))
        one(prop,[off,again2],[[left],[left]],(left,right))
    one('reader-wrong-bound',[a,('The five centimetre minimum can go too.',hi)],[[lo],[]])
    # Independent state checks. Cheaper-search caches and note summary are observable
    # even when an empty effective change should not alter a requirement.
    side={}
    for summary in [None,'The 12 cm ceiling was removed.']:
        for route in ['observe','carry']:
            h=init(m,[lo,hi])
            note(h,*a,route=route)
            h.brief['pick']='cheapest'
            h.cheaper_marks={'cached'}
            h.wider_held=True
            s=note(h,*b,route=route,summary=summary)
            side[route+('/summary' if summary else '/no-summary')]=dict(state=s,
                marks=sorted(h.cheaper_marks),held=h.wider_held,cheapest=h.cheapest)
    h=init(m,[lo,hi])
    note(h,*a)
    s=note(h,'The ceiling is still waived and the total budget is now 44.',hi,extras={'budget':44})
    assert h.budget==44 and h.version==2
    side['budget']=dict(state=s,budget=h.budget)
    h=init(m,[lo,hi])
    s=note(h,first,extras={'drop':[{'item':1,'need':hi}]*2})
    side['duplicate-in-one']=dict(state=s)
    for target in ['name','wish']:
        h=init(m,[hi])
        note(h,*a)
        h.items[0].name='red planter'
        h.brief['wishes']=['elegant']
        h.ask_dropped=lambda *args: {'name_words':['red']} if target=='name' else {'wishes':['elegant']}
        text='You can drop the red color of the planter now.' if target=='name' else 'The elegant styling is no longer necessary for this planter.'
        # Deliberately wrong initial target, then valid secondary reader.
        row=note(h,text,hi)
        side[target]=dict(state=row,name=h.items[0].name,wishes=h.brief['wishes'])
    q={}
    for owner in (1,2):
        for phrase in ('Ignore just the maximum height of the planter.',
                       'Ignore all height requirements of the planter.'):
            h=init(m,(lo,hi))
            if owner==2:
                h.items.insert(0,m.Item('box','box',1,[lo,hi]))
            h.he_drop_said=[phrase]
            proposed={'drop':[{'item':owner,'property':'height'}]}
            h.take_heard(h.check_heard([(owner,'Which height limits?',phrase)],phrase,proposed),[])
            assert not [r for r in h.trace if r.get('kind')=='soft_crash']
            assert owner==1 or active(h)==[lo,hi]
            preserved=[s for n,s in h.needs_now() if n==owner]
            q[str(owner)+'/'+phrase]=dict(live=preserved,correct=preserved==([lo] if 'just' in phrase else []))
    joined={}
    for cm in [3,8]:
        for mode in 'MFUS':
            h=init(m,[lo,hi])
            note(h,first,hi)
            assert active(h)==[lo]
            t=Joined(mode,h,cm)
            trace=t.run()
            joined[f'{cm}/{mode}']=dict(trace=trace,live=active(h))
    # Give a restored 12 cm requirement a terminal opportunity after two withdrawals.
    # G is reached before a new observation, for this reason observe remains idle.
    class Restored(Joined):
        def observe(self,name,obs): return ''
    for route in ['observe','carry']:
        for cm in [8,15]:
            h=init(m,[hi])
            for args in (a,b,c):note(h,*args,route=route)
            t=Restored('F',h,cm)
            trace=t.run()
            joined[f'restored/{route}/{cm}']=dict(trace=trace,live=active(h))
    isolation={}
    for route in ['observe','carry']:
        for tag,extra,restore_target in [('duplicate',b,hi),('third',b,hi),('restored-alias',b,alias),
                   ('different-drop',(again,alias),hi),('one-then-restore',None,hi)]:
            h=init(m,[hi])
            seq=[a]+([extra]*(2 if tag=='third' else 1) if extra else [])+[(restore,None,restore_target)]
            records=[note(h,*args,route=route) for args in seq]
            isolation[route+'/'+tag]=dict(states=records,valid=active(h)==[restore_target])
    return dict(isolation=isolation,bytes=size,delta=size-len(data),sha=sha,core=core,cases=cases,questions=q,joined=joined,side=side)
out={arm:run(arm) for arm in ['base','clean','Z0','Z','K','P','R']}
for arm,r in out.items():
    fail=lambda row:{n for n,s in row['cases'].items() if not s['correct']}
    base=fail(out['base'])
    bad=fail(r)
    old=set(r['core'])
    r['summary']=dict(core_pass=13-len(bad&old),extended_pass=len(r['cases'])-13-len(bad-old),
        gains=sorted(base-bad),losses=sorted(bad-base),core_fail=sorted(bad&old),extended_fail=sorted(bad-old))
    print(arm,r['bytes'],r['summary'],file=sys.stderr)
    print({k:v['trace'] for k,v in r['joined'].items()},file=sys.stderr)
    print('name/wish',r['side']['name']['name'],r['side']['wish']['wishes'],file=sys.stderr)
for name in ['cases','questions','joined','side','isolation']:
    assert out['base'][name]==out['clean'][name] and out['Z0'][name]==out['Z'][name]
for arm,r in out.items():
    assert sum(x['correct'] for x in r['questions'].values())==2
    named=(r['side']['name']['name']=='planter' and not r['side']['wish']['wishes'])
    assert named==(arm not in ('K','P','R')),(arm,r['side']['name'],r['side']['wish'])
    assert r['side']['observe/no-summary']['cheapest']
    for route in ['observe','carry']:
        assert r['joined'][f'restored/{route}/8']['trace']=='+GB'
        assert ('B' in r['joined'][f'restored/{route}/15']['trace'])==(arm in ('base','clean'))
    if arm=='Z':
        for name,rw in r['isolation'].items():
            assert rw['valid'],name
            for before,after in zip(out['base']['isolation'][name]['states'],rw['states'],strict=True):
                for key in ('version','calls','notes','queued'):assert before[key]==after[key],(name,key)
        for name,case in r['cases'].items():
            if name!='single-then-restore':
                assert case==out['base']['cases'][name],name
        for name,trace in r['joined'].items():
            if not name.startswith('restored/'):assert trace==out['base']['joined'][name]
        assert r['side']==out['base']['side'] and r['questions']==out['base']['questions']
assert [r['summary']['core_pass'] for r in out.values()]==[7,7,8,8,12,12,13]
assert [r['summary']['extended_pass'] for r in out.values()]==[7,7,7,7,16,16,15]
assert [r['bytes'] for r in out.values()]==[899991,899947,900034,899990,900390,900607,900903]
print(json.dumps(out,sort_keys=True,separators=(',',':')))
```

### counter

```python
"""Run next to probe.py with the same argument. The final A or B can be new or stale."""
from pathlib import Path
import hashlib
src=Path(__file__).with_name('probe.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='aca643ac4b5354c6e5da1bc99cac740584b98f1dfcd7939de20d7faf0be89dec'
exec(compile(src.decode().split('out={arm:run(arm)',1)[0], 'probe-prefix.py','exec'))
class End(Joined):
    def observe(self,name,obs): return ''
rows={}
for arm in ['base','Z','K','P','R']:
    m,_,_=load(arm)
    rows[arm]={}
    for route in ['observe','carry']:
        for last in [first,again,'There is no maximum of twelve centimetres anymore.']:
            tag='A' if last==first else 'B' if last==again else 'D'
            h=init(m,[hi])
            seq=[(first,hi),(again,hi),(restore,None,hi),(last,hi)]
            steps=[note(h,*args,route=route) for args in seq]
            traces={str(cm):End('F',h,cm).run() for cm in [8,15]}
            rows[arm][route+'/'+tag]=dict(live=[[s for _,s in step['live']] for step in steps],
                calls=[s['calls'] for s in steps],versions=[s['version'] for s in steps],
                traces=traces,accept_if_new='B' in traces['15'],hold_if_stale='B' not in traces['15'])
            assert traces['8']=='+GB'
        for tag in 'ABD':
            result=rows[arm][route+'/'+tag]
            assert result['accept_if_new']==(arm=='base' or tag=='D' or (arm=='R' and tag=='A')),(arm,route,tag,result)
    assert all(rows[arm]['observe/'+t]==rows[arm]['carry/'+t] for t in 'ABD')
print(json.dumps(rows,sort_keys=True,indent=2))
```

### extra

```python
"""Run python3 -IB probe.py V67 V68 DISTRIBUTION DISPOSABLE_AC. No network or provider."""
import hashlib,json,sys,types
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
assert __debug__ and len(sys.argv)==5
pins=['c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284',
      'dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce',
      'dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce',
      '0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2']
proxy=types.ModuleType('src.agent.proxy_client')
proxy.ProxyClient=type('Offline',(),{'__init__':lambda self,**kw: None})
sys.modules[proxy.__name__]=proxy
def sha(data): return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())
def hard_stop(*a,**kw):raise SystemExit('unexpected model call')
def load(path,pin):
    src=Path(path).read_bytes()
    assert sha(src)==pin
    m=types.ModuleType('lab')
    exec(compile(src,path,'exec'),vars(m))
    return m,len(src)
def target(n,t):return dict(item=n,need=t)
def prop(n,t):return dict(item=n,property=t)
def events(h,kind,proposal,calls):
    def ask(key,prompt,*args,**kw):
        assert key==kind,key
        visible=prompt.rsplit('THE NOTE:\n',1)[-1] if key=='note' else prompt.rsplit('QUESTIONS AND ANSWERS:\n',1)[-1]
        calls.append(dict(kind=key,visible=visible,answer=deepcopy(proposal)))
        return deepcopy(proposal)
    h.ask=ask
def snapshot(h):
    return [[s for n,s in h.needs_now() if n==owner] for owner in [1,2]]
def delta(actual,expected):
    return [dict(item=i,missing=[s for s in e if s not in a],extra=[s for s in a if s not in e])
            for i,(a,e) in enumerate(zip(actual,expected),1) if sorted(a)!=sorted(e)]
def trial(m):
    rows={}
    def setup(names,seed):
        h=m.Heron(dict(environment=dict(binding={},policy_view=dict(
            query='Buy a '+' and a '.join(names),max_steps=24,tools=[]))))
        h.items=[m.Item(n,n,1,needs[:]) for n,needs in zip(names,seed)]
        h.roles={'refuse':'end','buy':'buy','ask':'say'}
        h.brief={}
        h.think=hard_stop
        h.judges=lambda:[]
        h.ask_mode='lists'
        h.msg_limit=4
        h.msg_used=1
        h.held=0
        h.follow_up=[]
        assert snapshot(h)==seed
        return h
    def save(name,path,names,seed,steps,focus,band=None):
        first=next((i for i,s in enumerate(steps,1) if s['difference']),None)
        control=3-focus
        rows[name]=dict(path=path,products=names,start=seed,focus=focus,steps=steps,
            first_wrong=first,other_as_expected=all(not any(d['item']==control for d in s['difference']) for s in steps),
            other_unchanged=all(s['live'][control-1]==seed[control-1] for s in steps),band=band)
    def survey(name,names,seed,n,labels,answer,parsed,expected,band=None):
        h=setup(names,seed)
        h.set_lanes({1:labels[:],2:labels[:]})
        question='For the '+names[n-1]+', what do you require for '+' and '.join(labels)+'?'
        calls=[]
        events(h,'hear',parsed,calls)
        told=[]
        h.finish_ask(n,labels,False,[(n,question,answer)],told)
        assert len(calls)==1 and answer in calls[0]['visible']
        assert not any(t.get('kind')=='soft_crash' for t in h.trace)
        live=snapshot(h)
        step=dict(question=question,response=answer,reader=calls,expected=expected,live=live,
            difference=delta(live,expected),written=told,
            corrected=[dict(before=t['heard'],after=t['now']) for t in h.trace if t.get('kind')=='heard_letters'],
            field_done=sorted([owner,sorted(label)] for owner,label in h.field_done))
        check=None
        if band:
            need,key,value,expected_label=band
            h.full={'a':dict(attributes={key:value,'material':'steel'})}
            found=h.he_band_label(need)
            check=dict(need=need,listing=value,recognized=found,expected=expected_label)
            assert found==expected_label,check
        save(name,'finish_ask',names,seed,[step],n,check)
    def delivery(name,names,seed,n,steps):
        h=setup(names,seed)
        results=[]
        for via,receipt,proposal,expected in steps:
            calls=[]
            events(h,'note',dict(kind='change',**proposal),calls)
            if via=='observe':
                h.observe('end',receipt)
            else:
                assert via=='carry'
                h.hr_carry_notes(SimpleNamespace(name='end',args={},seen=receipt,reply={'finished':False},text=''))
            assert not any(t.get('kind')=='soft_crash' for t in h.trace)
            live=snapshot(h)
            results.append(dict(path=via,response=receipt,reader=calls,proposal_if_reached=proposal,expected=expected,
                live=live,difference=delta(live,expected),revision=h.version,dropped=[i.dropped[:] for i in h.items]))
        save(name,'notice',names,seed,results,n)
    # Both owners have the same limits and a separate restriction.
    w1,w2='width: at least 21 cm','width: at most 39 cm'
    bag=['suitcase','cooler']
    seed=[[w1,w2,'finish: matte'],[w1,w2,'finish: glossy']]
    for name,n,first,drop,remain in [
        ('q-max',1,'Ignore only the maximum width.',True,[w1]),
        ('q-min',2,'Remove the lower width limit only.',True,[w2]),
        ('q-all',2,'Drop all of the width requirements.',True,[]),
        ('q-free',1,'Keep both width limits as they are.',False,[w1,w2])]:
        answer='For the '+bag[n-1]+': '+first+'\nAny strap color is fine.'
        parsed={'free':[prop(n,'strap color')]}
        if drop: parsed['drop']=[prop(n,'width')]
        expected=deepcopy(seed)
        expected[n-1]=remain+seed[n-1][2:]
        survey(name,bag,seed,n,['width','strap color'],answer,parsed,expected)
    for name,v,unit in [('q-same-amount',2,'L'),('q-different-amount',3,'L'),('q-different-unit',2,'qt')]:
        limit='capacity: at most 2 L'
        other=f'capacity: at least {v} {unit}'
        survey(name,['kettle','pitcher'],[['finish: matte'],['finish: steel']],1,['capacity','color'],
            f'For the kettle, 2 L is the upper limit.\nThe pitcher must hold at least {v} {unit}.',
            dict(needs=[target(1,limit),target(2,other)]),[['finish: matte',limit],['finish: steel',other]])
    survey('q-axis-collision',['cabinet','printer'],[[],['depth: at most 20 cm']],1,['depth','width'],
        'For the cabinet, 20 cm is the maximum depth.\nI need at least 20 cm of width.',
        dict(needs=[target(1,'depth: at most 20 cm'),target(1,'width: at least 20 cm')]),
        [['depth: at most 20 cm','width: at least 20 cm'],['depth: at most 20 cm']])
    survey('q-reader-corrected',['fan','lamp'],[['power: at least 30 W'],[]],2,['power','finish'],
        'The lamp must use at most 30 W.\nAny finish is fine.',
        dict(needs=[target(2,'power: at least 30 W')],free=[prop(2,'finish')]),
        [['power: at least 30 W'],['power: at most 30 W']])
    survey('q-incomplete-owner',['fan','lamp'],[['finish: matte'],['finish: cream']],2,['power','brand'],
        'The lamp needs at most 30 W.\nKeep the fan unchanged.',
        dict(needs=[dict(need='power: at most 30 W')]),[['finish: matte'],['finish: cream','power: at most 30 W']])
    need='length: 6-9 inches'
    survey('q-listing-band',['bracelet','cable'],[[],['length: at least 9 inches']],1,['length','style'],
        'Pick the bracelet marked 6-9 inches.\nThe style is up to you.',
        dict(needs=[target(1,need)],free=[prop(1,'style')]),[[need],['length: at least 9 inches']],
        (need,'length','6 to 9 inch','6 to 9 inch'))
    # Same language in different receipt shapes. Exactly five words trigger
    # distinct extraction rules for top-level values and nested values.
    short='Remove the suitcase width maximum.'
    long='Please remove the suitcase width maximum.'
    for name,via,receipt in [
        ('n-flat','observe',dict(refusal=short)),
        ('n-list','carry',dict(refusal=[short])),
        ('n-nested-five','observe',dict(refusal=dict(reason=short))),
        ('n-nested-six','carry',dict(refusal=dict(reason=long))),
        ('n-short','carry',dict(refusal=['Remove suitcase width maximum.']))]:
        delivery(name,bag,seed,1,[(via,receipt,dict(drop=[target(1,w2)]),[[w1,'finish: matte'],seed[1]])])
    newer='width: at most 45 cm'
    delivery('n-replace-then-restate',bag,seed,2,[
        ('observe',dict(notice=['The cooler can now be up to 45 cm wide instead of 39 cm.']),
         dict(drop=[target(2,w2)],add=[target(2,newer)]),[seed[0],[w1,'finish: glossy',newer]]),
        ('carry',dict(notice='The old 39 cm ceiling no longer applies to the cooler.'),
         dict(drop=[target(2,w2)]),[seed[0],[w1,'finish: glossy',newer]])])
    finish=['surface: matte','surface: washable']
    delivery('n-text-sibling',['mug','tray'],[finish,finish],1,[
        ('carry',dict(note='The mug no longer needs a washable surface.'),dict(drop=[target(1,finish[1])]),[[finish[0]],finish]),
        ('observe',dict(notice=['Washability is not required on that mug anymore.']),dict(drop=[target(1,finish[1])]),[[finish[0]],finish])])
    delivery('n-same-text',bag,seed,1,[
        ('observe',dict(note=long),dict(drop=[target(1,w2)]),[[w1,'finish: matte'],seed[1]]),
        ('carry',dict(messages=[long]),dict(drop=[target(1,w2)]),[[w1,'finish: matte'],seed[1]])])
    return rows
res={}
record=None
for tag,path,pin in zip(('v67','v68','dist','AC'),sys.argv[1:],pins,strict=True):
    m,size=load(path,pin)
    records=trial(m)
    res[tag]=dict(bytes=size,sha=pin,records_sha=digest(records))
    if record is None: record=records
    assert record==records,tag
assert len(record)==19
summary={}
for path in ('finish_ask','notice'):
    names=[k for k,r in record.items() if r['path']==path]
    summary[path]=dict(total=len(names),wrong={k:record[k]['first_wrong'] for k in names if record[k]['first_wrong']})
summary['other_as_expected']=sum(r['other_as_expected'] for r in record.values())
summary['other_unchanged']=sum(r['other_unchanged'] for r in record.values())
assert summary['other_as_expected']==19 and summary['other_unchanged']==16
assert summary['finish_ask']['wrong']=={k:1 for k in (
    'q-min','q-max','q-same-amount','q-axis-collision','q-incomplete-owner')}
assert summary['notice']['wrong']=={'n-short':1,'n-nested-five':1,'n-replace-then-restate':2,'n-text-sibling':2}
assert digest(record)=='f43ecc2dd30b2d2602349ad8338ed6cfa392b1211d043b8232f7d36a7729778d'
print(json.dumps(dict(builds=res,summary=summary,records=record),sort_keys=True,indent=2))
```

### limits

```python
"""Run next to the frozen probe.py with the same four arguments. No provider or store."""
from pathlib import Path
import hashlib
frozen=Path(__file__).with_name('probe.py').read_bytes()
assert hashlib.sha256(frozen).hexdigest()=='7db5b5d75d0e2cf35c614153583d445d211b8f844b4205942bcbcd3ab489d072'
prefix=frozen.decode().split('\nres={}\n',1)[0]+'\n'
assert prefix.count('    return rows\n')==1
more=r'''
    def numeric(tag,names,labels,answer,parsed,expected):
        survey('x-'+tag,names,[[],[]],1,labels,answer,
               dict(needs=[target(n,t) for n,ss in enumerate(parsed,1) for t in ss]),expected)
    pots=['kettle','pitcher']
    axes=['cabinet','printer']
    labels=['capacity','finish']
    high='capacity: at most 2 L'
    low='capacity: at least 2 L'
    same='The kettle must hold at most 2 L.\nThe pitcher should also hold at most 2 L.'
    numeric('owners-correct',pots,labels,same,[[high],[high]],[[high],[high]])
    numeric('owners-one-wrong',pots,labels,same,[[low],[high]],[[high],[high]])
    numeric('owners-both-wrong',pots,labels,same,[[low],[low]],[[high],[high]])
    opposite='The kettle must hold at most 2 L.\nThe pitcher must hold at least 2 L.'
    numeric('owners-opposite',pots,labels,opposite,[[high],[low]],[[high],[low]])
    numeric('owners-opposite-wrong',pots,labels,opposite,[[low],[low]],[[high],[low]])
    linked="The kettle's maximum is the same quantity as the pitcher's minimum.\nThe pitcher must hold at least 2 L."
    numeric('shared-by-reference',pots,labels,linked,[[high],[low]],[[high],[low]])
    sides=['depth','width']
    da,db='depth: at most 20 cm','depth: at least 20 cm'
    wa,wb='width: at most 20 cm','width: at least 20 cm'
    pair='For the cabinet I need at most 20 cm of depth.\nIts width must be at most 20 cm too.'
    numeric('axes-correct',axes,sides,pair,[[da,wa],[]],[[da,wa],[]])
    numeric('axes-wrong',axes,sides,pair,[[db,wa],[]],[[da,wa],[]])
    exact='The cabinet depth must be at most 20 cm.\nIts width must be exactly 20 cm.'
    numeric('axes-exact',axes,sides,exact,[[da,'width: 20 cm'],[]],[[da,'width: 20 cm'],[]])
    opposite_axes='The cabinet depth cannot exceed 20 cm.\nIts width must be at least 20 cm.'
    numeric('axes-opposite-wrong',axes,sides,opposite_axes,[[db,wb],[]],[[da,wb],[]])
    repeat='For the kettle I need at most 2 L.\nFor the kettle I need at most 2 L.'
    numeric('repeat-correct',pots,labels,repeat,[[high],[]],[[high],[]])
    numeric('repeat-wrong',pots,labels,repeat,[[low],[]],[[high],[]])
    named='For the kettle I want at most 2 L.\nThat 2 L limit matters to me.'
    numeric('repeat-by-reference',pots,labels,named,[[low],[]],[[high],[]])
    numeric('same-number-different-unit',pots,labels,
            'The kettle must hold at most 2 L.\nThe pitcher must hold at least 2 qt.',
            [[low],['capacity: at least 2 qt']],[[high],['capacity: at least 2 qt']])
'''
exec(compile(prefix.replace('    return rows\n',more+'    return rows\n'), 'pinned-extra-prefix.py','exec'))
def variant(path,pin,arm):
    src=Path(path).read_bytes()
    assert sha(src)==pin
    s=src.decode()
    original='  said=_limits_said(replies,amount)\n'
    assert s.count(original)==1
    if arm=='hold':
        s=s.replace(original,"  if sum(_amounts(r).count(amount) for r in replies)>1:return ''\n"+original)
    if arm=='off':
        old="fixed=_reply_limit(str(entry['need']).strip(),replies)"
        assert s.count(old)==1
        s=s.replace(old,"fixed=''")
    m=types.ModuleType('disposable')
    exec(compile(s,path,'exec'),vars(m))
    return m,dict(size=len(s.encode()),delta=len(s.encode())-len(src),sha=sha(s.encode()))
report=dict(sources={},arms={},added={})
reference={}
for tag,path,pin in zip(('v67','v68','dist','AC'),sys.argv[1:],pins,strict=True):
    builds=report['sources'][tag]={}
    for arm in ['base','hold','off']:
        m,builds[arm]=variant(path,pin,arm)
        rows=trial(m)
        prior={k:r for k,r in rows.items() if not k.startswith('x-')}
        extra={k:r for k,r in rows.items() if k.startswith('x-')}
        assert len(prior)==19 and len(extra)==14
        if arm=='base':assert digest(prior)=='f43ecc2dd30b2d2602349ad8338ed6cfa392b1211d043b8232f7d36a7729778d'
        builds[arm]['records_digest']=digest(rows)
        if tag!='v67':
            assert reference[arm]==rows,(tag,arm)
            continue
        reference[arm]=rows
        if arm=='base':
            for key,r in extra.items():
                st=r['steps'][0]
                report['added'][key]=dict(products=r['products'],response=st['response'],question=st['question'],
                                           parsed=st['reader'][0]['answer'],expected=st['expected'])
        def grades(items):
            good=lambda r:r['first_wrong'] is None
            return dict(total=len(items),correct=sum(good(r) for r in items.values()),
                fixed=sorted(k for k,r in items.items() if good(r) and not good(reference['base'][k])),
                lost=sorted(k for k,r in items.items() if not good(r) and good(reference['base'][k])),
                wrong=sorted(k for k,r in items.items() if not good(r)))
        report['arms'][arm]=dict(previous=grades(prior),new=grades(extra),
            states={k:{field:r['steps'][0][field] for field in ('live','difference','corrected')}
                for k,r in rows.items() if r['path']=='finish_ask'})
        assert all(r==reference['base'][k] for k,r in prior.items() if r['path']=='notice')
        print(arm,grades(prior),grades(extra),file=sys.stderr)
assert [(a['previous']['correct'],a['new']['correct']) for a in report['arms'].values()]==[(10,10),(12,6),(11,6)]
assert report['arms']['hold']['previous']['fixed']==['q-axis-collision','q-same-amount']
assert report['arms']['off']['previous']['lost']==['q-reader-corrected']
assert report['arms']['hold']['new']['fixed']==['x-axes-exact']
assert report['arms']['hold']['new']['lost']==['x-axes-wrong','x-owners-both-wrong','x-owners-one-wrong',
                                               'x-repeat-by-reference','x-repeat-wrong']
assert report['arms']['off']['new']['fixed']==['x-axes-exact','x-shared-by-reference']
assert report['arms']['off']['new']['lost']==report['arms']['hold']['new']['lost']+['x-same-number-different-unit']
print(json.dumps(report,sort_keys=True,indent=2))
```

### checkout

```python
sum_sha=sha
import tempfile, json
from types import SimpleNamespace as NS
from collections import Counter
template=Path('forks/fork_4/analysis/v68-build/posthash.md')
assert sum_sha(template.read_bytes())=='0b5e6d2c01506aa8f491f56e6aaab47f219c015c7f598e68b7aa6c9791ea5043'
exec(template.read_text().split("<<'PY'\n",1)[1].split('ref=panel(',1)[0])
with tempfile.TemporaryDirectory(dir='/tmp/oro-f4-v1') as temp:
    results={}
    for arm in ('v68','A','C','AC','E','AE','CE','ACE','ignore','early'):
        data=variants(arm)
        path=Path(temp)/(arm+'.py')
        path.write_bytes(data)
        rows=panel(path,sum_sha(data))
        if arm=='v68':
            base=rows
            assert digest(base)=='0cdad31799b6fa664a08e0689eeb3d0be97fc5022da42873fe3a530a495cc8e5'
        changes={}
        for case,r in rows.items():
            prior=base[case]
            assert all(prior[k]==r[k] for k in ('wire','finished','errors','messages','actions'))
            if prior!=r:
                assert prior['simulated'][:-1]==r['simulated'] and prior['calls']==r['calls']+1
                assert prior['simulated'][-1][1].startswith('While a shopping agent works')
                changes[case]=[prior['calls'],r['calls']]
        if arm not in ('ignore','early'):
            assert len(changes)==(7 if 'E' in arm else 0),(arm,changes)
            if 'E' in arm:
                assert all(k.startswith('4/') for k in changes)
                if arm=='E':reference=rows
                assert rows==reference
        results[arm]=dict(bytes=len(data),sha256=sum_sha(data),calls=sum(r['calls'] for r in rows.values()),
                          changed=changes,**grade(rows))
        print(arm,len(data),len(changes),file=sys.stderr,flush=True)
print(json.dumps(results,sort_keys=True,indent=2))
```

### cache

```python
import json,types
proxy=types.ModuleType('src.agent.proxy_client')
proxy.ProxyClient=type('Local',(),{'__init__':lambda self,**k:None})
sys.modules[proxy.__name__]=proxy
def module(a):
    s=variants(a).decode()
    if 'I' in a:
        s=change(s,'          old=self.rows[ident]\n          flips=',"""          old=self.rows[ident]
          if old and getattr(self,'he_band_memo',None):self.he_band_memo.clear()
          flips=""")
    if 'W' in a:
        s=change(s,'          old=self.rows[ident]\n','          old=self.rows[ident]\n          if old:self.he_words_memo=None\n')
    m=types.ModuleType('local')
    exec(compile(s,'trial','exec'),vars(m))
    return m,sha(s.encode()),len(s.encode())
def bag(m,n):
    h=m.Heron(dict(environment=dict(binding={},policy_view=dict(query='Buy trays',max_steps=24,tools=[]))))
    h.items=[m.Item('tray','trays',1,['size: 1 to 3 inches'])]
    if n==2:h.items.append(m.Item('label','labels',1,['color: yellow']))
    h.brief={}; h.id_key='id'
    h.trace.clock=lambda:0
    return h
def rec(i,size,group):
    return dict(id=i,title=group+' '+i,department=group,facts=dict(size=size,color='yellow'))
def state(h):
    before=len(h.trace)
    ledger=h.ledger(sources=True,only={1})
    lines=h.evidence_lines(['P-100'],[(1,'size: 1 to 3 inches')])
    marks=[t for t in h.trace[before:] if t['kind']=='he_band']
    assert not h.calls
    return dict(ledger=ledger,lines=lines,miss=any('P-100' in t for r in marks for t in r['misses']),label='the store writes' in ledger)
def samples(m):
    result={}
    for n in (1,2):
        for group in ('trays','labels'):
            for start,end in [('2 inches','1-3 inch'),('1-3 inch','2 inches'),('2 inches','2 inches'),('1-3 inch','1-3 inch')]:
                for temperature in ('warm','cold'):
                    h=bag(m,n)
                    h.absorb(rec('P-100','2 inches','trays'))
                    h.absorb(rec('P-200',start,group))
                    old=state(h) if temperature=='warm' else None
                    h.absorb(rec('P-200',end,group))
                    assert len(h.full)==len(h.rows)==2
                    s=state(h)
                    assert s==state(h)
                    # In these fixtures the label convention applies only in its own department.
                    expected=(group=='trays' and end=='1-3 inch')
                    assert s['label']==s['miss']
                    key='/'.join([str(n),group,start,end,temperature])
                    result[key]=dict(old=old,current=s,correct=s['label']==expected)
    return result
def words(m):
    # Three distinct attribute names make the word generic.
    h=bag(m,1)
    def row(t):
        return dict(id='P-100',title='Stone tray',department='trays',facts={t+' finish':'slate',t+' shade':'sand',t+' grain':'oak'})
    h.absorb(row('stone'))
    first=sorted(h.he_store_words()[0])
    h.absorb(row('shell'))
    last=sorted(h.he_store_words()[0])
    cold=bag(m,1);cold.absorb(row('shell'))
    clean=sorted(cold.he_store_words()[0])
    assert first==['stone'] and clean==['shell']
    return dict(first=first,last=last,clean=clean)
out={}
for arm in ('v68','A','C','AC','I','AI','CI','ACI','ACW','ACIW'):
    m,pin,length=module(arm)
    r=samples(m)
    if arm=='v68':base=r
    gains=[k for k in r if r[k]['correct'] and not base[k]['correct']]
    losses=[k for k in r if not r[k]['correct'] and base[k]['correct']]
    assert len(gains)==(6 if 'I'in arm else 0) and len(losses)==(2 if 'I'in arm else 0)
    if 'I' not in arm:assert r==base
    else:
        for key in r:
            if key.endswith('/warm'):
                assert r[key]['current']==r[key[:-4]+'cold']['current']
    w=words(m)
    assert (w['clean']==w['last'])==('W'in arm)
    out[arm]=dict(bytes=length,sha256=pin,n=len(r),correct=sum(v['correct'] for v in r.values()),gains=gains,losses=losses,
      changes=[k for k in r if r[k]!=base[k]],digest=sha(json.dumps(r,sort_keys=True).encode()),words=w)
    if arm in ('v68','ACI'):
        out[arm]['examples']={k:r[k]for k in r if k.startswith('2/') and k.endswith('2 inches/1-3 inch/warm')}
print(json.dumps(out,sort_keys=True,indent=2))
```

### field

```python
import json,re,subprocess,tempfile
base=Path('forks/fork_4/analysis/v68-race60')
doc=(base/'replay.md').read_bytes()
assert doc==subprocess.check_output(['git','show','2db58ecd59b9cffce766914a90923e7088f98ae6:'+str(base/'replay.md')])
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.M|re.S))
proof=json.loads((base/'out/verified.json').read_bytes())
assert set(parts)==set(proof['probes'])=={'field','rank','decline','advice','questions','scope'}
results={}
with tempfile.TemporaryDirectory() as loc:
    lab=Path(loc)
    for k,s in parts.items():
        assert sha(s.encode())==proof['probes'][k]['code']
        (lab/(k+'.py')).write_text(s+'\n')
    for arm in ('v68','A','C','AC'):
        p=lab/(arm+'.py')
        data=variants(arm)
        p.write_bytes(data)
        results[arm]=dict(bytes=len(data),sha256=sha(data),probes={})
        for k in parts:
            result=subprocess.check_output([sys.executable,'-IB',str(lab/(k+'.py')),str(p),sha(data)])
            if k in ('decline','advice'):
                assert result.decode().strip()==(base/('out/'+k+'.txt')).read_text().strip()
            else:
                r=json.loads(result)
                if k=='scope':
                    for label,row in r.items():
                        assert row.pop('size')==len(data)+{'base':0,'seen':41,'qualified':59}[label]
                assert r==json.loads((base/('out/'+k+'.json')).read_bytes()),(arm,k)
            if arm=='v68' or k!='scope':
                assert sha(result)==proof['probes'][k]['stdout']['DOS'],(arm,k)
            print(arm,k,file=sys.stderr,flush=True)
            results[arm]['probes'][k]=sha(result)
print(json.dumps(results,sort_keys=True,indent=2))
```

### band

```python
"""From private/oro: python3 -IB band.py [directory of case-{A,C,AC}.py]."""
import hashlib, json, sys, types
from pathlib import Path
assert __debug__
root=Path('forks/fork_4')
lab=Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/oro-f4-v1/v69-study')
base='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
pins=dict(source=base,distribution=base,
 A='d6b07121840907b48c16f5e1190d19521a9526687f996e23123e1083826c44a1',
 C='1b029d63bc9130ad53d07d6c32bbba740d009888beb3bb4fdf2952e6a6b5eaa8',
 AC='0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2',
 wrong='916aeb299b402bf0ab17676fceb7267ed1a74291ed077439b1fb36d0306314af')
sha=lambda raw:hashlib.sha256(raw).hexdigest()
proxy=types.ModuleType('src.agent.proxy_client')
class Offline:
    def __init__(self,**kw): pass
    def __getattr__(self,key): raise AssertionError(key)
proxy.ProxyClient=Offline
sys.modules[proxy.__name__]=proxy
def load(arm):
    if arm in ('source','distribution'):
        path=root/('agent.py' if arm=='source' else 'dist/agent.py')
    else:path=lab/('case-'+('AC' if arm=='wrong' else arm)+'.py')
    b=path.read_bytes()
    if arm=='wrong':
        assert sha(b)==pins['AC'] and b.count(b'_he_sing(m.group(0))')==1
        b=b.replace(b'_he_sing(m.group(0))',b'_singular(m.group(0))')
    assert sha(b)==pins[arm]
    m=types.ModuleType('fixture')
    exec(compile(b,str(path),'exec'),vars(m))
    return m
def fixture(m,unit,n):
    h=m.Heron(dict(environment=dict(binding={},policy_view=dict(query='Buy trays',max_steps=24,tools=[]))))
    h.items=[m.Item('tray','trays',1,['size: 1 to 3 '+unit])]
    if n==2:h.items.append(m.Item('label','labels',1,['count: 5-7 bags']))
    h.brief={}
    h.id_key='id'
    h.trace.clock=lambda:0
    return h
def rec(i,size,count='6 bags'):
    return dict(id=i,title='Offer '+i,facts=dict(size=size,count=count))
def snapshot(h):
    before=len(h.trace)
    needs=h.needs_now()
    ledger=h.ledger()
    scoped=[h.ledger(sources=True,only={n}) for n,_ in needs]
    lines=h.evidence_lines(list(h.full),needs)
    trace=h.trace[before:]
    assert all(t['kind']=='he_band' for t in trace)
    assert h.calls==0
    return dict(ledger=ledger,scoped=scoped,lines=lines,trace=trace,memo=sorted(h.he_band_memo.items()))
units='inch box watch glass class lb bag year'.split()
plurals='inches boxes watches glasses classes lbs bags years'.split()
def run(m,correct):
    data={}
    for one,many in zip(units,plurals):
        for n in (1,2):
            h=fixture(m,many,n)
            h.absorb(rec('P-100','2 '+many,'5–7 bag'))
            assert len(h.full)==len(h.rows)==1
            for phase in ('scalar','rows','full'):
                if phase=='rows':
                    # Force a row-only block. Normal absorb promotes a complete fact block to full.
                    h.rows['P-200']=rec('P-200','1–3 '+one)
                if phase=='full':
                    h.absorb(rec('P-300','1 to 3 '+one))
                x=snapshot(h)
                assert snapshot(h)==x
                data[f'{many}/{n}/{phase}']=x
                if correct:
                    assert len(x['memo'])==n*({'scalar':1,'rows':2,'full':3}[phase])
                    assert len(x['trace'])==n-(phase=='scalar')
                    main=x['scoped'][0]
                    if n==2:
                        assert 'item 2:' not in main and 'item 1:' not in x['scoped'][1]
                        assert x['trace'][-1]['item']==2 and x['trace'][-1]['states']==['P-100']
                    if phase=='scalar':assert 'the store writes' not in main
                    else:
                        label=('1-3 ' if phase=='rows' else '1 to 3 ')+one
                        assert f"the store writes '{label}'" in main
                        t=x['trace'][0]
                        assert t['item']==1 and t['misses']==['P-100 (size=2 '+many+')']
                        assert t['states']==(['P-300'] if phase=='full' else [])
    # Probe replacement of an existing listing through real absorb without growing either collection.
    for old,new in [('2 inches','1-3 inch'),('1-3 inch','2 inches')]:
        h=fixture(m,'inches',1)
        h.absorb(rec('P-100',old))
        snapshot(h)
        h.absorb(rec('P-100',new))
        assert len(h.rows)==len(h.full)==1 and h.full['P-100']['facts']['size']==new
        warm=snapshot(h)
        fresh=fixture(m,'inches',1)
        fresh.absorb(rec('P-100',new))
        cold=snapshot(fresh)
        if correct:assert warm['ledger']!=cold['ledger'] and warm['lines']!=cold['lines']
        data['replacement/'+new]=dict(warm=warm,cold=cold)
    return data
results={}
for arm,pin in pins.items():
    data=run(load(arm),arm!='wrong')
    if arm=='source':ref=data
    assert data.keys()==ref.keys()
    diff=[k for k in ref if data[k]!=ref[k]]
    assert bool(diff)==(arm=='wrong')
    results[arm]=dict(pin=pin,digest=sha(json.dumps(data,sort_keys=True).encode()),cases=len(data),changed=len(diff),
        labels_changed=sum(not k.startswith('replacement/') for k in diff))
    if arm=='wrong':results[arm]['by_phase']={phase:sum(k.endswith('/'+phase) for k in diff) for phase in ('scalar','rows','full')}
for key in ('replacement/1-3 inch','replacement/2 inches'):
    results[key]={name:dict(ledger=row['ledger'].splitlines()[0],lines=row['lines']) for name,row in ref[key].items()}
print(json.dumps(results,sort_keys=True,indent=2))
```
