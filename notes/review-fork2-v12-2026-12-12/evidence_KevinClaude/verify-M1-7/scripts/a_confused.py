"""(A) Several-item tasks: what did the question before each confused reply name?
(B) After a confused reply to a question that named an item-matched point: the next message, and what it got.
(C) Section 4 of the analysis: after a confused reply, next message re-asks a same property vs only new properties."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-7/scripts')
import base as B

for race in (49, 50, 51):
    runs, by, tasks = B.load(race)
    A = collections.Counter()
    A_pointpos = collections.Counter()
    A_agents = collections.defaultdict(collections.Counter)
    NXT = collections.defaultdict(collections.Counter)
    NXT_tasks = collections.defaultdict(set)
    NXT_agents = collections.defaultdict(collections.Counter)
    SEC4 = collections.defaultdict(lambda: [0, 0])
    nconf = 0
    for r in runs:
        task = tasks[r['task']]
        if not task['several']:
            continue
        for i, (asks, (kind, props)) in enumerate(zip(r['asks'], r['rc'])):
            if kind != 'confused':
                continue
            nconf += 1
            if not asks:
                A['not a parsed property question'] += 1
                continue
            st = [B.status(task, p, iw) for p, iw in asks]
            if 'point' in st:
                A['named an item-matched point'] += 1
                j = st.index('point')
                A_pointpos['alone' if len(st) == 1 else 'first of several' if j == 0 else 'later'] += 1
                A_agents['point'][r['agent']] += 1
            elif any(s in ('held-other', 'held-noitem', 'held-unmatched') for s in st):
                A['held-back prop of another/unnamed/unmatched item'] += 1
            elif 'held-nocat' in st:
                A['held-back prop with no known category'] += 1
            else:
                A['named no held-back property'] += 1
            # (B) the next message after a confused reply whose question named a point
            if 'point' in st and i + 1 < len(r['asks']):
                pts = [(p, iw) for (p, iw), s in zip(asks, st) if s == 'point']
                nasks = r['asks'][i + 1]
                nkind, nprops = r['rc'][i + 1]
                nst = [B.status(task, p, iw) for p, iw in nasks]
                again = [k for k, ((p, iw), s) in enumerate(zip(nasks, nst)) if s == 'point' and p in {q for q, _ in pts}]
                j = st.index('point')
                where = 'alone' if len(st) == 1 else 'first' if j == 0 else 'later'
                if again:
                    how = 'asked a point again ' + ('alone' if len(nasks) == 1 else 'first' if again[0] == 0 else 'later')
                    got = 'that point answered' if any(B.answered(nkind, nprops, nasks[k][0]) for k in again) else nkind
                else:
                    how = 'did not ask it again'
                    got = 'some requirement' if nkind == 'requirement' else nkind
                NXT[(where, how)][got] += 1
                NXT_tasks[(where, how)].add(r['task'])
                NXT_agents[(where, how)][r['agent']] += 1
            # (C) section-4 style: any confused reply; next message names a same property (any item) or only new ones
            if i + 1 < len(r['asks']) and r['asks'][i + 1]:
                same = {p for p, _ in asks} & {p for p, _ in r['asks'][i + 1]}
                nkind, _ = r['rc'][i + 1]
                key = 're-asks a same property' if same else 'only other properties'
                SEC4[key][0] += 1
                SEC4[key][1] += nkind == 'requirement'
    print(f'===== race {race}: confused replies in several-item tasks: {nconf}')
    for k, v in A.most_common():
        print(f'   {k:50s} {v:5d} ({v / nconf:.1%})')
    print('   position of the point in those point-naming questions:', dict(A_pointpos))
    print('   agents behind the point-naming confused replies (top 6):', A_agents['point'].most_common(6))
    print('   next message after a confused reply to a point-naming question (position of the point in the confused question, what the next message did):')
    for k in sorted(NXT):
        c = NXT[k]; n = sum(c.values())
        print(f'     {k[0]:6s} | {k[1]:30s} n={n:4d} tasks={len(NXT_tasks[k]):3d} agents={len(NXT_agents[k]):2d}  ' + ', '.join(f'{a} {b}' for a, b in c.most_common(5)))
    print('   section 4 style, next message after any confused reply (requirement drawn):')
    for k, (n, ok) in SEC4.items():
        print(f'     {k:28s} n={n:5d}  requirement {ok / n:.0%}')
