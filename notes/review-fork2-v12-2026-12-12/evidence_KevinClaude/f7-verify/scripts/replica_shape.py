import gzip, json, sys
t = json.load(gzip.open(sys.argv[1]))
Q7 = ['t-0040fbe66b', 't-108fbf1075', 't-20fcb00ff0', 't-3254025544', 't-4c419a2ae3', 't-6fd2a792df', 't-e622afe641']
tot = 0; with_needs = 0
for tid, x in sorted(t.items()):
    hn = x.get('hidden_needs') or []
    orders = (x.get('labels') or {}).get('orders') or {}
    # each order key is json of list of [id, qty]?
    lens = set()
    for k, v in orders.items():
        try:
            kk = json.loads(k)
            lens.add(len(kk))
        except Exception:
            lens.add('?')
    correct = [k for k, v in orders.items() if v.get('category') == 'correct']
    clens = sorted(set(len(json.loads(k)) for k in correct))
    tot += len(hn); with_needs += bool(hn)
    print(tid, 'Q7' if tid in Q7 else '  ', 'needs=%d' % len(hn), 'order_line_counts=%s' % sorted(lens, key=str), 'correct_line_counts=%s' % clens, 'msg_limit=%s' % x.get('message_limit'), '|', (x.get('goal_text') or '')[:110].replace('\n', ' '))
print('tasks', len(t), 'with hidden needs', with_needs, 'total needs', tot)
