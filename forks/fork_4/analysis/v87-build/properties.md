# Physical verification of v87

Use the environment in [the build record](replay.md). Each path is read independently. The selected trial must return those bytes at every invocation. Other arms are the pinned planning alternatives. The actor and history probes call a nested loader that checks both working files. Its environment is taken from the v87 recipe while its comparison rows still come from v86. The initial attempt to use the previous loader stopped at its v86 digest assertion. It produced no accepted actor or history result. No labels or expected outputs were changed.

## Source and distribution

Run once from a clean scratch directory. A successful marker is reusable only for the same uninterrupted build. On a new checkout start with an empty scratch area. The two paths have separate outputs. The historical maps and summary tables do not instantiate the candidate. The repeated cases run in child processes with the same physical reader.

```bash
set -euo pipefail
export CHECKER87="$(cat <<'MATCH87'
from pathlib import Path
import sys,hashlib,subprocess,re,json
from statistics import median
root=Path('forks/fork_4')
p=root/'analysis/v87-plan'
label,job=sys.argv[1:]
here=Path('/tmp/oro-f4-v1/v87-build/physical')/label
target=root/('agent.py' if label=='source' else 'dist/agent.py')
def sha(x):return hashlib.sha256(x).hexdigest()
raw=target.read_bytes()
def pin(k):
    t=(p/k).read_bytes()
    assert t==subprocess.check_output(['git','show','26f9cf8a8743cde99426d9526cbba848af524de9:'+str(p/k)])
    return t
meta=json.loads(pin('out/verified.json'))
assert not target.is_symlink() and sha(raw)==meta['candidate']['sha'] and len(raw)==899995
doc=pin('replay.md')
assert sha(doc)==meta['recipe']
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.M|re.S))
setup=cells['common'].replace("assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()","assert len(base)==899911").replace('v87-final','v87-build/physical/'+label)
setup+="""\nphysical=Path("""+repr(str(target))+""")
reader=trial
reads=[]
def trial(tag):
    if tag!='ABHCRDS':return reader(tag)
    actual=physical.read_bytes()
    assert sha(actual)=='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'
    assert reader(tag)==actual
    reads.append(tag)
    return actual
"""
env={}
exec(setup,env)
# The actor runner verifies the current files. Keep its v86 expected rows and use the v87 loader.
for panel in ('actors','histories'):
    old="(lab/'replay.md')"
    assert env['cases85'][panel].count(old)==1
    env['cases85'][panel]=env['cases85'][panel].replace(old,"(root/'analysis/v87-build/replay.md')")
assert env['reader']('ABHCRDS')==raw
body=cells[job].replace('v87-final','v87-build/physical/'+label)
if job=='locked':
    env['pinned_setup']=setup
    body=body.replace("body=recipes['common']","body=pinned_setup")

exec(body,env)
assert target.read_bytes()==raw and (env['reads'] or job in ('maps','tables','locked')),job
(here/(job+'.ok')).write_text(json.dumps(len(env['reads'])))
print(label,job,len(env['reads']))
MATCH87
)"
check_v87_case(){
    local folder=/tmp/oro-f4-v1/v87-build/physical/$1
    mkdir -p "$folder"
    if test -f "$folder/$2.ok";then return 0;fi
    if python3 -IB - "$1" "$2" <<< "$CHECKER87" > "$folder/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -9 "$folder/$2.log"|cut -c1-180;return 1;fi
}
export -f check_v87_case
for side in source distribution;do check_v87_case "$side" search;check_v87_case "$side" maps;done
for job in clashes state attribution reporting permutations actors approval decision notices observers amounts clock finance archive histories revision stores carry scan terms chosen speakers unseen subjects ledger listing novel payment active mixed restoration stale grammar cross ceilings pressure cost endpoints;do for side in source distribution;do echo "$side" "$job";done;done | xargs -P 7 -n2 bash -c 'check_v87_case "$0" "$1"'
for job in meter recovery;do for side in source distribution;do echo "$side" "$job";done;done | xargs -P 4 -n2 bash -c 'check_v87_case "$0" "$1"'
for side in source distribution;do check_v87_case "$side" tables;done
printf '%s\n' source distribution | xargs -P 2 -n1 bash -c 'check_v87_case "$0" locked'
python3 -IB - <<'AGG87'
from pathlib import Path
import json,sys,hashlib
from statistics import median
root=Path('forks/fork_4')
p=root/'analysis/v87-plan/out'
z=root/'analysis/v87-build/out'
scratch=Path('/tmp/oro-f4-v1/v87-build/physical')
def read(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
choice=read(p/'verified.json')
result={}
for side,path in (('source',root/'agent.py'),('distribution',root/'dist/agent.py')):
    w=scratch/side
    jobs={x.stem:read(x)for x in w.glob('*.ok')}
    assert sorted(jobs)==sorted(choice['jobs'])
    assert {k for k,v in jobs.items()if not v}=={'maps','tables','locked'}
    assert sha(path.read_bytes())==choice['candidate']['sha']
    checks={}
    assert {x.name for x in (w/'out').iterdir()}==set(choice['evidence'])
    for k,h in choice['evidence'].items():
        old=p/k
        new=w/'out'/k
        assert sha(old.read_bytes())==h
        if k=='cost.json':
            before=read(old)
            after=read(new)
            assert before.keys()==after.keys()
            for item,a in after.items():
                assert a['flags']==before[item]['flags'] and len(a['ns']['V'])==len(a['ns']['ABHCRDS'])==12
                assert a['delta']==median(a['ns']['ABHCRDS'])-median(a['ns']['V'])<20000000
            (z/('cpu-'+side+'.json')).write_bytes(new.read_bytes())
        elif k=='origin-ABHCRDS.json':
            d=read(new)
            assert d['sha256']==choice['candidate']['sha'] and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
            scan=dict(ok=True,comparisons=d['team']['comparisons'],distinct=d['team']['distinct_peer_hashes'])
        else:
            assert new.read_bytes()==old.read_bytes(),(side,k)
            checks[k]=h
    result[side]=dict(path=str(path),sha=choice['candidate']['sha'],jobs=jobs,checks=checks,scan=scan)
    print(side,len(jobs),len(checks),sum(jobs.values()))
assert result['source']['checks']==result['distribution']['checks']
(z/'properties.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
AGG87
```

