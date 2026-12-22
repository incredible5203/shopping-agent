# Validate the selected v93 policy

Run from the private repository root with both physical files and the pinned plan. Use the same checkout and scratch directory as [the build](replay.md). Each arm is constructed from the frozen v92 reference, except that every selected arm reads the corresponding real file and checks the committed bytes. The two physical runs use different ordering in the full and independent panels. The comparison below includes action arguments, transcript digests, contacts, closure, correction and inference cost. Rejected trial arms remain local probes. No paid calls occur.

## Run comparisons

```bash
set -euo pipefail
export CHECK93="$(cat <<'CHECK93'
from pathlib import Path
import sys,re,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v93-plan/replay.md'
assert p.read_bytes()==subprocess.check_output(['git','show','2f8a3fa06e8b8b933a06788470d3f803e769b5ad:'+str(p)])
r93=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.M|re.S))
side,task=sys.argv[1:3]
assert side in ('source','distribution')
target93=root/('agent.py'if side=='source'else'dist/agent.py')
common93=r93['common'].replace("assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()","assert base==(root/'agent_v92.py').read_bytes()").replace("assert base==(root/name).read_bytes()==subprocess","assert base==subprocess").replace('v93-review','v93-build/selected/'+side)
exec(common93)
exec(r93['construction'])
planned93=root/'analysis/v93-plan/out'
official93=root/'analysis/v93-build/out'
def wanted93(name):return get(planned93/(name+'.json'))
def publish93(name,r):(official93/(name+'.json')).write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
original93=candidate93
actual93=target93.read_bytes()
assert actual93==original93('KSO')==subprocess.check_output(['git','show','2d1a40dd75bbed79d5bf71b18ce4e5e9ef835fd5:forks/fork_4/agent.py'])
assert sha(actual93)=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'and len(actual93)==899917
def candidate93(tag):
    if tag!='KSO':return original93(tag)
    x=target93.read_bytes()
    assert x==actual93
    return x

if task in ('prefix','full'):exec(r93['panels'])
body93=r93[task]
if task=='prior':
    body93=body93.replace("('source',p)for p in panels","(side,p)for p in panels").replace("max_workers=3","max_workers=2")
if task=='independent'and side=='distribution':
    body93=body93.replace("sorted(cases,reverse=True)","sorted(cases)")
if task=='full'and side=='distribution':
    storecases=sorted(storecases)
if task=='roles':
    body93=body93.replace('tree=ast.parse(base)','tree=ast.parse(actual93)').replace('code=base.decode()','code=actual93.decode()').replace('[16340,16342]','[16341,16343]')
exec(body93)
for name in {'search':['search','locals'],'timing':['gate-cost'],'roles':['role-tests']}.get(task,[task]):
    actual=read(name)
    if name=='gate-cost':
        assert {k:r['verdicts'] for k,r in actual.items()}=={k:r['verdicts']for k,r in wanted93(name).items()}
        publish93(name+'-'+side,actual)
    else:
        expected=wanted93(name)
        assert actual==expected,(name,side,[k for k in actual if actual[k]!=expected[k]])
    print('OK',name,side,flush=True)
assert actual93==target93.read_bytes()
CHECK93
)"
for j in full independent state prior currency shelves schedule scope timing search roles prefix; do for s in source distribution; do echo "$s" "$j";done;done | xargs -P 2 -n2 bash -c '
z=/tmp/oro-f4-v1/v93-build/log/$0-$1
if python3 -IB - "$0" "$1" <<< "$CHECK93" > "$z" 2>&1; then echo OK "$0" "$1"; else tail -10 "$z"|cut -c1-240;exit 1;fi'
```

## Collect after physical tests

The 26 retained groups are a subset of the 72 physical groups. Verify the per-report hashes directly. Peer reports can change with the local inventory. Check the actual peer results in each run separately.

```bash
python3 -IB - <<'SUMMARY93'
from pathlib import Path
import json,csv,hashlib
from statistics import median
root=Path('forks/fork_4')
out=root/'analysis/v93-build/out'
plan=root/'analysis/v93-plan/out'
scratch=Path('/tmp/oro-f4-v1/v93-build')
def read(p):return json.loads(p.read_bytes())
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(r):return sha(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':')).encode())
def write(n,d):(out/(n+'.json')).write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
def fetch(n):return read(out/(n+'.json'))
def earlier(n):return read(plan/(n+'.json'))
reports={}
for side in ('source','distribution'):
    physical=root/('agent.py' if side=='source'else'dist/agent.py')
    selected=scratch/'selected'/side/'out'
    assert sha(physical.read_bytes())==earlier('verified')['candidate']['sha']
    retained=earlier('retained')
    tests=fetch('properties')[side]
    subsets={}
    assert len(retained)==26
    for job,items in retained.items():
        assert tests['jobs'][job]>0
        subsets[job]={}
        for name,h in items.items():
            raw=(scratch/'physical'/side/'out'/name).read_bytes()
            if job=='scan':
                scan=json.loads(raw)
                assert scan['static_checks_pass'] and scan['sha256']==tests['sha'] and not scan['team']['unique_unexplained_matches']
            else:assert sha(raw)==h==tests['observed'][name],(side,job,name,h,sha(raw))
            subsets[job][name]=sha(raw)
    hashes={}
    for name in 'full independent state prior currency shelves schedule scope search locals role-tests prefix'.split():
        path=selected/(name+'.json')
        assert read(path)==earlier(name),name
        hashes[name]=digest(read(path))
    gate=read(selected/'gate-cost.json')
    assert gate==fetch('gate-cost-'+side)
    for k,item in gate.items():
        assert item['verdicts']==earlier('gate-cost')[k]['verdicts']
        assert item['delta']==median(item['ns']['KSO'])-median(item['ns']['V'])<20000000
    aliases=(selected/'role-alias.csv').read_bytes()
    if side=='source':(out/'role-alias.csv').write_bytes(aliases)
    assert aliases==(out/'role-alias.csv').read_bytes()
    reports[side]=dict(path=str(physical),sha=tests['sha'],panels=hashes,retained=subsets,aliases=sha(aliases),cpu=max(x['delta']for x in gate.values()))
assert reports['source']['panels']==reports['distribution']['panels']
write('decision',reports)
print(reports['source']['cpu'],reports['distribution']['cpu'])
SUMMARY93
```
