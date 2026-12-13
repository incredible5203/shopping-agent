"""Compact per-run cache of a race harvest (read-only on harvest). Output: pickle of runs with calls."""
import sys, json, gzip, glob, os, pickle
sys.dont_write_bytecode = True
raw, out = sys.argv[1], sys.argv[2]
sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
runs = []
for a in sel:
    p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(p):
        print('missing problems', a['agent_name']); continue
    doc = json.load(gzip.open(p))
    for g in (doc.get('body') or {}).get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            eid = it.get('episode_result_id')
            f = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
            if not f or not os.path.exists(f):
                continue
            b = json.load(gzip.open(f))['body']
            steps = []
            for s in b.get('interaction') or []:
                steps.append({'i': s.get('step_index'), 'calls': [(c.get('tool_name'), c.get('args'), c.get('observation')) for c in s.get('calls') or []],
                              'sm': s.get('shopper_message')})
            runs.append({'agent': a['agent_name'], 'avid': a['agent_version_id'], 'eid': eid, 'task': b.get('task_id'), 'world': b.get('family') or '',
                         'val': (it.get('validator_hotkey') or '')[:6], 'passed': bool(b.get('passed')), 'cat': b.get('failure_category'),
                         'term': b.get('termination_code'), 'nsteps': b.get('step_count') or 0, 'steps': steps, 'item_family': it.get('family')})
pickle.dump(runs, open(out, 'wb'))
print(len(runs), 'runs', len({r['agent'] for r in runs}), 'agents')
