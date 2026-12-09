import json, re, sys, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as r
S = '/tmp/claude-1001/s/316611170844'
def norm(s): return ' '.join(re.split(r'[^a-z0-9%+.\-/]+', str(s).lower().replace('_', ' '))).strip()
def stem(w): return w[:-1] if w.endswith('s') and len(w) > 3 else w
def keyform(k): return ' '.join(stem(w) for w in norm(k).replace('-', ' ').split())
def find_records(obs, out):
    if isinstance(obs, dict):
        ident = next((v for k, v in obs.items() if isinstance(v, str) and re.fullmatch(r'p-[0-9a-f]{6,}', v)), None)
        facts = obs.get('facts') or obs.get('item_details')
        if ident and isinstance(facts, dict):
            out.setdefault(ident, {}).update(facts)
            for k in ('aisle_name', 'category', 'item_shelf'):
                if obs.get(k): out[ident]['__aisle'] = obs[k]
        elif ident:
            for k in ('aisle_name', 'category', 'item_shelf'):
                if obs.get(k): out.setdefault(ident, {})['__aisle'] = obs[k]
        for v in obs.values(): find_records(v, out)
    elif isinstance(obs, list):
        for v in obs: find_records(v, out)
def bought(fb):
    last = None
    for st in fb.get('interaction') or []:
        for c in st.get('calls') or []:
            o = c.get('observation')
            if isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and any(any(re.search(r'qty|units|count|how_many|held', kk) for kk in x) for x in v):
                        last = [x.get('id') or x.get('item_id_code') or x.get('item_product_id') for x in v]
                    elif isinstance(v, list) and not v and re.search(r'line|selection|content', k): last = []
    return last or []
def values(v): return [x.strip() for x in re.split(r'[,/;]|\band\b', str(v)) if x.strip()]
def judge(c, facts):
    field = keyform(c['field'])
    exact = {k: v for k, v in facts.items() if not k.startswith('__') and keyform(k) == field}
    neighbour = {k: v for k, v in facts.items() if not k.startswith('__') and k not in exact and (set(field.split()) & set(keyform(k).split()))}
    want = c['value']
    def ok(v):
        vs = [norm(x) for x in values(v)]
        if c['op'] == 'eq': return norm(want) in vs or norm(v) == norm(want)
        if c['op'] == 'ne': return norm(want) not in vs
        if c['op'] == 'one_of': return any(norm(w) in vs for w in want)
        if c['op'] == 'ge':
            try: return float(re.findall(r'[\d.]+', str(v))[0]) >= float(re.findall(r'[\d.]+', str(want))[0])
            except Exception: return False
        return False
    if exact:
        res = [ok(v) for v in exact.values()]
        if all(res): return 'stated-match'
        if any(res): return 'stated-conflict'
        return 'stated-contradiction'
    if c['op'] == 'ne': return 'unstated(ne)'
    return 'neighbour-only' if neighbour else 'unstated'
rows = []
for label, path in (('cruz', f'{S}/cruz/feedback-problems.json'), ('venus', f'{S}/venus-problems/feedback-v10q.json')):
    for ep, rr in json.load(open(path)).items():
        fb = rr.get('feedback') or {}
        spec = r.GOAL_SPECS.get(rr['item'])
        recs = {}
        for st in fb.get('interaction') or []:
            for c in st.get('calls') or []: find_records(c.get('observation'), recs)
        cart = [i for i in bought(fb) if i]
        outcome = fb.get('failure_category') or 'passed'
        if fb.get('termination_code') != 'placed_order' or not cart:
            rows.append((label, rr['item'], outcome, 'declined', '', [])); continue
        ident = cart[0]; facts = recs.get(ident, {})
        aisle_ok = norm(facts.get('__aisle', '')) == norm(spec['aisle'])
        verdicts = [(c['field'], c['op'], judge(c, facts)) for c in spec['constraints']]
        rows.append((label, rr['item'], outcome, 'bought', 'aisle-ok' if aisle_ok else f"aisle {facts.get('__aisle')}", verdicts))
summary = collections.Counter()
for label, task, outcome, end, aisle, verdicts in rows:
    if end != 'bought': summary[(label, outcome, 'declined')] += 1; continue
    weakest = 'stated-match'
    order = ['stated-match', 'unstated(ne)', 'neighbour-only', 'unstated', 'stated-conflict', 'stated-contradiction']
    for _, _, v in verdicts:
        if order.index(v) > order.index(weakest): weakest = v
    if aisle != 'aisle-ok': weakest = 'wrong-aisle'
    summary[(label, 'passed' if outcome == 'passed' else 'failed', weakest)] += 1
for k in sorted(summary): print(k, summary[k])
print()
for label, task, outcome, end, aisle, verdicts in sorted(rows):
    if end == 'bought' and (outcome == 'passed') and any(v not in ('stated-match', 'unstated(ne)') for _, _, v in verdicts):
        print('LATENT', label, task, outcome, aisle, verdicts)

print('\n=== detail')
want = sys.argv[1:]
for label, path in (('cruz', f'{S}/cruz/feedback-problems.json'), ('venus', f'{S}/venus-problems/feedback-v10q.json')):
    for ep, rr in json.load(open(path)).items():
        if rr['item'] not in want: continue
        fb = rr.get('feedback') or {}; recs = {}
        for st in fb.get('interaction') or []:
            for c in st.get('calls') or []: find_records(c.get('observation'), recs)
        cart = [i for i in bought(fb) if i]
        if not cart: print(label, rr['item'], rr['run'], fb.get('failure_category') or 'passed', 'no purchase'); continue
        spec = r.GOAL_SPECS[rr['item']]
        print(label, rr['item'], rr['run'], fb.get('failure_category') or 'passed', '| spec', spec['aisle'], [(c['field'], c['op'], c['value']) for c in spec['constraints']])
        print('     facts', json.dumps(recs.get(cart[0], {}), ensure_ascii=False)[:700])
