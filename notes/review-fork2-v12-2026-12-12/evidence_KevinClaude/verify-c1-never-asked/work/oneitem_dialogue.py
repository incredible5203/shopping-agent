"""All first-stage dialogue failures in race-51 (and race-50) one-item tasks: item names in questions and question widths,
to check whether P-D (agent-side several items) could have acted."""
import collections, pickle, re, sys
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work'
st = pickle.load(open(f'{W}/stages.pkl', 'rb'))
FOR = re.compile(r'would you like for the (.+?)\?', re.I)
for race in (51, 50):
    d = pickle.load(open(f'{W}/r{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in d['runs']:
        by[r['task']].append(r)
    print(f'== race {race}')
    summ = collections.Counter()
    for (w, t, v, p), s in sorted(st[(race, 'all')].items()):
        if not s or s[0] != 'dialogue' or d['shape'][t] != 'one':
            continue
        run = [r for r in by[t] if r['agent'] == w and r['validator'][:8] == v][0]
        items = {m.group(1).lower() for m in (FOR.search(x) for x in run['msgs']) if m}
        widths = [len(f) for f in run['asked_forms']]
        multi_item = len(items) > 1
        summ[(w, s[1], 'multi-item questions' if multi_item else 'one item named')] += 1
        print(f'  {w:8s} {s[1]:6s} {t} {v} items named {sorted(items)} widths {widths} order lines {len(run["order"])}')
    print('  summary:', dict(summ))
