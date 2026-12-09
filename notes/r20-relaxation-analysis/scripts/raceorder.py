import json, glob, collections
ids = json.load(open('race-raw/venus10_ids.json')); race_of = {r[3]: r[0] for r in ids}
RN = {'f2a67aca': 47, 'ce82f190': 48, '38f18d18': 46}
PRICE_KEYS = ('price', 'cost_amount', 'cost', 'amount', 'price_cents', 'unit_price', 'list_price', 'price_amount')
def find_rows(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
                yield k, v
            elif isinstance(v, dict):
                yield from find_rows(v)
def price_of(row):
    for k, v in row.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool) and any(p in k.lower() for p in ('price', 'cost', 'amount')):
            return v
        if isinstance(v, dict):
            for k2, v2 in v.items():
                if isinstance(v2, (int, float)) and any(p in k2.lower() for p in ('price', 'cost', 'amount')): return v2
    return None
stat = collections.defaultdict(collections.Counter); tools = collections.defaultdict(set); sample = {}
for p in glob.glob('race-raw/feedback/*.json'):
    d = json.load(open(p)); r = RN[race_of[d['episode_result_id']]]
    for st in d['interaction']:
        for c in st['calls']:
            o = c['observation']
            for key, rows in find_rows(o if isinstance(o, dict) else {}):
                prices = [price_of(x) for x in rows]
                if len(rows) < 2 or any(x is None for x in prices): continue
                mono = all(prices[i] <= prices[i+1] for i in range(len(prices)-1))
                stat[(r, c['tool_name'])]['pages'] += 1
                stat[(r, c['tool_name'])]['ascending'] += mono
                sample.setdefault((r, c['tool_name']), (key, prices[:8], list(c['args'].keys())))
for k in sorted(stat): print(k, dict(stat[k]), sample[k])
