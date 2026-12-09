"""Within-task probe on race 48: do pacing complaints ("one thing at a time") go with process misses?

Input: the compact race-48 episode directory (22 agents, one JSON per episode, built from public feedback).
Every effect is a mean over tasks that have both groups, so task difficulty is held fixed.
Usage: python3 -I pacing_probe.py COMPACT_DIR
"""
import collections, glob, json, re, statistics as st, sys
PACE = re.compile(r"(?i)one (?:thing|question|query|point|item|detail|matter)s? (?:at a (?:go|time)|each time|per message)|one at a time|single question|keep to one|one by one|just one (?:question|thing)")
WIDTH = lambda t: len(re.findall(r',| or | and ', t)) + 1
rows = []
for p in glob.glob(sys.argv[1] + '/*.json'):
    e = json.load(open(p)); m = [x for x in e.get('messages') or [] if ' | ' not in x['reply'] and not re.match(r'^[a-z_ ]{2,30}: ', x['reply'])]
    rows.append({'task': e['task_id'], 'pm': e['failure_category'] == 'process_requirement_missed', 'passed': e['passed'],
                 'placed': e['termination_code'] == 'placed_order', 'pace': any(PACE.search(x['reply']) for x in m),
                 'w1': bool(m) and WIDTH(m[0]['text']) == 1, 'msgs': len(m)})
def within(rs, g, o):
    by = collections.defaultdict(lambda: ([], []))
    for r in rs:
        k = g(r)
        if k is None: continue
        by[r['task']][0 if k else 1].append(o(r))
    d = [st.mean(a) - st.mean(b) for a, b in by.values() if a and b]
    return len(d), round(st.mean(d), 3) if d else None, sum(len(a) for a, b in by.values() if a and b), sum(len(b) for a, b in by.values() if a and b)
print('episodes', len(rows), 'with pacing complaint', sum(r['pace'] for r in rows))
placed = [r for r in rows if r['placed']]
print('placed orders: pacing complaint vs none -> process miss (tasks, effect, n_a, n_b):', within(placed, lambda r: r['pace'], lambda r: r['pm']))
print('placed orders: pacing complaint vs none -> passed:', within(placed, lambda r: r['pace'], lambda r: r['passed']))
pace_tasks = {r['task'] for r in rows if r['pace']}
sub = [r for r in placed if r['task'] in pace_tasks and r['msgs']]
print('in tasks with pacing complaints, first message width 1 vs wider -> process miss:', within(sub, lambda r: r['w1'], lambda r: r['pm']))
print('                                                          -> pacing complaint:', within([r for r in rows if r['task'] in pace_tasks and r['msgs']], lambda r: r['w1'], lambda r: r['pace']))