## Bindings and runtime evidence

Construct the graph on each physical input, then require identical native and instrumented outputs for 72 episodes per file. The graph comparison excludes source locations. Counts represent observed access sites and call edges for those visits. Unobserved sites may be reached elsewhere.

```bash
set -eo pipefail
pair_program=$(cat <<'PAIR77'
from pathlib import Path
import hashlib,sys,subprocess,re,json,os
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v77-state'
study=root/'analysis/v77-plan'
build=root/'analysis/v87-build'
revision='6eafe194752f39a3b0a95d72842ca233a6c0f288'
def digest77(raw):return hashlib.sha256(raw).hexdigest()
def get77(p):return json.loads(p.read_bytes())
state77=get77(lab/'out/verified.json')
old77=get77(study/'out/verified.json')
assert state77['selected']=='PRAJ+XS' and state77['candidate']['sha256']=='cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda'
doc77=(lab/'replay.md').read_bytes()
assert digest77(doc77)==state77['recipe']
parts77=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc77.decode(),re.S|re.M))
files77={'source':root/'agent.py','distribution':root/'dist/agent.py'}
label77,key77=sys.argv[1:3]
path77=files77[label77]
scratch77='v87-build/pairs/'+label77
temp77=Path('/tmp/oro-f4-v1')/scratch77
out77=temp77/'out'
out77.mkdir(exist_ok=True,parents=True)
raw77=path77.read_bytes()
assert not path77.is_symlink() and digest77(raw77)=='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'
def make77():
    # Resolve both mutable v76 inputs from the archived file. Keep their pinned Git checks.
    common=parts77['common'].replace('/tmp/oro-f4-v1/v77-state',str(temp77))
    common=common.replace('assert b==path.read_bytes(),path',"assert b==(root/'agent_v76.py' if path in files77.values() else path).read_bytes(),path")
    common=common.replace('g={}',"""prior['common']=prior['common'].replace('b=p.read_bytes()', "b=(f/'agent_v76.py' if p in (f/'agent.py',f/'dist/agent.py') else p).read_bytes()").replace("(f/'dist/agent.py').read_bytes()==base","(f/'agent_v76.py').read_bytes()==base")
g={}""")
    exec(common,globals())
make77()
assert body('PRAJ+XS')==(root/'agent_v77.py').read_bytes()
expected77=raw77
assert raw77==expected77
gen77=body
def body(k):
    if k=='PRAJ+XS':
        x=path77.read_bytes()
        assert x==expected77
        return x
    return gen77(k)
def do77(s):exec(s,globals())
base=raw77
do77(parts77['graph'].replace('agent_v76.py','agent_v87.py'))
assert get77(out77/'inventory.json')['source']==digest77(raw77)
tracecode=re.sub(r'^for tag,b in .*:
```

