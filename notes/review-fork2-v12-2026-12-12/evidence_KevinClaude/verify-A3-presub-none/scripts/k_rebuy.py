import collections, pickle
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
res = collections.Counter(); lst = []
for e in D['rows']:
    if e['grp'] == 'field' and e['race'] != '51':
        continue
    st = e['steps']
    for k, s in enumerate(st):
        if s['role'] == 'buy' and s['notes']:
            key = (e['race'], e['grp'] if e['grp'] != 'field' else 'field', (e['val'] or '')[:8] if e['grp'] != 'field' else '')
            res[key + ('buy_with_note',)] += 1
            nxt = st[k + 1] if k + 1 < len(st) else None
            if nxt is not None and nxt['role'] == 'buy' and not nxt['notes'] and nxt['kind'] != 'refusal':
                res[key + ('IMMEDIATE_REBUY_PLACED',)] += 1
                res[key + ('IMMEDIATE_REBUY_PLACED_passed',)] += e['passed']
                if e['grp'] != 'field': lst.append((e['race'], e['grp'], (e['val'] or '')[:8], e['task'], e['cat']))
            break
for k, v in sorted(res.items()): print(k, v)
for x in lst: print(x)
