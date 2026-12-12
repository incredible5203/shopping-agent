"""Own loader for the public race harvests (read-only). Writes a pickle of runs:
agent, task, validator, passed, term, family, pairs [(agent message, shopper reply)], cartlists [(step, key, [(pid, qty-like dict)])]."""
import gzip, json, glob, sys, re, pickle, collections
raw, out = sys.argv[1], sys.argv[2]
PID = re.compile(r'^p-[0-9a-f]{12}$')
sel = json.load(open(raw + '/race-selection.json'))['agents']
runs = []
for agent in sel:
    doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
    body0 = doc.get('body') or {}
    groups = body0.get('generated_results') or []
    items = [it for g in groups for it in ((g.get('items') or {}).get('items') or [])]
    if not items:
        for p in body0.get('problems') or []:
            for vr in p.get('validator_results') or []:
                items.append(vr)
    for item in items:
        eid = item.get('episode_result_id')
        if not eid:
            continue
        paths = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
        if not paths:
            continue
        body = json.load(gzip.open(paths[0]))['body']
        pairs, lists = [], []
        for step in body.get('interaction') or []:
            for c in step.get('calls') or []:
                obs = c.get('observation')
                if isinstance(obs, dict):
                    for k, v in obs.items():
                        if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                            pid_rows = [x for x in v if any(isinstance(val, str) and PID.match(val) for val in x.values())]
                            if pid_rows and len(pid_rows) == len(v):
                                lists.append((step.get('step_index'), c.get('tool_name'), k, v))
            if step.get('shopper_message') is not None or step.get('message') is not None:
                pairs.append((str(step.get('message') or ''), str(step.get('shopper_message') or '')))
        runs.append({'agent': agent['agent_name'], 'avid': agent['agent_version_id'], 'task': body.get('task_id'),
                     'validator': item.get('validator_hotkey'), 'passed': bool(body.get('passed')),
                     'term': body.get('termination_code'), 'family': body.get('family'), 'pairs': pairs, 'lists': lists,
                     'steps': body.get('step_count')})
pickle.dump(runs, open(out, 'wb'))
print(raw, 'runs', len(runs), 'agents', len({r['avid'] for r in runs}))
