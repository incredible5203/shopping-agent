# Replay the physical v77 comparisons

Run in Bash from the private ORO Git root, in a disposable checkout with v77 on both mutable paths. Use CPython 3.12 and a fresh /tmp/oro-f4-v1/v77-build. Check the [gate and build order](replay.md) first. Each job loads its own copy of the input. The older v76 paths in the generators read the frozen file and retain their original revision comparisons. Each selected trial is read back from the requested physical file. The two graph scans use the installed source. The controller trace records observed accesses on that version. Timing samples vary.

The prior and new runs compare every saved decision, including failures. Rejected design arms unused by this decision are excluded from the large currency panels. The first graph pass and file preparation must finish before the corresponding dependent tests. The main and inherited jobs can be resumed in the same disposable directory with the same inputs after an interruption. Only successful jobs produce completion records. Start in an empty directory after changing inputs.

## Current decision

```bash
set -eo pipefail
pair_program=$(cat <<'PAIR77'
from pathlib import Path
import hashlib,sys,subprocess,re,json,os
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v77-state'
study=root/'analysis/v77-plan'
build=root/'analysis/v77-build'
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
scratch77='v77-build/pairs/'+label77
temp77=Path('/tmp/oro-f4-v1')/scratch77
out77=temp77/'out'
out77.mkdir(exist_ok=True,parents=True)
raw77=path77.read_bytes()
assert not path77.is_symlink() and digest77(raw77)==state77['candidate']['sha256']
def make77():
    # Resolve both mutable v76 inputs from the archived file. Keep their pinned Git checks.
    common=parts77['common'].replace('/tmp/oro-f4-v1/v77-state',str(temp77))
    common=common.replace('assert b==path.read_bytes(),path',"assert b==(root/'agent_v76.py' if path in files77.values() else path).read_bytes(),path")
    common=common.replace('g={}',"""prior['common']=prior['common'].replace('b=p.read_bytes()', "b=(f/'agent_v76.py' if p in (f/'agent.py',f/'dist/agent.py') else p).read_bytes()").replace("(f/'dist/agent.py').read_bytes()==base","(f/'agent_v76.py').read_bytes()==base")
g={}""")
    exec(common,globals())
make77()
expected77=body('PRAJ+XS')
assert raw77==expected77
gen77=body
def body(k):
    if k=='PRAJ+XS':
        x=path77.read_bytes()
        assert x==expected77
        return x
    return gen77(k)
def do77(s):exec(s,globals())
def check77(k):
    row=get77(out77/(k+'.json'))
    where=lab if k+'.json'in state77['evidence'] else study
    past=get77(where/'out'/(k+'.json'))
    if k in ('unit','amount','contrasts','holdout'):
        past['arms']={a:past['arms'][a]for a in ('V','PRAJ+XS')}
    if k=='timeline':past={a:past[a]for a in ('V','SAFE')}
    if k=='chainsY':
        assert len(row['samples_ns'])==12
        row,past=row['arms'],past['arms']
    if k in ('cart_modes','ownership','boundaries'):
        if k=='cart_modes':
            assert row['PRAJ']['digest']==digest77(raw77)
            for x in ('bytes','digest'):past['PRAJ'][x]=row['PRAJ'][x]
    assert row==past,(label77,key77,k)
    return digest77(pack(row).encode())
checks77={}
def run77():
    global base
    k=key77
    if k=='init':
        s=parts77['prepare'].replace("(tmp/('case-'+tag+'.py')).write_bytes(b)","""fcase=tmp/('case-'+tag+'.py')
    if tag=='SAFE':
        if not fcase.exists():fcase.symlink_to(path77.resolve())
        assert fcase.resolve()==path77.resolve() and fcase.read_bytes()==b
    else:fcase.write_bytes(b)""")
        do77(s)
        return ['variants']
    if k=='graph':
        base=raw77
        do77(parts77[k].replace("agent_v76.py","agent_v77.py"))
        assert get77(out77/'inventory.json')['source']==digest77(raw77)
        return []
    if k in ('cart','answers','bounds'):
        s=prior[k]
        env=dict(g,trial=lambda i:body('PRAJ+XS') if i=='PRAJ'else trial(i),work=tmp,out=out)
        env['export']=save
        exec(s,env)
        return [dict(cart='cart_modes',answers='ownership',bounds='boundaries')[k]]
    if k in ('compare','names','reserved','adaptive','visits','history','chains','mixed','check','previous','terms','contract','pay'):
        globals()['LABELS']=k
        do77(parts77['bound'].replace("'v77-state'",repr(scratch77)))
        return [dict(compare='quotes',visits='visitsY',history='final-history',chains='chainsY',mixed='multiY',check='preserveY',previous='choices',terms='termsY',contract='narrowY',pay='proofY').get(k,k)]
    if k in ('unit','amount'):
        do77(parts77['shops']+'\n'+parts77['matrix']+"\ntest('"+k+"',['V','PRAJ+XS'])")
    elif k in ('holdout','contrasts'):
        do77(parts77['rival']+'\n'+re.sub(r"^for arm in .*:$","for arm in ('V','PRAJ+XS'):",parts77[k],flags=re.M))
    elif k in ('attributes','wording','revisions','trace'):
        s=parts77[k]
        if k=='trace':
            s=re.sub(r"^for tag,b in .*:$","for tag,b in [('V',base),('SAFE',body('PRAJ+XS'))]:",s,flags=re.M).replace("n.startswith('V/')","n.startswith('SAFE/')")
        do77(parts77['shops']+'\n'+s)
    else:
        assert k in ('aliases','moves','payment')
        do77(parts77[k])
    return ['timeline' if k=='trace' else k]
for k77 in run77():
    checks77[k77]=check77(k77)
assert path77.read_bytes()==raw77
(temp77/(key77+'.ok')).write_text(pack(checks77))
print('verified',label77,key77,flush=True)
PAIR77
)
run_pair77(){
  local path=/tmp/oro-f4-v1/v77-build/pairs/$1
  mkdir -p "$path"
  if test -f "$path/$2.ok";then return 0;fi
  if python3 -IB - "$1" "$2" <<< "$pair_program" > "$path/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -9 "$path/$2.log" |cut -c1-168;return 1;fi
}
export pair_program
export -f run_pair77
for part in init;do for file in source distribution;do echo "$file" "$part";done;done | xargs -P 1 -n2 bash -c 'run_pair77 "$0" "$1"'
for file in source distribution;do run_pair77 "$file" graph;done
for part in unit holdout amount contrasts revisions attributes wording trace aliases moves payment compare names reserved adaptive visits history chains mixed check previous terms contract pay cart answers bounds;do for file in source distribution;do echo "$file" "$part";done;done | xargs -P 3 -n2 bash -c 'run_pair77 "$0" "$1"'
```

