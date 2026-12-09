import sys, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
x0 = load_dir(X0DIR); fk = load_dir(FORKDIR)
chains = collections.defaultdict(dict)  # (task, query) -> {offset: prices}
viol_within = viol_across = pages = 0
examples = []
for e in x0 + fk:
    for st, c in calls(e):
        if c['tool_name'] != 'find_goods': continue
        a, o = c['args'], c['observation'] or {}
        ls = o.get('listings_set') or []
        tok = a.get('token_token') or 'vuvepa0'
        try: off = int(''.join(ch for ch in tok if ch.isdigit()) or 0)
        except: off = -1
        prices = [l['price'] for l in ls]
        pages += 1
        if any(prices[i] > prices[i+1] for i in range(len(prices)-1)):
            viol_within += 1; examples.append((e['task_id'], a, prices))
        chains[(e['task_id'], a.get('free_search_for'))][off] = (prices, [l['id'] for l in ls], [l.get('stock_ok') for l in ls])
for k, d in chains.items():
    offs = sorted(d)
    seq = []
    for o_ in offs: seq.append((o_, d[o_][0]))
    for (o1, p1), (o2, p2) in zip(seq, seq[1:]):
        if p1 and p2 and o2 == o1 + 4 and max(p1) > min(p2):
            viol_across += 1; examples.append((k, o1, p1, o2, p2))
print('pages', pages, 'within-page order violations', viol_within, 'across consecutive pages violations', viol_across)
for x in examples[:10]: print(x)
# consistency of the same query across episodes
same = 0; diff = 0
seen = {}
for e in x0 + fk:
    for st, c in calls(e):
        if c['tool_name'] != 'find_goods': continue
        a, o = c['args'], c['observation'] or {}
        key = (a.get('free_search_for'), a.get('token_token'))
        ids = tuple(l['id'] for l in o.get('listings_set') or [])
        if key in seen:
            if seen[key] == ids: same += 1
            else: diff += 1
        else: seen[key] = ids
print('repeat query+token across episodes same', same, 'diff', diff)
# out of stock rows in search results
oos = sum(1 for e in x0+fk for st, c in calls(e) if c['tool_name']=='find_goods' for l in (c['observation'] or {}).get('listings_set') or [] if l.get('stock_ok') is False)
print('out of stock rows in search results', oos)
