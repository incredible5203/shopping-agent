"""Re-ask detail: after a confused reply to a several-item question that named an item-matched point listed later,
the next message names the same PROPERTY first (any item). Split by whether the next message names it of the item
that holds it (a point again) or of another / no item. Prints the cases for races 50 and 51."""
import collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-7/scripts')
import base as B

for race in (49, 50, 51):
    runs, by, tasks = B.load(race)
    C = collections.defaultdict(collections.Counter)
    ex = collections.defaultdict(list)
    for r in runs:
        task = tasks[r['task']]
        if not task['several']:
            continue
        for i, (asks, (kind, props)) in enumerate(zip(r['asks'], r['rc'])):
            if kind != 'confused' or i + 1 >= len(r['asks']) or len(asks) < 2:
                continue
            st = [B.status(task, p, iw) for p, iw in asks]
            if st.count('point') != 1 or st.index('point') == 0:
                continue
            pt = asks[st.index('point')][0]
            nasks = r['asks'][i + 1]
            nkind, nprops = r['rc'][i + 1]
            names = [p for p, _ in nasks]
            if pt not in names:
                continue
            k = names.index(pt)
            pos = 'alone' if len(nasks) == 1 else 'first' if k == 0 else 'later'
            nst = B.status(task, pt, nasks[k][1])
            got = 'that point answered' if B.answered(nkind, nprops, pt) else nkind
            C[(pos, 'of its item (point)' if nst == 'point' else f'of {nst}')][got] += 1
            ex[(pos, nst)].append((r['agent'], r['task'], r['pairs'][i][0][:110], r['pairs'][i + 1][0][:110], got))
    print(f'===== race {race}: next message re-names the later-listed point property after a confused reply')
    for k in sorted(C):
        c = C[k]; n = sum(c.values())
        print(f'   {k[0]:6s} {k[1]:24s} n={n:3d}  ' + ', '.join(f'{a} {b}' for a, b in c.most_common()))
    if race in (50, 51):
        for k in sorted(ex):
            if k[0] in ('first', 'alone'):
                print(f'   -- examples {k}')
                for e in ex[k][:6]:
                    print(f'      {e[0][:14]:14s} {e[1]} | {e[2]} || NEXT: {e[3]} -> {e[4]}')
