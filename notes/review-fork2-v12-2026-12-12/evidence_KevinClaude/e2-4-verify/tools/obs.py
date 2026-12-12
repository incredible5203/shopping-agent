import pickle, json, sys
eps = pickle.load(open(sys.argv[1], 'rb'))
name, task, val = sys.argv[2], sys.argv[3], sys.argv[4]
steps = [int(x) for x in sys.argv[5].split(',')]
grep = sys.argv[6] if len(sys.argv) > 6 else None
for e in eps:
    if e['name'] != name or e['task'] != task or not e['val'].startswith(val): continue
    for s in e['body']['interaction']:
        if s['step_index'] not in steps: continue
        for c in s['calls']:
            o = c['observation']
            print(f"[{s['step_index']}] {c['tool_name']} {json.dumps(c['args'])}")
            def emit(x):
                if isinstance(x, str):
                    if grep is None or grep in x: print('   ', x)
                elif isinstance(x, list):
                    for y in x: emit(y)
                elif isinstance(x, dict):
                    for k, v in x.items():
                        if isinstance(v, (list, dict)): emit(v)
                        else:
                            if grep is None or (isinstance(v, str) and grep in v): print('   ', k, '=', v)
            emit(o)
