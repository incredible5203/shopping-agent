# Repeat the v92 plan on both physical paths

Use the private repository root. Read each artifact independently. Reverse the execution order in the distribution and compare each row with its original expected decision. Recovery panels project to their original comparable fields. Keep actual digests and raw timing samples.

```bash
python3 -IB - <<'TEST92'
from pathlib import Path
import re,subprocess
file92=Path('forks/fork_4/analysis/v92-plan/replay.md')
assert file92.read_bytes()==subprocess.check_output(['git','show','f8ab808e3575edcef9de09fd10322cbdd6a5fb65:'+str(file92)])
stages92=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",file92.read_text(),re.M|re.S))
code92=stages92['common']
code92=code92.replace("raw=(root/'agent.py').read_bytes()","raw=(root/'agent_v91.py').read_bytes()").replace("assert raw==(root/'dist/agent.py').read_bytes()==build91","assert raw==build91").replace("assert base==(root/rel).read_bytes()==subprocess","assert base==subprocess")
exec(code92.replace('v92-review','v92-build/lab'))
exec(stages92['construction'])
assert sha(candidate('KMPJ'))=='025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4'
initial92=candidate('KMPJ')
def corrected(tag):
    data=initial92.decode()
    if tag=='V':return initial92
    s=data.index('      q=self.request.strip().lower()',data.index('  def basket_effect('))
    t=data.index('    if self.basket_key()!=od:',s)
    part=data[s:t]
    if 'K'in tag:
        part=part.replace('fields','fs').replace('changed','bad')
        tag=tag[1:]
    cond=" or 'currency'in z and(type(c:=z['currency'])!=str or c.upper()!=str(self.rows[i].get('currency',c)).upper())"
    if tag=='C':part=one(part,'_cart_refused(z)', '_cart_refused(z)'+cond)
    elif tag=='I':part=one(part,'and not self.unclear and not any','and not self.unclear and (not u or u==self.rows[i].get(\'currency\')) and not any')
    elif tag=='W':part=one(part,'and not self.unclear and not any','and not self.unclear and u==self.rows[i].get(\'currency\') and not any')
    else:assert not tag
    return (data[:s]+part+data[t:]).encode()
final92=corrected('KC')
assert sha(final92)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'
from concurrent.futures import ProcessPoolExecutor
ref92=file92.parent/'out'
dst=root/'analysis/v92-build/out'
manifest=get(ref92/'verified.json')
assert manifest['candidate']['sha']==sha(candidate('KMPJ'))
for name,hash92 in manifest['evidence'].items():assert sha((ref92/name).read_bytes())==hash92
def source92(label):
    src=root/('dist/agent.py' if label=='distribution' else 'agent.py')
    assert not src.is_symlink() and src.read_bytes()==final92
    return src.read_bytes()
def run92(task):
    label,panel=task
    exec(parts91[1],globals())
    src=source92(label)
    mod=v.load(label,src)
    if panel=='factorial':exec(stages92['shops'],globals())
    elif panel=='joint':
        exec(stages92['both'],globals())
        exec(stages92['pairs'],globals())
    elif panel=='corrections':
        exec(stages92['both'],globals())
        exec(stages92['change'],globals())
    elif panel=='later':exec(stages92['later'].split('arms={}')[0].replace("exec(stages92['construction'])",""),globals())
    elif panel in ('recheck','recovery'):
        exec(stages92['recheck'].split('def run92(')[0].replace("exec(stages92['construction'])",""),globals())
        if panel=='recheck':globals()['cases']=keys
        else:
            exec(parts91[2],globals())
            globals()['cases']=[(j,f,'read_'+k,'normal')for j,f,k in itertools.product((0,3),('seller','pack_size'),modes)]
    else:raise ValueError(panel)
    data=collect(mod,cases if label=='source'else list(reversed(cases)))
    actual=digest(data)
    expected=get(ref92/(panel+'.json'))
    if panel in ('recheck','recovery'):
        data=comparable(data)
        assert digest(data)==expected['KMPJ']['digest']
    else:
        planned=expected['base']|expected['arms']['KMPJ']['delta']
        assert digest(data)==digest(planned),[k for k in data if digest(data[k])!=digest(planned[k])][:4]
    assert source92(label)==src
    print(label,panel,len(data),flush=True)
    return label,panel,dict(sha=sha(src),rows=len(data),digest=digest(data),actual=actual,calls=sum(r['calls']for r in data.values()),contacts=sum(r['contacts']for r in data.values()),closed=sum(r['closed']for r in data.values()))
labels=('source','distribution')
panels=('recheck','factorial','joint','corrections','later','recovery')
results={k:{}for k in labels}
# Restore the original visit class and shop list at the start of each panel.
with ProcessPoolExecutor(max_workers=4)as pool:
    for label,panel,rec in pool.map(run92,[(s,p)for p in panels for s in labels]):
        results[label][panel]=rec
assert results['source']==results['distribution']
for label in labels:
    src=source92(label)
    ns=dict(globals())
    ns['candidate']=lambda tag:src if tag=='KMPJ' else base
    ns['save']=lambda k,d:(dst/(k+'-'+label+'.json')).write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
    exec(stages92['timing'].replace("exec(stages92['construction'])",""),ns)
    for k,item in get(dst/('parser-cost-'+label+'.json')).items():
        assert item['verdicts']==get(ref92/'parser-cost.json')[k]['verdicts']and item['delta']<20000000
(dst/'decision.json').write_text(json.dumps(results,sort_keys=True,indent=1)+'\n')
TEST92
```
