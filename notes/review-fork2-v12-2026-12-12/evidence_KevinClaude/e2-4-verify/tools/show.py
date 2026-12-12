import pickle, json, sys
eps = pickle.load(open(sys.argv[1], 'rb'))
name, task, val = sys.argv[2], sys.argv[3], sys.argv[4]
width = int(sys.argv[5]) if len(sys.argv) > 5 else 300
for e in eps:
    if e['name'] != name or e['task'] != task or not e['val'].startswith(val): continue
    b = e['body']
    print(name, task, e['val'][:8], 'passed', b['passed'], b['termination_code'], b['failure_category'], 'steps', b['step_count'])
    for s in b['interaction']:
        for c in s['calls']:
            print(f"  [{s['step_index']}] {c['tool_name']} {json.dumps(c['args'])[:200]}")
            print(f"       obs: {json.dumps(c['observation'])[:width]}")
        if s.get('message'): print(f"       MSG: {s['message']}")
        if s.get('shopper_message'): print(f"       REPLY: {s['shopper_message']}")
