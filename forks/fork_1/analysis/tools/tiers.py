import json, re, sys, collections
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/rca'); sys.argv = ['x']
exec(open('/tmp/claude-1001/s/316611170844/rca/latent.py').read().split("rows = []")[0])
def stemw(w):
    for suf in ('ing', 'ies', 'ery', 'ed', 'es', 'y', 's'):
        if w.endswith(suf) and len(w) - len(suf) >= 4: return w[:-len(suf)]
    return w
def toks(s): return {stemw(t) for t in re.findall(r'[a-z0-9%+.]+', str(s).lower()) if len(t) > 1}
def contains(v, want): return toks(want) <= toks(v)
def tier(c, facts, catalog_has_field):
    field = keyform(c['field']); fw = set(field.split())
    exact = {k: v for k, v in facts.items() if not k.startswith('__') and keyform(k) == field}
    near = {k: v for k, v in facts.items() if not k.startswith('__') and k not in exact and fw & set(keyform(k).split())}
    want = c['value']
    def sat(v):
        if c['op'] == 'eq': return contains(v, want)
        if c['op'] == 'ne': return not contains(v, want)
        if c['op'] == 'one_of': return any(contains(v, w) for w in want)
        if c['op'] == 'ge':
            try: return float(re.findall(r'[\d.]+', str(v))[0]) >= float(re.findall(r'[\d.]+', str(want))[0])
            except Exception: return False
    if exact:
        r = [sat(v) for v in exact.values()]
        return 'A exact' if all(r) else 'X exact-contradicts' if not any(r) else 'B exact-mixed'
    if near:
        r = [sat(v) for v in near.values()]
        return 'C near-only' if any(r) else 'X near-contradicts'
    return 'D unstated' if catalog_has_field else 'E field absent store-wide'
out = collections.Counter(); detail = []
for label, path in (('cruz', f'{S}/cruz/feedback-problems.json'), ('venus', f'{S}/venus-problems/feedback-v10q.json')):
    for ep, rr in json.load(open(path)).items():
        fb = rr.get('feedback') or {}; spec = r.GOAL_SPECS[rr['item']]; recs = {}
        for st in fb.get('interaction') or []:
            for c in st.get('calls') or []: find_records(c.get('observation'), recs)
        cart = [i for i in bought(fb) if i]
        ok = (fb.get('failure_category') or 'passed') == 'passed'
        if fb.get('termination_code') != 'placed_order' or not cart: out[(label, 'pass' if ok else 'FAIL', 'declined')] += 1; continue
        facts = recs.get(cart[0], {})
        seen_keys = {keyform(k) for f in recs.values() for k in f}
        ts = [tier(c, facts, keyform(c['field']) in seen_keys) for c in spec['constraints']]
        aisle_ok = contains(facts.get('__aisle', ''), spec['aisle']) or contains(spec['aisle'], facts.get('__aisle', ''))
        worst = max(ts + ([] if aisle_ok else ['Y wrong aisle']), key=lambda t: 'AEBCDXY'.index(t[0]))
        out[(label, 'pass' if ok else 'FAIL', worst)] += 1
        detail.append((label, rr['item'], 'pass' if ok else 'FAIL', worst, ts))
for k in sorted(out): print(k, out[k])
print()
for d in sorted(detail):
    if d[3][0] not in 'AE': print(d)
