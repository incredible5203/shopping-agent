import pickle, re, collections, sys
INTERVIEW = re.compile(r"^\s*(?:what|which) .+? (?:would you like|should|do you|are you)", re.I)
def stage_of(ev, i):
    """stage of message at index i: interview(before any cart), choose(just before first cart, after interview), order (after cart, before buy), end (before refuse)"""
    roles = [e[2] for e in ev]
    first_cart = next((k for k, r in enumerate(roles) if r == 'cart'), None)
    if first_cart is None or i < first_cart:
        # pre-cart. is the message the last message before first cart / refuse?
        nxt = [r for r in roles[i+1:] if r in ('message','cart','buy','refuse')]
        nxt = nxt[0] if nxt else None
        return 'precart', nxt
    nxt = [r for r in roles[i+1:] if r in ('message','buy','refuse')]
    return 'postcart', (nxt[0] if nxt else None)
def run(path, agents=None):
    eps = pickle.load(open(path, 'rb'))
    c = collections.Counter(); ex = collections.defaultdict(list)
    for e in eps:
        if e['missing']: continue
        if agents and e['agent'] not in agents: continue
        ev = e['ev']
        for i, x in enumerate(ev):
            if x[2] != 'message': continue
            kind = 'Q' if INTERVIEW.search(x[3]) else 'N'
            st, nxt = stage_of(ev, i)
            c[(kind, st, nxt)] += 1
            if kind == 'N' and len(ex[(st, nxt)]) < 12: ex[(st, nxt)].append((e['agent'], e['task'], x[3][:200], (x[4] or '')[:100]))
    for k, v in sorted(c.items(), key=lambda kv: -kv[1]): print(v, k)
    for k, v in ex.items():
        print('==', k)
        for r in v: print('   ', r)
if __name__ == '__main__':
    run(sys.argv[1], set(sys.argv[2:]) or None)
