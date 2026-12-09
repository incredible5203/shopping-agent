import sys, json, math
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
x0 = load_dir(X0DIR)
xrun = run_of(None, X0DIR + 'problems.json')
def chains(e):
    ch = {}
    for st, c in calls(e):
        if c['tool_name'] != 'find_goods': continue
        a, o = c['args'], c['observation'] or {}
        q = a.get('free_search_for')
        r = ch.setdefault(q, dict(count=o.get('count_count'), pages=0, complete=False, rows=0))
        r['pages'] += 1; r['rows'] += len(o.get('listings_set') or [])
        if o.get('further') in (None, '') : r['complete'] = True
    return ch
if __name__ == '__main__':
    tot = collections.Counter()
    for e in sorted(x0, key=lambda e: e['task_id']):
        ch = chains(e)
        comp = [(q, r['count']) for q, r in ch.items() if r['complete']]
        inc = [(q, r['count'], r['pages'], math.ceil((r['count'] or 0)/4)) for q, r in ch.items() if not r['complete']]
        print(e['task_id'], xrun[e['episode_result_id']][:8], 'complete:', comp, '| incomplete:', inc)
