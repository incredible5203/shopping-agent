import json, collections
HERE='/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/'
def load_rows():
    rows=[json.loads(l) for l in open(HERE+'digest-tests.jsonl')]
    return [r for r in rows if r.get('family')=='multi']
def fn(r):
    n=r['node']
    return n.split('::')[2].split('[')[0] if n.startswith('pytest::') else n.split('::')[1]
def line_key(l):
    if not isinstance(l, dict): return json.dumps(l, sort_keys=True)
    pid = l.get('id', l.get('product_id'))
    sku = l.get('sku', l.get('variant'))
    qty = l.get('how_many', l.get('quantity', 1))
    price = l.get('price', l.get('price_at_order'))
    return (str(pid), str(sku), qty, price)
def norm_order(o):
    if o is None: return None
    v = o.get('value')
    if o.get('source') == 'terminal_calls':
        return ('calls', json.dumps(v, sort_keys=True))
    out = {}
    for field in ('orders', 'purchases', 'bought', 'order_info'):
        if field not in v: continue
        items = []
        for entry in v[field]:
            if isinstance(entry, list):
                items.append(('basket', tuple(sorted(line_key(x) for x in entry))))
            elif isinstance(entry, dict) and 'lines' in entry:
                items.append(('basket', tuple(sorted(line_key(x) for x in entry['lines'])), entry.get('charged'), entry.get('fee'), entry.get('via')))
            elif isinstance(entry, dict):
                items.append(('line', line_key(entry), entry.get('options')))
            else:
                items.append(('raw', json.dumps(entry, sort_keys=True)))
        out[field] = tuple(sorted(items, key=str))
    return tuple(sorted(out.items()))
def oracle():
    O = collections.defaultdict(list)
    for l in open(HERE+'verdicts-live.jsonl'):
        v = json.loads(l)
        if v['identity'] in ('multi_optimizer.constraint_table.v21', 'multi_optimizer.basket_frontier.v19'):
            O[v['node']].append(v)
    return O
def deltas(r):
    if 'res' not in r: return None
    (s0, s1), (i0, i1) = r['res']['steps'], r['res']['inf']
    return ((s1 or 0) - (s0 or 0), (i1 or 0) - (i0 or 0))
