import sys, json, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-per-task/run')
sys.path.insert(1, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-per-task')
mod = __import__('agent_v8')
from load import feedback, items
class X(mod.CatalogRows):
    pass
PID = re.compile(r'p-[0-9a-f]{12}')
rows = [json.loads(l) for l in open('/work/_tensor/oro/private/oro/forks/fork_2/analysis/race51_field_rows.jsonl')]
eids = {(r[0], r[2][:8], r[3]): (r[6], r[5]) for r in items(51)}
for r in rows:
    if r['agent'] != 'train' or r['stage'] not in ('ending', 'choice'):
        continue
    eid, sc = eids[('train', r['validator'][:8], r['task'])]
    b = feedback(51, eid)
    x = X(); x._state(); x.stock_key = None; x.trace = []
    carted = []
    last = None
    for st in b['interaction']:
        for c in st['calls']:
            x.absorb(c.get('observation'))
            tn = c['tool_name']
            ids = PID.findall(json.dumps(c.get('args')))
            lower = tn.lower()
            is_read = any(w in lower for w in ('read', 'describe', 'technical', 'inspect', 'detail', 'spec', 'view', 'look', 'open', 'info', 'compare', 'offer'))
            if ids and not is_read:
                carted.append((st['step_index'], tn, ids))
            last = (st['step_index'], tn)
    ids_c = sorted({i for _, _, ids in carted for i in ids})
    inf = [i for i in ids_c if i in x.full]
    print(r['stage'][:6], r['validator'][:4], r['task'], b['termination_code'][:12], 'steps', sc, 'full', len(x.full), 'carted', len(ids_c), 'carted&full', len(inf), 'cart-tools', sorted({t for _, t, _ in carted}), 'last', last)
