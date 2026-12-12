import collections, json, pickle, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
exec(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts/finalcart.py').read())
final = {}
for idx, e in enumerate(D['rows']):
    if e['term'] == 'placed_order':
        c, u, b = track(e)
        final[idx] = (c, u)
passing = collections.defaultdict(list)
for idx, e in enumerate(D['rows']):
    if idx in final and e['passed'] and final[idx][0]:
        passing[(e['race'], e['task'])].append(final[idx][0])
res = collections.Counter(); ex = []
for idx, e in enumerate(D['rows']):
    if idx not in final:
        continue
    c, u = final[idx]
    g = e['grp']; r = e['race']
    res[(r, g, 'placed')] += 1
    if not c:
        res[(r, g, 'cart_unknown_or_empty')] += 1; continue
    refs = passing.get((r, e['task']), [])
    if not refs:
        res[(r, g, 'no_passing_reference')] += 1; continue
    res[(r, g, 'with_reference')] += 1
    if any(c == p for p in refs):
        res[(r, g, 'same_cart_as_a_pass')] += 1
    same_skus = [p for p in refs if set(p) == set(c)]
    if same_skus and not any(c == p for p in same_skus):
        res[(r, g, 'SAME_SKUS_DIFF_QTY')] += 1
        res[(r, g, 'SAME_SKUS_DIFF_QTY_passed')] += e['passed']
        ex.append((r, g, e['agent'], e['task'], e['passed'], e['cat'], c, same_skus[:2]))
    nl = len(c)
    if all(len(p) != nl for p in refs):
        res[(r, g, 'LINECOUNT_UNLIKE_ALL_PASSES')] += 1
        res[(r, g, 'LINECOUNT_UNLIKE_ALL_PASSES_passed')] += e['passed']
        if g != 'field': ex.append((r, g, e['agent'], e['task'], e['passed'], e['cat'], c, refs[:2]))
    qprof = sorted(c.values())
    if all(sorted(p.values()) != qprof for p in refs):
        res[(r, g, 'QTYPROFILE_UNLIKE_ALL_PASSES')] += 1
        res[(r, g, 'QTYPROFILE_UNLIKE_ALL_PASSES_passed')] += e['passed']
        if g != 'field' and len(ex) < 60: ex.append(('QP', r, g, e['agent'], e['task'], e['passed'], e['cat'], c, refs[:2]))
for k, v in sorted(res.items()):
    print(k, v)
for x in ex[:40]:
    print('EX', json.dumps(x)[:400])
