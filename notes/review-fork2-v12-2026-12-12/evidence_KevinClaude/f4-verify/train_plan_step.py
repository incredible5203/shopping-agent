import pickle, collections, statistics
TRAIN = {'06b1a93e-1129-7e5d-8000-8f587de472cd': 'train v1', '06b1c18e-4993-77b8-8000-9f3b3fb20d6a': 'train v2'}
SASU = '06b18422-cab0-7988-8000-c61201e76116'
for n in (50, 51):
    runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-verify/data/r{n}o.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    info = {}
    for t, g in by.items():
        c = collections.Counter(len(r['order']) for r in g if r['order'])
        k = c.most_common(1)[0][0] if c else 0
        info[t] = (k, max(r['step_count'] or 0 for r in g))
    print('race', n)
    for who in ('train', 'sasu'):
        rows = []
        for r in runs:
            if (who == 'train' and r['agent_id'] not in TRAIN) or (who == 'sasu' and r['agent_id'] != SASU):
                continue
            k, mx = info[r['task']]
            if k < 3 or mx <= 52:
                continue
            fq = next((s['i'] for s in r['steps'] if s['shopper']), None)
            rows.append((k, mx, r['step_count'], fq, (mx - fq) if fq else None))
        fqs = [x[3] for x in rows if x[3]]
        lb = [x[4] for x in rows if x[4] is not None]
        print(f'  {who}: long 3+-item runs {len(rows)}, with a question {len(fqs)}; first-question step median {statistics.median(fqs) if fqs else None} range {min(fqs) if fqs else None}-{max(fqs) if fqs else None}')
        for k in (3, 4, 5):
            sub = [x for x in rows if min(x[0], 5) == k and x[4] is not None]
            if sub:
                l = sorted(x[4] for x in sub)
                print(f'     size {k}: lower bound of steps left at first question (task max used - first q step): n={len(l)} min {l[0]} median {statistics.median(l)} max {l[-1]}; >53: {sum(v > 53 for v in l)}, >69: {sum(v > 69 for v in l)}, >86: {sum(v > 86 for v in l)}')