## Aliased step list and source locations

The step alias keeps its original reference at line 1955. Its comparison columns describe the earlier move that introduced this binding. The separate line map records all v86 to v87 intervals with one-based starts and counts.

```bash
python3 -IB - <<'ALIAS87'
from pathlib import Path
import ast,hashlib,csv,json
root=Path('forks/fork_4')
out=root/'analysis/v87-build/out'
b=(root/'agent_v84.py').read_bytes()
assert hashlib.sha256(b).hexdigest()=='3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'
def act(src):
    start=src.index('  def act(self,name:str,args:Row)')
    end=src.index('  def current_supply_reply(',start)
    return src[start:end]
def audit(path):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'
    tree=ast.parse(raw)
    nodes=list(ast.walk(tree))
    assert [n.lineno for n in nodes if isinstance(n,ast.Attribute) and n.attr=='step_rows' and isinstance(n.ctx,ast.Store)]==[1722]
    assert [n.lineno for n in nodes if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='start_counts']==[1695]
    fn=next(m for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='Runtime' for m in n.body if isinstance(m,ast.FunctionDef)and m.name=='act')
    parent={v:n for n in ast.walk(fn)for v in ast.iter_child_nodes(n)}
    refs=sorted((n for n in ast.walk(fn)if isinstance(n,ast.Name)and n.id=='steps'),key=lambda n:(n.lineno,n.col_offset))
    assert len(refs)==57 and refs[0].lineno==1955 and isinstance(refs[0].ctx,ast.Store)
    assert ast.unparse(parent[refs[0]])=='steps = self.step_rows'
    pre=act(b.decode()).splitlines()
    post=act(raw.decode()).splitlines()
    for node in reversed(refs[1:]):
        index=node.lineno-1954
        line=post[index].encode()
        assert line[node.col_offset:node.end_col_offset]==b'steps'
        post[index]=(line[:node.col_offset]+b'self.step_rows'+line[node.end_col_offset:]).decode()
    assert pre==post[:1]+post[2:]
    result=[]
    for node in refs[1:]:
        assert isinstance(node.ctx,ast.Load)
        p=parent[node]
        if isinstance(p,ast.Call):
            assert ast.unparse(p.func) in ('len','enumerate')
            kind='size' if ast.unparse(p.func)=='len' else 'enumerate'
        elif isinstance(p,ast.comprehension):
            assert p.iter is node
            kind='iteration'
        elif isinstance(p,ast.Subscript):
            assert isinstance(p.ctx,ast.Load)
            kind='index'
        else:
            assert isinstance(p,ast.Attribute)and p.attr=='append' and isinstance(parent[p],ast.Call) and node.lineno==2270
            kind='append'
        result.append(dict(field='Heron.step_rows',function='Runtime.act',local='steps',bound=1955,before=node.lineno-1,after=node.lineno,column=node.col_offset,kind=kind,expression=ast.unparse(p)))
    assert sum(r['kind']=='append'for r in result)==1
    return result
left=audit(root/'agent.py')
assert left==audit(root/'dist/agent.py')
with (out/'step-alias.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=left[0],lineterminator='\n')
    w.writeheader()
    w.writerows(left)
from collections import Counter
print(Counter(r['kind']for r in left))
ALIAS87
```

