import sys, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
x0 = load_dir(X0DIR); xrun = run_of(None, X0DIR + 'problems.json')
def code_tail(e):
    """Longest suffix of reads consistent with code_discovery_task: page reads continue an open chain; detail reads open
    a previously listed, unopened row and go in non-decreasing listed price."""
    seq = list(calls(e))
    listed = {}; opened = set(); events = []
    for st, c in seq:
        t, a, o = c['tool_name'], c['args'], c['observation'] or {}
        if t == 'find_goods':
            for l in o.get('listings_set') or []: listed.setdefault(l['id'], l['price'])
        events.append((t, a, dict(listed), set(opened)))
        if t == 'detail_product': opened.add(a.get('chosen_item_id'))
    n = 0; last_price = None
    for t, a, lst, op in reversed(events):
        if t == 'detail_product':
            i = a.get('chosen_item_id')
            if i not in lst: break
            # cheapest unopened listed row at that time?
            unopened = [p for k, p in lst.items() if k not in op]
            if unopened and lst[i] > min(unopened): break
            n += 1
        elif t == 'find_goods' and a.get('token_token'):
            n += 1
        else:
            break
    return n
if __name__ == '__main__':
    import statistics
    vals = []
    for e in sorted(x0, key=lambda e: e['task_id']):
        k = code_tail(e); vals.append(k)
    print('code-consistent tail length: median', statistics.median(vals), 'episodes with tail>=3:', sum(v >= 3 for v in vals), 'of', len(vals), 'dist', sorted(vals))
