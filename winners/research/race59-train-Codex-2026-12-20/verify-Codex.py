"""Reconcile released score windows, both feedback inventories and auxiliary archive integrity."""
import hashlib,json,sys,subprocess
from pathlib import Path
w=Path(sys.argv[1]).resolve()
l=Path(__file__).parent.resolve()
read=lambda p: json.loads(p.read_bytes())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
roster=read(l/'roster-Codex.json')
base=read(l/'dialogue-Codex.json')
checks={}
pub=read(l/'history-Codex.json')['races']
assert pub[0]['race_number']==59 and pub[0]['suite_id']==160
for r in (57,58,59):
    raw=read(w/f'official/race{r}.json')
    roster_r=raw['qualifiers']
    meta=raw['race']
    assert meta['race_id']==next(x['race_id']for x in pub if x['race_number']==r and x['suite_id']==160)
    def row(person):
        return {k:person[k]for k in ('agent_name','agent_version_id','version_number','race_rank','race_score','qualifying_score','weighted_score')}|dict(raw_rank=person['window'][0]['rank'])
    checks[r]=dict(visible=len(roster_r),overall=[row(q)for q in roster_r if q['race_rank']==1],
                   best=[row(q)for q in roster_r if q['window'][0]['rank']==1],
                   train=[row(q)for q in roster_r if q['agent_name']=='train'],markety=[row(q)for q in roster_r if q['agent_name']=='Markety'])
assert checks[59]['train'][0]['agent_version_id']==roster['agent_version_id']
assert all(p['race_id']==meta['race_id'] for p in roster['problems'])and len(roster['problems'])==90
assert len(roster['generated_results'])==len({g['identity']['validator_hotkey'] for g in roster['generated_results']})==2
for g in roster['generated_results']:
    assert g['identity']['agent_version_id']==roster['agent_version_id'] and g['identity']['detail_released'] is True
    assert len({i['item_id']for i in g['items']['items']})==90 and len(g['items']['items'])==90
assert sum(base['train59']['by'][k]['passed']for k in base['train59']['by'])==6
assert sum(x['count'] for x in base['train59']['manual'].values())==22
assert len(base['both59']['different_disclosures'])==11
assert sum(a for a,b in base['both59']['by_task'].values())==6
assert sum(b for a,b in base['both59']['by_task'].values())==38
assert all(a<=b for a,b in base['both59']['by_task'].values())
assert len(base['both59']['by_task'])==90
# Check the pre-existing source-count discrepancy without executing any winner.
parent=Path('winners')
agents=read(parent/'manifest.json')['agents']
for i in agents:
    path=parent/'agents'/i['agent_version_id']/'agent.py'
    assert digest(path)==i['sha256']
extra=sorted({p.parent.name for p in (parent/'agents').glob('*/agent.py')}-{i['agent_version_id']for i in agents})
prior='66a9cd598d374f2765d3d03343be8b28c856231a'
for name in extra:
    file=parent/'agents'/name/'agent.py'
    assert subprocess.check_output(['git','show',prior+':'+str(file)])==file.read_bytes()
assert subprocess.check_output(['git','show',prior+':winners/manifest.json'])==(parent/'manifest.json').read_bytes()
print(json.dumps(dict(races=checks,archive=dict(pinned=prior,matched=len(agents),extra=extra),
                       sha256={p.name:digest(p)for p in l.iterdir()if p.name in ('history-Codex.json','feedback-Codex.jsonl.xz','roster-Codex.json','dialogue-Codex.json')}),sort_keys=True,indent=1))