```bash
python3 -IB - <<'MAP87'
from pathlib import Path
import ast,hashlib,csv,difflib
root=Path('forks/fork_4')
old,new=[p.read_bytes()for p in (root/'agent_v86.py',root/'agent.py')]
assert new==(root/'dist/agent.py').read_bytes()
assert [hashlib.sha256(b).hexdigest()for b in (old,new)]==['7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356','ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca']
def methods(b):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(b).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
left,right=map(methods,(old,new))
assert left.keys()==right.keys() and len(left)==1242
assert [k for k in left if left[k]!=right[k]]==['CartGate.message_evidence']
assert old.split(b'  def message_evidence(')[0]==new.split(b'  def message_evidence(')[0]
assert old.split(b'  def due(self,stage):')[1]==new.split(b'  def due(self,stage):')[1]
a,b=old.splitlines(),new.splitlines()
ops=difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes()
with (root/'analysis/v87-build/out/line-map.csv').open('w',newline='')as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['operation','v86_start','v86_count','v87_start','v87_count'])
    for k,i,j,p,q in ops:
        if k=='equal':assert a[i:j]==b[p:q]
        else:assert 9885<=p+1<=q<=9963
        w.writerow([k,i+1,j-i,p+1,q-p])
print(len(ops),sum(q-p for k,i,j,p,q in ops if k!='equal'))
MAP87
```

## Payment, choice and ranking controls

Recheck the three earlier merchant panels and compare every result with the frozen control.

