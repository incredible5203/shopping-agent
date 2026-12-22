# Verify the selected change in both files

Each job uses a separate interpreter. Restore the v93 comparison from Git, then load the current file at the selected SP entry point. Keep the archived raw maps and assertions. The timing job runs paired local samples. Each file has already had its own static scan.

## Replay the selection

```bash
set -euo pipefail
export SELECT94="$(cat <<'CHECK94'
from pathlib import Path
import sys,subprocess,re
root=Path('forks/fork_4')
decision94=root/'analysis/v94-plan'
def pin94(p):
    data=p.read_bytes()
    assert data==subprocess.check_output(['git','show','3a54534b555997b128dc1e0c3fff9588b5412d46:'+str(p)])
    return data
r94=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",pin94(decision94/'replay.md').decode(),re.M|re.S))
side94,job94=sys.argv[1:]
assert side94 in ('source','distribution')
sys.argv[1:]=[job94]
common94=r94['common'].replace("exec(load93)",'''exec(load93.replace("target93=root/('agent.py'if side=='source'else'dist/agent.py')","target93=root/'agent_v93.py'"))''').replace("assert actual93==(root/'dist/agent.py').read_bytes()","assert actual93==(root/'agent_v93.py').read_bytes()").replace('v94-review','v94-build/panels/'+side94)
exec(common94)
target94=root/('agent.py'if side94=='source'else'dist/agent.py')
raw94=target94.read_bytes()
assert not target94.is_symlink() and 0<len(raw94)==899923<900000
assert sha(raw94)=='22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da' and raw94==propose94('SP')==subprocess.check_output(['git','show','6914ec8d568617b4c0b8932cd48e4a01ea272c8d:forks/fork_4/agent.py'])
original94=propose94
def propose94(tag):
    if tag!='SP':return original94(tag)
    x=target94.read_bytes()
    assert x==raw94
    return x
def wanted94(name):return json.loads(pin94(decision94/'out'/(name+'.json')))
release94=root/'analysis/v94-build/out'
def publish94(name,data):(release94/(name+'.json')).write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
files94=dict(prior='prior',sample='full',repeat='independent',four='new',arms='arms',fasttrial='novel',snap='snapshots',protect='protect shelves currency',origs='candidates timing')
body94=r94[job94]
if job94=='origs':
    body94=body94[:body94.index('with tempfile.TemporaryDirectory')]+body94[body94.index('rows={}'):]
exec(body94)
for name94 in files94[job94].split():
    measured=read(name94)
    planned=wanted94(name94)
    if name94=='timing':
        assert len(measured)==24 and {k:v['returns']for k,v in measured.items()}=={k:v['returns']for k,v in planned.items()}
        publish94('predicate-'+side94,measured)
    else:assert measured==planned,(side94,job94,name94)
    print(side94,job94,name94,'verified',flush=True)
assert raw94==target94.read_bytes()
(work/(job94+'.ok')).write_text(sha(raw94))
CHECK94
)"
panel94(){
    local folder=/tmp/oro-f4-v1/v94-build/log
    python3 -IB - "$1" "$2" <<< "$SELECT94" > "$folder/$1-$2" 2>&1 || { tail -n 12 "$folder/$1-$2"; return 1; }
}
export -f panel94
for job in prior sample repeat four fasttrial arms protect snap origs;do for side in source distribution;do echo "$side" "$job";done;done | xargs -P 4 -n2 bash -c 'panel94 "$0" "$1"'
```

## Collect after all other checks

Run this after the historical, physical, timing, new shop and state checks finish. Reproduced maps stay in scratch. The manifest references the exact earlier bytes.

```bash
python3 -IB - <<'SUMMARY94'
from pathlib import Path
import json,csv,hashlib
from collections import Counter
root=Path('forks/fork_4')
out=root/'analysis/v94-build/out'
plan=root/'analysis/v94-plan/out'
scratch=Path('/tmp/oro-f4-v1/v94-build')
def read(p):return json.loads(p.read_bytes())
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(r):return sha(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':')).encode())
def write(n,d):(out/(n+'.json')).write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
def fetch(n):return read(out/(n+'.json'))
def earlier(n):return read(plan/(n+'.json'))
reports={}
for side in ('source','distribution'):
    physical=root/('agent.py' if side=='source'else'dist/agent.py')
    selected=scratch/'panels'/side
    assert sha(physical.read_bytes())==earlier('verified')['candidate']['sha']
    retained=earlier('retained')
    tests=fetch('properties')[side]
    assert len(retained)==12
    for job,items in retained.items():
        assert tests['jobs'][job]>0
        for name,h in items.items():
            raw=(scratch/'physical'/side/'out'/name).read_bytes()
            assert sha(raw)==h==tests['observed'][name],(side,job,name,h,sha(raw))
    jobs=sorted(f.stem for f in selected.glob('*.ok')if f.read_text()==tests['sha'])
    assert jobs==sorted('prior sample repeat four fasttrial arms protect snap origs'.split())
    hashes={}
    for name in 'full independent new prior currency shelves arms novel snapshots protect candidates'.split():
        actual=(selected/'out'/(name+'.json')).read_bytes()
        assert actual==(plan/(name+'.json')).read_bytes()
        hashes[name]=sha(actual)
    result={}
    for prefix in ('fresh','edge'):
        doc=fetch(prefix+'-'+side)
        current=doc['base']|doc['delta']
        assert digest(current)==doc['digest']
        result[prefix]=dict(n=len(current),changed=len(doc['delta']),baseline=digest(doc['base']),after=doc['digest'])
    reports[side]=dict(jobs=jobs,retained=retained,matched=hashes,additional=result)
assert reports['source']==reports['distribution']
for prefix in ('fresh','edge'):assert fetch(prefix+'-source')==fetch(prefix+'-distribution')
write('selection',reports)
t=fetch('fresh-source')
cases=[]
summary={}
for k,b in sorted((t['base']|t['delta']).items()):
    a=t['base'][k]
    j,f,task,mode=k.split('/')
    r=dict(case=k,store=j,field=f,task=task,mode=mode,before=a['path'],after=b['path'],closed=b['closed'],calls=b['calls'],messages=b['contacts'],first_edit=next((i+1 for i,e in enumerate(b['wire']) if e['code']=='B'),''),hold=any(s['after']['hold']for s in b['events']),requested=b['query'])
    cases.append(r)
    for axis,value in [('store',j),('form',task),('path',mode),('condition',f)]:
        row=summary.setdefault((axis,value),Counter())
        row.update(n=1,changed=a!=b,old_sales='P'in a['path'],new_sales='P'in b['path'],old_calls=a['calls'],calls=b['calls'],contacts=b['contacts'],old_contacts=a['contacts'],old_open=not a['closed'],unfinished=not b['closed'])
def save(name,rows):
    with (out/(name+'.csv')).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
save('fresh-cases',cases)
save('fresh-summary',[dict(axis=k,value=v,**counts)for (k,v),counts in sorted(summary.items())])
print(reports['source']['additional'],t['control'],t['current'])
SUMMARY94
```
