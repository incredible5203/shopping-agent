import pickle, re, collections, sys
Q = re.compile(r"\b(?:what|which)\b[^?]*\b(?:would you like|do you (?:want|prefer|need)|should (?:it|they|the)|are you after|matters?)\b", re.I)
def classify(eps):
    rows = []
    for e in eps:
        if e['missing']: continue
        ev = e['ev']; roles = [x[2] for x in ev]
        first_cart = next((k for k, r in enumerate(roles) if r == 'cart'), None)
        msgs = [i for i, r in enumerate(roles) if r == 'message']
        for j, i in enumerate(msgs):
            x = ev[i]
            q = bool(Q.search(x[3]))
            if first_cart is None or i < first_cart:
                later = [r for r in roles[i+1:] if r in ('message', 'cart', 'buy', 'refuse')]
                nxt = later[0] if later else None
                st = 'pre-' + str(nxt)
            else:
                later = [r for r in roles[i+1:] if r in ('message', 'buy', 'refuse')]
                st = 'post-' + str(later[0] if later else None)
            rows.append(dict(agent=e['agent'], run=e['run'], task=e['task'], idx=j, n=len(msgs), q=q, st=st, text=x[3], reply=x[4] or '', passed=e['passed'], cat=e['cat'], term=e['term']))
    return rows
if __name__ == '__main__':
    eps = pickle.load(open(sys.argv[1], 'rb'))
    rows = classify(eps)
    c = collections.Counter((r['q'], r['st']) for r in rows)
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]): print(v, k)
    # non-question messages per task by stage, distinct agents
    per = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in rows:
        if not r['q']:
            per[r['task']][r['st']].add(r['agent'])
    nag = len({e['agent'] for e in eps})
    print('agents', nag)
    for st in sorted({r['st'] for r in rows}):
        ts = sorted(((len(v[st]), t) for t, v in per.items() if v.get(st)), reverse=True)
        print(st, 'tasks with >=1 agent N-msg:', len(ts), ' >=3 agents:', sum(1 for n, t in ts if n >= 3), ' >=half:', sum(1 for n, t in ts if n >= nag/2))
        print('   ', ts[:25])