```bash
python3 -IB - <<'REGRESSION75'
from pathlib import Path
import subprocess,sys,json
folder=Path('forks/fork_4/analysis/v87-build')
for name in ('pay','voice','rank'):
    file=folder.parent/'v74-build'/(name+'.md')
    data=file.read_bytes()
    assert data==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(file)])
    s=data.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    assert s.count('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9')==1
    s=s.replace('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9','ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca')
    raw=subprocess.check_output([sys.executable,'-IB','-'],input=s.encode())
    report=json.loads(raw)
    ref=folder.parent/'v86-build/out'/(name+'-fresh.json')
    assert ref.read_bytes()==subprocess.check_output(['git','show','fc18addd33a1292e3e8c85097112451cb7132de3:'+str(ref)])
    expected=json.loads(ref.read_bytes())
    assert expected['pins']['source']==expected['pins']['dist']=='7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356'
    expected['pins'].update(source='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca',dist='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca')
    if name=='voice':
        trial=json.loads((folder.parent/'v87-plan/out/chosen.json').read_bytes())
        assert trial['base']==expected['arms']['source']['rows']
        selected=trial['arms']['ABHCRDS']
        assert not selected['loss'] and len(selected['gain'])==len(selected['delta'])==0
        for key in ('source','dist'):
            arm=expected['arms'][key]
            arm['rows'].update(selected['delta'])
            arm.update(right=75,wrong=12)
    assert report==expected,name
    (folder/'out'/(name+'-fresh.json')).write_bytes(raw)
    print(name,len(raw),flush=True)
REGRESSION75
```,"for tag,b in [('V',base)]:",parts77['trace'],flags=re.M)
do77(parts77['shops']+'\n'+tracecode)
assert trace['V']['n']==72
PAIR77
)
for side in source distribution;do python3 -IB -c "$pair_program" "$side" graph;done
python3 -IB - <<'COLLECT77'
from pathlib import Path
import hashlib,json,csv,shutil,sys
def h(b):return hashlib.sha256(b).hexdigest()
def get(f):return json.loads(f.read_bytes())
def pack(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
root=Path('forks/fork_4')
lab=root/'analysis/v87-build'
z=lab/'out'
tmp=Path('/tmp/oro-f4-v1/v87-build')
inventory='inventory.json bindings.csv functions.csv fields.csv dependencies.csv access.csv dispatch.csv receivers.csv observed.csv observed_calls.csv timeline.json'.split()
def csvrows(path):
    with path.open()as f:return list(csv.DictReader(f))
result={}
for label,p in [('source','agent.py'),('distribution','dist/agent.py')]:
    path=root/p
    pin=h(path.read_bytes())
    assert pin=='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'
    folder=tmp/'pairs'/label
    checks={}
    index={}
    for k in inventory:
        data=(folder/'out'/k).read_bytes()
        dest=z/k
        if label=='source':dest.write_bytes(data)
        assert dest.read_bytes()==data,k
        index[k]=h(data)
    result[label]=dict(path=str(path),sha256=pin,checks=checks,index=index)
assert result['source']['checks']==result['distribution']['checks']
for item in ['fields','dependencies']:
    a,b=({r['variable' if item=='fields'else 'function']:r for r in csvrows(f/(item+'.csv'))}for f in (root/'analysis/v86-build/out',z))
    for one in (a,b):
        for row in one.values():row.pop('line',None);row.pop('first_line',None)
    result[item]=dict(added=sorted(b.keys()-a.keys()),removed=sorted(a.keys()-b.keys()),changed=sorted(k for k in a.keys()&b.keys()if a[k]!=b[k]))
    print(item,result[item])
(z/'paired.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
COLLECT77
```

## Aliased step list and source locations

The step alias keeps its original reference at line 1955. Its comparison columns describe the earlier move that introduced this binding. The separate line map records all v86 to v87 intervals with one-based starts and counts.

```bash
python3 -IB - <<'ALIAS87'
from pathlib import Path
import ast,hashlib,csv,json
root=Path('forks/fork_4')
out=root/'analysis/v87-build/out'
b=(root/'agent_v84.py').read_bytes()
assert hashlib.sha256(b).hexdigest()=='3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'
def act(src):
    start=src.index('  def act(self,name:str,args:Row)')
    end=src.index('  def current_supply_reply(',start)
    return src[start:end]
def audit(path):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca'
    tree=ast.parse(raw)
    nodes=list(ast.walk(tree))
    assert [n.lineno for n in nodes if isinstance(n,ast.Attribute) and n.attr=='step_rows' and isinstance(n.ctx,ast.Store)]==[1722]
    assert [n.lineno for n in nodes if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='start_counts']==[1695]
    fn=next(m for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='Runtime' for m in n.body if isinstance(m,ast.FunctionDef)and m.name=='act')
    parent={v:n for n in ast.walk(fn)for v in ast.iter_child_nodes(n)}
    refs=sorted((n for n in ast.walk(fn)if isinstance(n,ast.Name)and n.id=='steps'),key=lambda n:(n.lineno,n.col_offset))
    assert len(refs)==57 and refs[0].lineno==1955 and isinstance(refs[0].ctx,ast.Store)
    assert ast.unparse(parent[refs[0]])=='steps = self.step_rows'
    pre=act(b.decode()).splitlines()
    post=act(raw.decode()).splitlines()
    for node in reversed(refs[1:]):
        index=node.lineno-1954
        line=post[index].encode()
        assert line[node.col_offset:node.end_col_offset]==b'steps'
        post[index]=(line[:node.col_offset]+b'self.step_rows'+line[node.end_col_offset:]).decode()
    assert pre==post[:1]+post[2:]
    result=[]
    for node in refs[1:]:
        assert isinstance(node.ctx,ast.Load)
        p=parent[node]
        if isinstance(p,ast.Call):
            assert ast.unparse(p.func) in ('len','enumerate')
            kind='size' if ast.unparse(p.func)=='len' else 'enumerate'
        elif isinstance(p,ast.comprehension):
            assert p.iter is node
            kind='iteration'
        elif isinstance(p,ast.Subscript):
            assert isinstance(p.ctx,ast.Load)
            kind='index'
        else:
            assert isinstance(p,ast.Attribute)and p.attr=='append' and isinstance(parent[p],ast.Call) and node.lineno==2270
            kind='append'
        result.append(dict(field='Heron.step_rows',function='Runtime.act',local='steps',bound=1955,before=node.lineno-1,after=node.lineno,column=node.col_offset,kind=kind,expression=ast.unparse(p)))
    assert sum(r['kind']=='append'for r in result)==1
    return result
left=audit(root/'agent.py')
assert left==audit(root/'dist/agent.py')
with (out/'step-alias.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=left[0],lineterminator='\n')
    w.writeheader()
    w.writerows(left)
from collections import Counter
print(Counter(r['kind']for r in left))
ALIAS87
```

```bash
python3 -IB - <<'MAP87'
from pathlib import Path
import ast,hashlib,csv,difflib
root=Path('forks/fork_4')
old,new=[p.read_bytes()for p in (root/'agent_v86.py',root/'agent.py')]
assert new==(root/'dist/agent.py').read_bytes()
assert [hashlib.sha256(b).hexdigest()for b in (old,new)]==['7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356','ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca']
def methods(b):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(b).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
left,right=map(methods,(old,new))
assert left.keys()==right.keys() and len(left)==1242
assert [k for k in left if left[k]!=right[k]]==['CartGate.message_evidence']
assert old.split(b'  def message_evidence(')[0]==new.split(b'  def message_evidence(')[0]
assert old.split(b'  def due(self,stage):')[1]==new.split(b'  def due(self,stage):')[1]
a,b=old.splitlines(),new.splitlines()
ops=difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes()
with (root/'analysis/v87-build/out/line-map.csv').open('w',newline='')as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['operation','v86_start','v86_count','v87_start','v87_count'])
    for k,i,j,p,q in ops:
        if k=='equal':assert a[i:j]==b[p:q]
        else:assert 9885<=p+1<=q<=9963
        w.writerow([k,i+1,j-i,p+1,q-p])
print(len(ops),sum(q-p for k,i,j,p,q in ops if k!='equal'))
MAP87
```

## Payment, choice and ranking controls

Recheck the three earlier merchant panels and compare every result with the frozen control.

```bash
python3 -IB - <<'REGRESSION75'
from pathlib import Path
import subprocess,sys,json
folder=Path('forks/fork_4/analysis/v87-build')
for name in ('pay','voice','rank'):
    file=folder.parent/'v74-build'/(name+'.md')
    data=file.read_bytes()
    assert data==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(file)])
    s=data.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    assert s.count('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9')==1
    s=s.replace('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9','ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca')
    raw=subprocess.check_output([sys.executable,'-IB','-'],input=s.encode())
    report=json.loads(raw)
    ref=folder.parent/'v86-build/out'/(name+'-fresh.json')
    assert ref.read_bytes()==subprocess.check_output(['git','show','fc18addd33a1292e3e8c85097112451cb7132de3:'+str(ref)])
    expected=json.loads(ref.read_bytes())
    assert expected['pins']['source']==expected['pins']['dist']=='7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356'
    expected['pins'].update(source='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca',dist='ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca')
    if name=='voice':
        trial=json.loads((folder.parent/'v87-plan/out/chosen.json').read_bytes())
        assert trial['base']==expected['arms']['source']['rows']
        selected=trial['arms']['ABHCRDS']
        assert not selected['loss'] and len(selected['gain'])==len(selected['delta'])==0
        for key in ('source','dist'):
            arm=expected['arms'][key]
            arm['rows'].update(selected['delta'])
            arm.update(right=75,wrong=12)
    assert report==expected,name
    (folder/'out'/(name+'-fresh.json')).write_bytes(raw)
    print(name,len(raw),flush=True)
REGRESSION75
```
