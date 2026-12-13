"""J1/J2: compare pre/post-repair membership.cart_lines on every call observation of races 49-52; audit w-8e8aeb hold_item
and race-51 multi-candidate rows. Own scan of rows with >1 count candidate."""
import sys, pickle, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/mods')
import membership_old as MO, membership_new as MN
def unwrap(o):
    return o
for race in (49, 50, 51, 52):
    runs = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/cache/r{race}.pkl', 'rb'))
    diff = collections.Counter(); multi = collections.Counter(); total = collections.Counter()
    chk = collections.Counter()
    for r in runs:
        w = r['world'][:8]
        for s in r['steps']:
            for t, a, o in s['calls']:
                lo, ln = MO.cart_lines(o), MN.cart_lines(o)
                if lo != ln:
                    diff[(w, t, 'old None' if lo is None else 'old read', 'new None' if ln is None else 'new read')] += 1
                # own scan: list-of-dict rows with an id and >1 int fields whose key has a count-ish token
                stack = [o]
                while stack:
                    x = stack.pop()
                    if isinstance(x, dict):
                        for v in x.values():
                            if isinstance(v, (dict, list)): stack.append(v)
                    elif isinstance(x, list):
                        if x and all(isinstance(v, dict) for v in x) and not any(len(v) >= 6 for v in x):
                            keys = None
                            for v in x:
                                ks = tuple(sorted(k for k, y in v.items() if isinstance(y, int) and not isinstance(y, bool)
                                                  and not MN.key_tokens(k) & {'price','cost','subtotal','due'}
                                                  and (MN.key_tokens(k) & set(MN.QTY_WORDS) or 'count' in k.casefold())))
                                if len(ks) > 1: keys = ks
                            if keys: multi[(w, t, keys)] += 1
                if race == 52 and t == 'hold_item' and isinstance(o, dict):
                    inner = o
                    if 'contents_lines' not in inner:
                        for v in o.values():
                            if isinstance(v, dict) and 'contents_lines' in v: inner = v
                    if 'contents_lines' in inner:
                        rows = inner['contents_lines']
                        tot = inner.get('cart_running_total')
                        s1 = sum(x['item_amount'] * x['line_count'] for x in rows)
                        chk['hold_item obs with contents_lines'] += 1
                        chk['empty' if not rows else 'nonempty'] += 1
                        chk['sum(price*line_count)==total' if s1 == tot else 'mismatch'] += 1
                        if rows:
                            chk['new reads == line_count rows' if ln == [(x['item_product_id'], x['line_count']) for x in rows] else 'new differs'] += 1
                            chk['sum(line_count)==total(any)' if sum(x['line_count'] for x in rows) == tot else 'line_count not total'] += 1
                    else:
                        chk['hold_item obs without contents_lines: ' + json.dumps(o)[:80]] += 1
    print(f'== race {race}: calls where pre/post cart_lines differ')
    for k, n in sorted(diff.items()): print('  ', k, n)
    print(f'   rows with >1 count candidate (own scan, non-search lists):')
    for k, n in sorted(multi.items()): print('  ', k, n)
    for k, n in sorted(chk.items()): print('   chk', k, n)
