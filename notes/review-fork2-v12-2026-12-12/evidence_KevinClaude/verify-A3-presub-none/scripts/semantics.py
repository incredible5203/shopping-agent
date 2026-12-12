import collections, json, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts')
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
exec(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts/cartlib.py').read())
res = collections.Counter(); ex = []
for e in D['rows']:
    st = e['steps']
    for k, s in enumerate(st):
        if s['tool'] not in ('StashItem', 'selectionAdd', 'addToCart', 'AddToCart'):
            continue
        if s['kind'] != 'plain' or not isinstance(s['obs'], dict) or s['err']:
            continue
        # previous view state and next view
        prev = None
        for j in range(k - 1, -1, -1):
            if st[j]['role'] in ('cart',):
                prev = 'mut'; break
            if st[j]['role'] == 'cartview':
                p = parse_view(st[j]['tool'], st[j]['obs'])
                prev = {i: q for i, q, _ in p[0]} if p else None
                break
        nxt = None
        for j in range(k + 1, len(st)):
            if st[j]['role'] == 'cart':
                break
            if st[j]['role'] == 'cartview':
                p = parse_view(st[j]['tool'], st[j]['obs'])
                nxt = {i: q for i, q, _ in p[0]} if p else None
                break
        if nxt is None or not isinstance(prev, dict):
            continue
        req = req_lines(s['tool'], s['args'])
        setres = dict(req)
        addres = dict(prev)
        for i, q in req.items():
            addres[i] = (addres.get(i, 0) or 0) + q
        mergeres = dict(prev); mergeres.update(req)
        tag = []
        if nxt == setres: tag.append('set')
        if nxt == addres: tag.append('add')
        if nxt == mergeres: tag.append('merge')
        res[(s['tool'], '+'.join(tag) or 'none', 'prev_empty' if not prev else 'prev_nonempty')] += 1
        if not tag and len(ex) < 6:
            ex.append((s['tool'], prev, req, nxt))
for k, v in sorted(res.items()): print(k, v)
for x in ex: print('EX', x)
