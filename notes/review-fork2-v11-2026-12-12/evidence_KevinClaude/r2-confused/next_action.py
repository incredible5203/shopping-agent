"""(4) Empirical next action after a confused reply, per agent (race 50 / 49), multi-item confusion tasks.
For each confused reply at message idx i: is there a next message? does it re-ask any property of the confused question for the same item
(same item phrase), re-send identical text, change item, its width; and the tool steps between reply and next message."""
import sys, pickle, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused')
import classify as K, msgs as Mq
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
for race in (50, 49):
    E = pickle.load(open(HERE + f'e{race}.pkl', 'rb'))
    K.build_fixed(race, E)
    out = collections.defaultdict(collections.Counter)
    nm = collections.defaultdict(collections.Counter)
    for e in E:
        nm[e['agent']][len(e['msgs'])] += 1
        ms = e['msgs']
        st = e['steps']
        for i, (s, q, a) in enumerate(ms):
            k = K.kind(race, a)
            if k not in ('confused', 'answer', 'nopref'): continue
            c = out[(e['agent'], k)]
            c['n'] += 1
            p0, it0 = Mq.parse(q)
            if i + 1 < len(ms):
                s1, q1, a1 = ms[i + 1]
                p1, it1 = Mq.parse(q1)
                c['next_msg'] += 1
                c['identical_text'] += (q1 or '').strip() == (q or '').strip()
                if p0 and p1:
                    c['both_parsed'] += 1
                    same_item = it0 == it1
                    c['same_item'] += same_item
                    c['reask_prop_same_item'] += same_item and bool(set(map(Mq.norm, p0)) & set(map(Mq.norm, p1)))
                    c['next_width_sum'] += len(p1)
                    c['w0_sum'] += len(p0)
                # tool kinds between
                between = [ck for (si, m, sm, calls) in st if s < si < s1 for (ck, tn, ar, ob) in calls]
                c['tools_between'] += len(between)
                c['search_between'] += sum(x in ('search', 'compare') for x in between)
                c['read_between'] += sum(x == 'read' for x in between)
                c['cart_between'] += sum(x in ('cart_set',) for x in between)
            else:
                c['last'] += 1
                after = [ck for (si, m, sm, calls) in st if si > s for (ck, tn, ar, ob) in calls]
                c['tools_after_last'] += len(after)
    print(f'=== race {race}: messages per episode', {ag: dict(v) for ag, v in nm.items() if ag in ('train', 'sasu_v8', 'Star', 'ORO8')})
    print('%-11s %-8s %5s %5s %6s %6s %6s %8s %6s %6s %6s %6s' % ('agent', 'kind', 'n', 'next', 'ident', 'sameIt', 'reask', 'nextW', 'w0', 'tools', 'search', 'last'))
    for (ag, k), c in sorted(out.items(), key=lambda x: (x[0][0] not in ('train', 'sasu_v8'), x[0])):
        if ag not in ('train', 'sasu_v8', 'Star', 'ORO8', 'Tidewater', 'WinWinWin'): continue
        bp = max(1, c['both_parsed'])
        print('%-11s %-8s %5d %5d %6d %6.2f %6.2f %8.2f %6.2f %6.1f %6.1f %6d' % (ag, k, c['n'], c['next_msg'], c['identical_text'], c['same_item'] / bp, c['reask_prop_same_item'] / bp,
              c['next_width_sum'] / bp, c['w0_sum'] / bp, c['tools_between'] / max(1, c['next_msg']), c['search_between'] / max(1, c['next_msg']), c['last']))
