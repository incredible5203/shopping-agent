"""Broader price-note detection (event_probe's regex misses race 51/52 dialect). Prints unique matched notes for manual
audit, then per agent: runs with a price note, pass, failure categories; and Curlew2-vs-sasu_v8 task-paired counts.
Usage: python3 -I -B price_notes.py PKL [--show]"""
import pickle, re, sys, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import event_probe as E
PRICE = re.compile(r"price|dearer|cost(s)? more|cost crept|repriced|charging|went up|gone up|pricing|"
                   r"marked (higher|differently|up)|crept up|has climbed|asks more money|dollar amount|"
                   r"amount (shown|on|for)|money for your|has swung|been altered|\bticket\b|\bprice tag\b", re.I)
BUDGET = re.compile(r"spend|budget|cents|¢|work to|tops|limit|afford|pennies numbering|new mark|sailing to", re.I)
def run_notes(r):
    out = []
    for s in (r['body'] or {}).get('interaction') or []:
        for c in s.get('calls') or []:
            n = E.notes_of(c.get('observation'))
            if n: out.append((s['step_index'], c.get('tool_name'), n))
    return out
def is_price(n):
    return bool(PRICE.search(n)) and not BUDGET.search(n)
if __name__ == '__main__':
    path = sys.argv[1]
    runs = pickle.load(open(path, 'rb'))
    uniq = collections.Counter()
    pr = {}
    for r in runs:
        ns = run_notes(r)
        hit = [(st, n) for st, _, nn in ns for n in nn if is_price(n)]
        for _, n in hit: uniq[n] += 1
        if hit: pr[r['eid']] = hit[0][0]
    if '--show' in sys.argv:
        for n, k in uniq.most_common(): print(k, n[:150])
    print('==', path, 'distinct price notes', len(uniq))
    for a in ('Curlew2', 'sasu_v8', 'train'):
        rs = [r for r in runs if r['agent'] == a and r['eid'] in pr]
        fc = collections.Counter((r['body'] or {}).get('failure_category') for r in rs if not r['passed'])
        print(f"  {a}: price-note runs {len(rs)} passed {sum(r['passed'] for r in rs)} fails {dict(fc)}")
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in runs:
        if r['eid'] in pr: by[r['task']][r['agent']].append(r['passed'])
    for b in ('sasu_v8', 'train'):
        more = fewer = 0; tasks = 0
        for t, g in by.items():
            if 'Curlew2' in g and b in g:
                tasks += 1
                x = sum(g['Curlew2'])/len(g['Curlew2']) - sum(g[b])/len(g[b])
                more += x > 0; fewer += x < 0
        print(f"  Curlew2 vs {b}: tasks with price notes for both {tasks}; Curlew2 higher {more} lower {fewer}")
