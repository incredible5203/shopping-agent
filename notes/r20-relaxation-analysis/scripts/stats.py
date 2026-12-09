import sys, json, re, statistics
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
G = goals()
x0 = load_dir(X0DIR); fk = load_dir(FORKDIR)
xrun = run_of(None, X0DIR + 'problems.json'); frun = run_of(None, FORKDIR + 'problems.json')
def ep_stats(e):
    seen, opened, dups = {}, [], 0
    argset = collections.Counter()
    s = dict(searches=0, pages=0, details=0, trolley=0, questions=0, maxcount=0, counts=[], queries=set(), dup_calls=0, dup_pages=0, dup_details=0, empty_search=0, trolley_after_last_change=0)
    replies = []
    for st, c in calls(e):
        t, a, o = c['tool_name'], c['args'], c['observation'] or {}
        k = json.dumps([t, a], sort_keys=True)
        argset[k] += 1
        if argset[k] > 1 and t != 'trolley_contents':
            s['dup_calls'] += 1
            if t == 'find_goods': s['dup_pages'] += 1
            if t == 'detail_product': s['dup_details'] += 1
        if t == 'find_goods':
            s['pages' if a.get('token_token') else 'searches'] += 1
            s['queries'].add(a.get('free_search_for'))
            cnt = o.get('count_count') or 0
            if not a.get('token_token'):
                s['counts'].append(cnt)
                if cnt == 0: s['empty_search'] += 1
            s['maxcount'] = max(s['maxcount'], cnt)
            for l in o.get('listings_set') or []:
                seen.setdefault(l['id'], l)
        elif t == 'detail_product':
            s['details'] += 1; opened.append(a.get('chosen_item_id'))
            if isinstance(o, dict) and o.get('id'): seen.setdefault(o['id'], o)
        elif t == 'trolley_contents':
            s['trolley'] += 1
        elif t == 'contact_customer':
            s['questions'] += 1; replies.append((a.get('note_text'), o.get('value')))
    s['queries'] = len(s['queries'])
    s['seen'] = len(seen); s['opened_distinct'] = len(set(opened))
    return s, seen, opened, replies
if __name__ == '__main__':
    rows = []
    for e in x0:
        s, seen, opened, replies = ep_stats(e)
        rows.append(s)
    for key in ['searches','pages','details','trolley','questions','dup_calls','dup_pages','dup_details','empty_search','seen','opened_distinct','maxcount']:
        vals = [r[key] for r in rows]
        print(key, 'sum', sum(vals), 'median', statistics.median(vals), 'min', min(vals), 'max', max(vals))
    allc = [c for r in rows for c in r['counts']]
    print('search counts median', statistics.median(allc), 'n', len(allc), '>=100', sum(c>=100 for c in allc), 'zero', sum(c==0 for c in allc))
    print('steps', statistics.median([e['step_count'] for e in x0]), min(e['step_count'] for e in x0), max(e['step_count'] for e in x0))
