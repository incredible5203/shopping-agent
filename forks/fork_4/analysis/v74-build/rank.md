# v74 · Action allowance and conflicting attributes

[Measurements](out/rank-fresh.json) · [Prior review alternatives](../v73-build/rank.md)

Freeze the merchant history immediately before a suspect first addition. Recompute the suffix using the real work loop, order checks and end routine with simulated proposals. The eight successful original tasks come from eight worlds. The revised instruction controls the maximum loop iterations, not the environment step count. An individual row records final grade, grade before the end routine, loop proposals, new steps, extra contacts, suggested ID and purchase count. The 18 boundary rows add approval, answer and wire digest.

The same rigid script on unchanged v74 buys zero of eight throughout. When that script independently checks the alternative after its first addition, all eight complete at all five iteration limits on v73, source and distribution. The cue with a cooperative response gives the same order counts. Both need four iterations to get all eight before the final routine. At three, both use 33 merchant steps including recovery across the eight. At four, they use 89. The strict and early hold experiments finish all eight before fallback at three iterations with 73 steps. At two they depend on recovery and use 17 steps. An ignored hold still buys eight on recovery with 32 steps. A larger loop budget therefore changes which routine finishes the task. This panel alone cannot establish that an early intervention improves a live policy.

The separate boundary panel compares compatible aliases, incompatible case and whitespace variants, other fields, missing evidence, quantity, approval, budget, stock and different categories. Both cue and hold order with the two contradictory aliases and the earlier conflicting fixture. Strict withholds on all three while admitting the compatible alias. The literal-key fixture cannot settle which conflicting field is authoritative. A general remedy needs conflict-aware, quantity- and cost-checked evidence at the current revision, then a bounded repair and a subsequent permission check. The output preserves each wire digest and counts simulator orders separately from grades. No candidate from this diagnostic is installed.

```bash
python3 -IB - <<'PY'
from pathlib import Path
import ast,types,itertools,json,sys,hashlib
b74=Path('forks/fork_4/analysis/v73-build')
def read74(p):return json.loads(p.read_bytes())
def sha74(b):return hashlib.sha256(b).hexdigest()
def rec74(name,pin):
    md=(b74/(name+'.md')).read_bytes()
    assert sha74(md)==pin
    return md.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
root=b74.parents[1]
v73='c630a386f5f8aea2e03c7e647987e4e3f88933bb8a541a2b014a54d0f424b730'
current_pin='7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9'
paths74=dict(v73=root/'agent_v73.py',source=root/'agent.py',dist=root/'dist/agent.py')
pins=dict(v73=v73,source=current_pin,dist=current_pin)
def code74(k):
    raw=paths74[k].read_bytes()
    assert sha74(raw)==pins[k]
    return raw.decode()
for k in paths74:code74(k)
r=rec74('rank','14e645a55bffcbcffecf6fb5f2c6bf6e3240b2c36ced0e79747c4b362f8b5bee')
s=r[:r.index("out={'files':")]+r[r.index('def new(name):'):r.index("names='normal missing")]+r[r.index('def alter(which):'):r.index("out['fresh']={}")]
s=s.replace("src=verified('agent.py',v73)", "src=verified('agent.py',current_pin)").replace("dist=verified('dist/agent.py',v73)","dist=verified('dist/agent.py',current_pin)").replace("'v73':src","'v73':verified('agent_v73.py',v73).decode(),'source':src")
exec(s)
def sweep(tags):
    by={}
    for arm,pol in tags:
        key=arm+'/'+pol
        by[key]={}
        for n in (1,2,3,4,8):
            panel=cohort(arm,pol,ks=success,n=n)
            by[key][n]=dict(summary=brief(panel),rows={k:compact(r) for k,r in panel.items()})
    return by
budgets=sweep([('v73','repair'),('source','repair'),('dist','repair'),('source','follow'),('cue','follow'),('hold','follow'),('strict','follow'),('hold','ignore')])
assert budgets['v73/repair']==budgets['source/repair']==budgets['dist/repair']
shapes='normal tea woven unknown unknown_bad missing two twins budget sold short_stock new_conflict approval'.split()
extra={'agree':{'Tint':'slate'},'opposite':{'Tint':'sand'},'padding':{' tint ':'sand'},'other':{'finish':'sand'},'dimension':{'tint (secondary)':'sand'}}
results={}
for arm in ('v73','source','dist','strict','cue','hold'):
    rows=results[arm]={}
    for name in shapes+list(extra):
        c,t=new('normal' if name in extra else name)
        if name in extra:
            target=[p for p in c['products'] if 'R-100'in p.values()]
            assert len(target)==1
            target[0]['facts'].update(extra[name])
        row=continuation(get(arm),c,t)
        rows[name]=compact(row)+[row['approved'],row['answered'],row['wire']]
assert results['v73']==results['source']==results['dist']
print(json.dumps(dict(pins=pins,worlds=len({r['world'] for r in success.values()}),budgets=budgets,shapes=results,extra=extra),sort_keys=True,indent=2))
PY
```
