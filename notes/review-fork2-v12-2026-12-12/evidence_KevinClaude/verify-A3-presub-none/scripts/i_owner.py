import collections, json, pickle, re, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
exec(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts/finalcart.py').read())
# passing carts' category multiset per task
final = {}
for idx, e in enumerate(D['rows']):
    if e['term'] == 'placed_order':
        c, u, b = track(e)
        if c:
            cats = tuple(sorted((e['listings'].get(i) or {}).get('cat', '?') for i in c))
            final[idx] = (c, cats)
passcats = collections.defaultdict(set)
for idx, (c, cats) in final.items():
    e = D['rows'][idx]
    if e['passed']:
        passcats[(e['race'], e['task'])].add(cats)
res = collections.Counter(); ex = []
for idx, (c, cats) in final.items():
    e = D['rows'][idx]
    g = e['grp']; r = e['race']
    if len(c) < 2:
        continue
    res[(r, g, 'multi_line')] += 1
    dup = [k for k, v in collections.Counter(cats).items() if v > 1 and k != '?']
    if dup:
        res[(r, g, 'two_lines_one_category')] += 1
        res[(r, g, 'two_lines_one_category_passed')] += e['passed']
        refs = passcats.get((r, e['task']), set())
        if refs and cats not in refs:
            res[(r, g, 'two_lines_one_category_UNLIKE_PASSES')] += 1
            if g != 'field' and len(ex) < 20: ex.append((r, g, e['task'], e['val'][:8], e['passed'], e['cat'], cats, list(refs)[:2]))
    refs = passcats.get((r, e['task']), set())
    if refs and cats not in refs:
        res[(r, g, 'category_profile_unlike_passes')] += 1
        res[(r, g, 'category_profile_unlike_passes_passed')] += e['passed']
        if g != 'field' and len(ex) < 40: ex.append(('CP', r, g, e['task'], e['val'][:8], e['passed'], e['cat'], cats, list(refs)[:2]))
for k, v in sorted(res.items()):
    if k[1] != 'field' or 'UNLIKE' in k[2] or 'unlike' in k[2] or 'two' in k[2]: print(k, v)
for x in ex: print('EX', x)
