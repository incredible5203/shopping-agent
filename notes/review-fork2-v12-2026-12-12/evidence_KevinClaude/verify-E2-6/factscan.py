"""Re-implements v8's _fact_block test (agent_v8.py: nested dict with >=2 scalar non-bool values) and scans every
observation of a run for listing nodes that would enter self.full. Independent of the earlier replay engine."""
import pickle, json, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-6/eps908.pkl','rb'))
def fact_block(node):
    if not isinstance(node, dict): return None
    best = None
    for v in node.values():
        if isinstance(v, dict) and len(v) >= 2:
            sc = {k: x for k, x in v.items() if isinstance(x, (str, int, float)) and not isinstance(x, bool)}
            if len(sc) >= 2 and (best is None or len(sc) > len(best)): best = sc
    return best
def walk(node, out, step, depth=0):
    if depth > 6: return
    if isinstance(node, dict):
        i = node.get('id')
        if isinstance(i, str) and i.startswith('p-'):
            if fact_block(node): out.setdefault(i, step)
            return
        for v in node.values(): walk(v, out, step, depth + 1)
    elif isinstance(node, list):
        for v in node: walk(v, out, step, depth + 1)
for agent, g in (('train', 0), ('train', 1), ('sasu_v8', 0), ('sasu_v8', 1)):
    e = [x for x in eps if x['agent'] == agent and x['group'] == g][0]
    full = {}
    tools_on = {}
    for st in e['body']['interaction']:
        for c in st['calls']:
            walk(c.get('observation'), full, st['step_index'])
            a = c.get('args') or {}
            for v in a.values():
                if v == 'p-0c8017cd7c16': tools_on.setdefault(c['tool_name'], []).append(st['step_index'])
    print(agent, g, 'passed', e['body']['passed'], '| listings that would enter full:', len(full), sorted(full.items(), key=lambda x: x[1])[:12])
    print('    calls naming p-0c8017cd7c16:', tools_on, '| p-0c8017cd7c16 in full:', 'p-0c8017cd7c16' in full)