## Inherited decisions

```bash
pair_program=$(cat <<'PAIR77'
from pathlib import Path
import os,json,re,hashlib,sys,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v76-plan'
pin='cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda'
archive='b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb'
def h77(b):return hashlib.sha256(b).hexdigest()
raw=(p/'replay.md').read_bytes()
assert raw==subprocess.check_output(['git','show','0d5d62a7881b5131f78d7709b9063fa5ec7fe036:'+str(p/'replay.md')])
parts77=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S))
tag77,key77=sys.argv[1:]
here=Path('/tmp/oro-f4-v1/v77-build/extra')/tag77
here.mkdir(parents=True,exist_ok=True)
file77=root/('dist/agent.py' if tag77=='distribution' else 'agent.py')
assert h77(file77.read_bytes())==pin
env77={}
exec(parts77['common'].replace('v76-study','v77-build/extra/'+tag77),env77)
original77=env77['trial']
def read77(k):
    if k!='SIXY':return original77(k)
    x=file77.read_bytes()
    assert h77(x)==pin
    return x
env77['trial']=read77
part=parts77[key77].replace('v76-study','v77-build/extra/'+tag77)
if key77=='formsY':
    for k in ('S','V'):
        old="v.method_changes(trial('"+k+"'),trial('SIXY'))"
        assert part.count(old)==1
        part=part.replace(old,"v.method_changes(trial('"+k+"'),original77('SIXY'))")
    assert h77(original77('SIXY'))==archive
    assert env77['v'].method_changes(original77('SIXY'),read77('SIXY'))==['CartGate.payment_warning','CartGate.quote_matches','CartGate.required_payment_exit','CartGate.send_allowed','HrCore.deferred_offer','Loom.swap_checkout']
    env77['original77']=original77
if key77=='dispatchY':
    (here/'out/basket.json').write_bytes((p/'out/basket.json').read_bytes())
if key77=='replyY':
    ids=json.loads((p/'out/variants.json').read_bytes())
    for k,item in list(ids.items()):
        blob=read77(k)
        fp=dict(sha256=h77(blob),bytes=len(blob))
        if k!='SIXY':assert item==fp
        else:ids[k]=fp
        (here/('case-'+k+'.py')).write_bytes(blob)
    (here/'out/variants.json').write_text(json.dumps(ids))
exec(part,env77)
produced=here/'out'/(key77+'.json')
expected=(p/'out'/produced.name).read_bytes()
assert h77(expected)==json.loads((p/'out/verified.json').read_bytes())['evidence'][produced.name]
assert produced.read_bytes()==expected,(tag77,key77)
(here/(key77+'.ok')).write_text(h77(expected))
print('verified',tag77,key77,flush=True)
PAIR77
)
run_pair77(){
  local path=/tmp/oro-f4-v1/v77-build/extra/$1
  mkdir -p "$path"
  if test -f "$path/$2.ok";then return 0;fi
  if python3 -IB - "$1" "$2" <<< "$pair_program" > "$path/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -9 "$path/$2.log" |cut -c1-168;return 1;fi
}
export pair_program
export -f run_pair77
for part in formsY ownersY unseenY languageY rerunY dispatchY extraY replyY;do for file in source distribution;do echo "$file" "$part";done;done | xargs -P 2 -n2 bash -c 'run_pair77 "$0" "$1"'
```

