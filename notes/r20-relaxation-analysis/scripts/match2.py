import sys, json, re
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
x0 = load_dir(X0DIR); fk = load_dir(FORKDIR)
REC = {}
for e in x0 + fk:
    for st, c in calls(e):
        o = c['observation'] or {}
        if c['tool_name'] == 'find_goods':
            for l in o.get('listings_set') or []:
                r = REC.setdefault(l['id'], {}); 
                for k, v in l.items():
                    if v not in (None, '') or k not in r: r[k] = v
        if c['tool_name'] == 'detail_product' and isinstance(o, dict) and o.get('id'):
            r = REC.setdefault(o['id'], {})
            for k, v in o.items():
                if v not in (None, '') or k not in r: r[k] = v
def st(w):
    w = w.lower()
    if len(w) > 4 and w.endswith('ies'): return w[:-3] + 'y'
    if len(w) > 4 and w.endswith(('ches', 'shes', 'xes', 'sses')): return w[:-2]
    if len(w) > 3 and w.endswith('s') and not w.endswith('ss'): return w[:-1]
    return w
def W(s): return {st(w) for w in re.findall(r"[a-z0-9]+", str(s or '').lower())}
stat = collections.Counter(); ex = []
for e in x0 + fk:
    for s_, c in calls(e):
        if c['tool_name'] != 'find_goods': continue
        qw = W(c['args'].get('free_search_for'))
        for l in (c['observation'] or {}).get('listings_set') or []:
            r = REC[l['id']]
            text = W(r.get('name')) | W(r.get('aisle_name')) | W(r.get('brand'))
            about = W(r.get('about_text'))
            facts = set()
            for k, v in (r.get('facts') or {}).items(): facts |= W(v)
            miss = qw - text
            if not miss: stat['name/aisle/brand'] += 1; continue
            miss2 = miss - about
            if not miss2: stat['+about text'] += 1; continue
            if r.get('facts') is None: stat['facts unknown'] += 1; continue
            if not (miss2 - facts): stat['+facts values'] += 1; ex.append((c['args'].get('free_search_for'), l['id'], r.get('name','')[:50], sorted(miss2))); continue
            stat['unexplained'] += 1
print(stat)
for x in ex[:12]: print(x)
