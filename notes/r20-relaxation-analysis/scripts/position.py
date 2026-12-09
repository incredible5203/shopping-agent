import sys, json, re
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
from bought import REC
from matchers import prov, SPEC, stem, words
x0 = load_dir(X0DIR); fk = load_dir(FORKDIR)
# chains: task -> query -> {offset: rows}
CH = collections.defaultdict(lambda: collections.defaultdict(dict))
for e in x0 + fk:
    for st, c in calls(e):
        if c['tool_name'] != 'find_goods': continue
        a, o = c['args'], c['observation'] or {}
        tok = a.get('token_token') or 'vuvepa0'
        off = int(re.sub(r'\D', '', tok) or 0)
        CH[e['task_id']][a.get('free_search_for')][off] = (o.get('listings_set') or [], o.get('count_count'), o.get('further'))
def aisle_ok(row, s): return (row.get('aisle_name') or '').lower().rstrip('s') == s['aisle'].lower().rstrip('s')
out = {}
for t, s in SPEC.items():
    targets = s.get('accepted', [])
    field, op, value = s['req'][0]
    vw = set(stem(w) for w in words(value))
    best = None
    for q, pages in CH[t].items():
        offs = sorted(pages)
        if offs[0] != 0: continue
        # contiguous prefix
        rows = []; k = 0
        for o_ in offs:
            if o_ != k: break
            rows += pages[o_][0]; k += 4
        ids = [r['id'] for r in rows]
        hit = [i for i in targets if i in ids]
        if not hit: continue
        pos = min(ids.index(i) for i in hit)
        before = [r for r in rows[:pos] if aisle_ok(r, s) and r.get('stock_ok') and r['price'] <= s['budget']]
        before_status = []
        for r in before:
            f = (REC.get(r['id']) or {}).get('facts')
            before_status.append(None if f is None else prov(f, field, op, value))
        qattr = bool(vw & set(stem(w) for w in words(q)))
        cand = dict(query=q, count=pages[0][1], attr_query=qattr, page=pos // 4 + 1, rank_in_chain=pos + 1, eligible_rows_before=len(before), before_prov=[str(x) for x in before_status], steps_ascending_scan=1 + pos // 4 + len(before) + 1)
        if best is None or (cand['steps_ascending_scan'] < best['steps_ascending_scan']): best = cand
    out[t] = dict(cheapest=s['cheapest'], accepted=targets, best_chain=best)
for t, v in out.items(): print(t, v['cheapest'], json.dumps(v['best_chain']))
json.dump(out, open(__import__('os').environ.get('R20_OUT', '.') + '/position.json', 'w'), indent=1)