## Compare paths and save the dependency changes

```bash
python3 -IB - <<'COLLECT77'
from pathlib import Path
import hashlib,json,csv,shutil,sys
def h(b):return hashlib.sha256(b).hexdigest()
def get(f):return json.loads(f.read_bytes())
def pack(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
root=Path('forks/fork_4')
lab=root/'analysis/v77-build'
z=lab/'out'
tmp=Path('/tmp/oro-f4-v1/v77-build')
payloads=["unit","holdout","amount","contrasts","revisions","attributes","wording","trace","aliases","moves","payment","compare","names","reserved","adaptive","visits","history","chains","mixed","check","previous","terms","contract","pay","cart","answers","bounds"]+['init','graph']
older='formsY ownersY unseenY languageY rerunY dispatchY extraY replyY'.split()
inventory='inventory.json bindings.csv functions.csv fields.csv dependencies.csv access.csv dispatch.csv receivers.csv observed.csv observed_calls.csv'.split()
def csvrows(path):
    with path.open()as f:return list(csv.DictReader(f))
result={}
for label,p in [('source','agent.py'),('distribution','dist/agent.py')]:
    path=root/p
    pin=h(path.read_bytes())
    assert pin=='cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda'
    folder=tmp/'pairs'/label
    checks={}
    for k in payloads:
        row=get(folder/(k+'.ok'))
        assert not row.keys()&checks.keys()
        checks.update(row)
    for k,b in checks.items():
        d=get(folder/'out'/(k+'.json'))
        if k=='chainsY':d=d['arms']
        assert b==h(pack(d).encode()),k
    for k in older:
        folder2=tmp/'extra'/label
        assert h((folder2/'out'/(k+'.json')).read_bytes())==(folder2/(k+'.ok')).read_text()
        checks[k]=(folder2/(k+'.ok')).read_text()
    assert len(checks)==36,len(checks)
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
    a,b=({r['variable' if item=='fields'else 'function']:r for r in csvrows(f/(item+'.csv'))}for f in (root/'analysis/v77-state/out',z))
    for one in (a,b):
        for row in one.values():row.pop('line',None);row.pop('first_line',None)
    result[item]=dict(added=sorted(b.keys()-a.keys()),removed=sorted(a.keys()-b.keys()),changed=sorted(k for k in a.keys()&b.keys()if a[k]!=b[k]))
    print(item,result[item])
(z/'paired.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
COLLECT77
```
