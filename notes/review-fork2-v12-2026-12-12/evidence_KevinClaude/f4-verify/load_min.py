import json, gzip, glob, sys, pickle, collections, os
raw = sys.argv[1]; out = sys.argv[2]
sel = json.load(open(raw + '/race-selection.json'))['agents']
runs = []
for a in sel:
    p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(p):
        continue
    doc = json.load(gzip.open(p))
    body = doc.get('body') or {}
    groups = body.get('generated_results') or body.get('validator_results') or []
    for g in groups:
        items = (g.get('items') or {}).get('items') if isinstance(g.get('items'), dict) else g.get('items')
        for it in items or []:
            eid = it.get('episode_result_id')
            if not eid: continue
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            b = json.load(gzip.open(ps[0]))['body']
            steps = []
            for st in b.get('interaction') or []:
                calls = []
                for c in st.get('calls') or []:
                    calls.append((c.get('tool_name'), c.get('args'), c.get('observation')))
                steps.append({'i': st.get('step_index'), 'calls': calls, 'shopper': st.get('shopper_message'), 'msg': st.get('message')})
            runs.append({'agent': a['agent_name'], 'agent_id': a['agent_version_id'], 'validator': it.get('validator_hotkey'),
                         'task': b.get('task_id'), 'passed': bool(b.get('passed')), 'cat': b.get('failure_category'),
                         'term': b.get('termination_code'), 'end': b.get('end_reason'), 'step_count': b.get('step_count'),
                         'steps': steps})
pickle.dump(runs, open(out, 'wb'))
print(raw, len(runs), 'runs', len({r['task'] for r in runs}), 'tasks', len({r['agent'] for r in runs}), 'agents')
print(collections.Counter(r['term'] for r in runs).most_common())
print(collections.Counter(r['end'] for r in runs).most_common())
