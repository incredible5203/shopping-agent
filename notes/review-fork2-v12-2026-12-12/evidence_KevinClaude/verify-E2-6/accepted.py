import pickle, json, collections
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-6/eps908.pkl','rb'))
CART, BUY, REF = 'HoldSelection', 'OrderItem', 'RefuseNow'
tools = collections.Counter()
acc = collections.Counter(); bought_by = collections.defaultdict(list)
note_runs = []
steps = collections.Counter()
for e in eps:
    b = e['body']; steps[b['step_count']] += 1
    cart = {}
    saw_note = None
    for st in b['interaction']:
        for c in st['calls']:
            tools[c['tool_name']] += 1
            if c['tool_name'] == CART:
                obs = c.get('observation') or {}
                bag = None
                if isinstance(obs, dict):
                    for v in obs.values():
                        if isinstance(v, dict) and 'your_bag' in v: bag = v['your_bag']
                if bag is not None:
                    cart = {r['id']: r.get('number') for r in bag}
            if 'loosened up on color' in json.dumps(c.get('observation')) and saw_note is None:
                saw_note = (st['step_index'], c['tool_name'])
    if b['passed']:
        for k in cart: acc[k] += 1; bought_by[k].append(f"{e['agent']}/{e['group']}")
    note_runs.append((e['agent'], e['group'], b['passed'], saw_note, b['termination_code'], b['step_count'], dict(cart)))
print('tools:', dict(tools))
print('step_count distribution:', sorted(steps.items()), 'n=', sum(steps.values()))
print('accepted (bought in passing runs):', dict(acc))
print('p-0c8017cd7c16 bought by:', bought_by.get('p-0c8017cd7c16'))
print()
for r in note_runs:
    if r[3]: print('NOTE', r)
print('runs with colour-relaxation note:', sum(1 for r in note_runs if r[3]), 'of', len(note_runs))
