import gzip, json, collections, re, sys
t = json.load(gzip.open('/work/_tensor/oro/private/oro/notes/qualifying-replica/data/tasks.json.gz'))
shape = collections.Counter(); decline_ok = []; confused = 0; cheapest = 0
for tid, x in t.items():
    lab = x['labels']
    dec = (lab.get('decline') or {}).get('category')
    if dec == 'correct': decline_ok.append(tid)
    lines = set()
    for k, v in (lab.get('orders') or {}).items():
        if v.get('category') == 'correct':
            lines.add(len(json.loads(k)))
    n = max(lines) if lines else None
    shape[n] += 1
    if x['shopper'].get('confused'): confused += 1
    if re.search(r'cheapest|lowest price|least expensive', x['goal_text'], re.I): cheapest += 1
print('tasks', len(t))
print('lines in correct orders (max per task):', dict(shape))
print('decline-correct tasks:', len(decline_ok), decline_ok)
print('tasks with a confused reply pool:', confused)
print('goal text names a cheapest pick:', cheapest)
print('hidden needs per task:', collections.Counter(len(x['hidden_needs']) for x in t.values()))
print('message limits:', collections.Counter(x['message_limit'] for x in t.values()))
print('step limits:', sorted(x['step_limit'] for x in t.values()))
