import pickle, json, sys
eps = pickle.load(open(sys.argv[1], 'rb'))
name, task, val = sys.argv[2], sys.argv[3], sys.argv[4]
steps = [int(x) for x in sys.argv[5].split(',')]
for e in eps:
    if e['name'] != name or e['task'] != task or not e['val'].startswith(val): continue
    for s in e['body']['interaction']:
        if s['step_index'] not in steps: continue
        for c in s['calls']:
            print(f"[{s['step_index']}] {c['tool_name']} {json.dumps(c['args'])}")
            print(json.dumps(c['observation'], indent=1, ensure_ascii=False)[:4000])
