"""Build a compact per-run cache for a race: all agents, all items. Usage: build_cache.py RACE OUT.pkl"""
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v15wf/remaining-verify/scripts')
from load52 import *
r = int(sys.argv[1]); out = sys.argv[2]
runs = []
tools = collections.defaultdict(collections.Counter)
for ag in agents(r):
    try:
        its = items(r, ag)
    except Exception as e:
        print('skip', ag, e); continue
    for it in its:
        b = fb(r, it['episode_result_id'])
        rec = dict(aid=ag, task=it['item_id'], fam=it.get('family'), val=it.get('validator_hotkey'), verdict=it.get('verdict_status'),
                   eid=it['episode_result_id'], steps=it.get('step_count'))
        if b:
            rec.update(fail=b.get('failure_category'), term=b.get('termination_code'), end=b.get('end_reason'), bsteps=b.get('step_count'))
            ev = []
            for s in b.get('interaction') or []:
                for c in s.get('calls') or []:
                    ev.append((s.get('step_index'), c.get('tool_name'), c.get('args'), c.get('observation'), s.get('shopper_message'), s.get('message')))
                    tools[it.get('family')][c.get('tool_name')] += 1
                if not (s.get('calls') or []):
                    ev.append((s.get('step_index'), None, None, None, s.get('shopper_message'), s.get('message')))
            rec['ev'] = ev
        runs.append(rec)
pickle.dump({'runs': runs, 'tools': {k: dict(v) for k, v in tools.items()}}, open(out, 'wb'))
print(len(runs), 'runs')
for f, c in tools.items():
    print(f, sorted(c.items(), key=lambda x: -x[1])[:25])
