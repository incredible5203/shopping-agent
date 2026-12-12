"""Race several-item task structure M1 must cover, and whether 'points drawn out' tracks passes.
(a) analysis-4 table recomputed with the curated pools; (b) items, message limits, known points per task and per item,
personas; failure categories; (c) pass rate by share of known points heard, within tasks."""
import collections, pickle, sys, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import persona_mix as PM
import stacked as ST
P = C.P
for race in (49, 50, 51):
    runs, tasks = ST.prepare(race)
    pers = PM.persona_of(runs)
    by = C.by_task(runs)
    print(f'===== race {race}')
    # (a) questions naming none of the held-back properties (property level, repo's asked_properties)
    A = collections.defaultdict(collections.Counter)
    for r in runs:
        task = tasks[r['task']]
        for (m, rep), (kind, props) in zip(r['pairs'], r['rc']):
            asked = P.asked_properties(m)
            if not asked:
                continue
            if asked & task['held']:
                continue
            A[task['shape']][kind] += 1
    for sh in ('one', 'several'):
        c = A[sh]; n = sum(c.values())
        print(f'   (a) {sh:8s} question names no held-back property n={n:5d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common(4)))
    # (b) structure of several-item tasks
    sev = [t for t in tasks if tasks[t]['shape'] == 'several']
    items = collections.Counter(tasks[t]['items'] for t in sev)
    limits = collections.Counter(tasks[t]['limit'] for t in sev)
    npts = collections.Counter()
    pts_per_item = []
    for t in sev:
        task = tasks[t]
        # points = (prop, category) pairs; count props with a category, plus held props without category
        n = len(task['held'])
        npts[min(n, 4)] += 1
        pts_per_item.append(n / max(task['items'], 1))
    pmix = collections.Counter((pers.get(t, ('nopref', False))[0], pers.get(t, ('nopref', False))[1]) for t in sev)
    print(f'   (b) several-item tasks {len(sev)}; items per task {dict(sorted(items.items()))}; message limit {dict(sorted(limits.items()))}')
    print(f'       known held-back properties per task (4 = 4+) {dict(sorted(npts.items()))}; mean per item {statistics.mean(pts_per_item):.2f}')
    print(f'       personas (no-subject pool, pacing pool) {dict(pmix)}')
    cats = collections.Counter(r['category'] for t in sev for r in by[t])
    n = sum(cats.values())
    print(f'       outcomes of several-item runs: ' + ', '.join(f'{a} {b / n:.0%}' for a, b in cats.most_common(6)))
    # (c) within several-item tasks with >= 1 known held-back property: pass rate by heard all / some / none
    W = collections.defaultdict(lambda: [0, 0])
    diffs = []
    for t in sev:
        held = tasks[t]['held']
        if not held:
            continue
        g = by[t]
        grp = collections.defaultdict(list)
        for r in g:
            h = len(r['heard'] & held)
            k = 'all' if h == len(held) else ('none' if h == 0 else 'some')
            grp[k].append(r)
            W[k][0] += 1
            W[k][1] += r['passed']
        if grp['all'] and (grp['none'] or grp['some']):
            rest = grp['none'] + grp['some']
            diffs.append(sum(r['passed'] for r in grp['all']) / len(grp['all']) - sum(r['passed'] for r in rest) / len(rest))
    print('   (c) several-item runs on tasks with a known held-back property: pass rate by known held-back heard: ' +
          ', '.join(f'{k} {W[k][1] / max(W[k][0], 1):.0%} of {W[k][0]}' for k in ('none', 'some', 'all')))
    if diffs:
        print(f'       within {len(diffs)} tasks: heard every known one minus not: passed {statistics.mean(diffs):+.0%} '
              f'(tasks where heard-all passed 0%: {sum(1 for t in sev if tasks[t]["held"] and not any(r["passed"] for r in by[t] if tasks[t]["held"] <= r["heard"]))})')
    # tasks with no known held-back property: pass rate
    nk = [r for t in sev if not tasks[t]['held'] for r in by[t]]
    print(f'       several-item tasks with no known held-back property: {sum(1 for t in sev if not tasks[t]["held"])} tasks, pass rate {sum(r["passed"] for r in nk) / max(len(nk), 1):.0%}')
