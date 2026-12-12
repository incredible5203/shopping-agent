"""Part 2 coverage: how often the reconstructible basket_faults checks were actually exercised on the accepted carts."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import pickle, collections, agents, importlib.util
spec = importlib.util.spec_from_file_location('p2', '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech/p2_basket_faults.py')
src = open(spec.origin).read().split('res = collections.Counter()')[0]
exec(compile(src, 'p2_head', 'exec'))
c = collections.Counter(); qty = collections.Counter(); owners = collections.Counter()
for race in (49, 50):
    eps = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech/data/qa{race}.pkl', 'rb'))
    for e in eps:
        if not (e['passed'] and len(e['final_cart']) >= 2 and 'interaction' in e): continue
        pk, sk = keys_of(e['interaction'])
        ep = agents.episode(m, [('item', '', 1, [])]); ep.price_key, ep.stock_key = pk, sk
        calls = [cc for s in e['interaction'] for cc in s.get('calls') or []]
        for cc in calls[:-1]: ep.absorb(agents.normalize(m, cc.get('observation')))
        lines = e['final_cart']
        c['carts'] += 1; c['lines'] += len(lines)
        c['lines with stock field seen'] += sum(1 for i in lines if sk and sk in (ep.rows.get(i) or {}))
        c['lines with price read'] += sum(1 for i in lines if ep.price_of(i) is not None)
        c['lines ever flagged unavailable'] += sum(1 for i in lines if i in ep.unavailable)
        ck = ep.category_key()
        if not ck:
            cands = collections.Counter(k for r in ep.rows.values() for k, v in r.items() if isinstance(v, str) and CAT.search(k))
            ck = cands.most_common(1)[0][0] if cands else None
            if ck: ep.category_key = (lambda key: (lambda: key))(ck); c['category key by name fallback'] += 1
        labs = [str((ep.rows.get(i) or {}).get(ck) or '') for i in lines]
        c['carts with 2+ lines sharing a category label'] += len(set(labs)) < len(labs)
        c['carts with a line qty > 1'] += any(q > 1 for q in lines.values())
        ep.items = [m.Item(l or 'item', l, 1, []) for l in dict.fromkeys(labs)]
        ep.owners_seen = {}; ep.key_memo = {}
        own = ep.line_items(list(lines))
        c['lines mapped to an item by v11 line_items'] += len(own)
        c['category key found'] += bool(ck)
print(dict(c))
