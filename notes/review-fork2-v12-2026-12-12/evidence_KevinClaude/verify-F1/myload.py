"""Independent loader for the F1 verification. Uses the analysis tool field_divergence.load (canonical cart/order
logic) and adds the world family and the category values of every listing seen, from my own pass over the raw
feedback. Read-only on the harvest. Usage: python3 -I myload.py RAW OUT.pkl"""
import collections, glob, gzip, json, pickle, re, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import field_divergence as FD  # noqa

raw, out = sys.argv[1], sys.argv[2]
runs = FD.load(raw)
# second pass: family, episode id, per-step messages, category strings in observations
sel = json.load(open(raw + '/race-selection.json'))['agents']
extra = []
CAT = re.compile(r'\bcategory: ([^|"\\]+?)\s*(?:\||$|")')
for agent in sel:
    doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
    for group in (doc.get('body') or {}).get('generated_results') or []:
        for item in (group.get('items') or {}).get('items') or []:
            paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
            if not paths:
                continue
            body = json.load(gzip.open(paths[0]))['body']
            cats = collections.Counter()
            msgs = []
            for step in body.get('interaction') or []:
                for call in step.get('calls') or []:
                    s = json.dumps(call.get('observation'))
                    for m in CAT.finditer(s):
                        cats[m.group(1).strip()] += 1
                    # also dict-form category keys
                    def walk(o):
                        if isinstance(o, dict):
                            for k, v in o.items():
                                if k == 'category' and isinstance(v, str):
                                    cats[v.strip()] += 1
                                walk(v)
                        elif isinstance(o, list):
                            for v in o:
                                walk(v)
                    walk(call.get('observation'))
                if step.get('shopper_message'):
                    msgs.append((step.get('step_index'), step.get('message'), step.get('shopper_message')))
            extra.append({'agent': agent['agent_name'], 'task': body['task_id'], 'family': body.get('family'),
                          'validator': item['validator_hotkey'], 'eid': item['episode_result_id'],
                          'passed': bool(body.get('passed')), 'cats': cats, 'msgs': msgs,
                          'termination': body.get('termination_code'), 'fc': body.get('failure_category')})
assert len(extra) == len(runs), (len(extra), len(runs))
for r, e in zip(runs, extra):
    assert r['agent'] == e['agent'] and r['task'] == e['task'] and r['passed'] == e['passed']
    assert [p[1] for p in r['pairs']] == [str(m[2]) for m in e['msgs']]
    r.update({k: e[k] for k in ('family', 'eid', 'cats', 'msgs', 'termination', 'fc')})
pickle.dump(runs, open(out, 'wb'))
print(raw, 'runs', len(runs), 'agents', len({r['agent'] for r in runs}), 'tasks', len({r['task'] for r in runs}))
