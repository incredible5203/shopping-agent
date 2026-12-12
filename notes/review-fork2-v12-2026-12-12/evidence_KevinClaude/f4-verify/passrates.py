import pickle, collections
TRAIN = {'06b1a93e-1129-7e5d-8000-8f587de472cd': 'train v1', '06b1c18e-4993-77b8-8000-9f3b3fb20d6a': 'train v2'}
SASU = '06b18422-cab0-7988-8000-c61201e76116'
for n in (49, 50, 51):
    runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-verify/data/r{n}o.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    info = {}
    for t, g in by.items():
        c = collections.Counter(len(r['order']) for r in g if r['order'])
        k = c.most_common(1)[0][0] if c else 0
        mx = max(r['step_count'] or 0 for r in g)
        info[t] = (k, mx)
    groups = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0, 0])
    for t, g in by.items():
        k, mx = info[t]
        if k <= 1:
            key = 'size<=1'
        elif k == 2:
            key = 'size 2'
        elif mx <= 52:
            key = 'size 3+, max used <=52 (short)'
        elif k == 3:
            key = 'size 3, max used >52 (long)'
        else:
            key = 'size 4+, max used >52 (long)'
        row = groups[key]
        row[0] += 1
        row[1] += len(g)
        row[2] += sum(r['passed'] for r in g)
        s = [r for r in g if r['agent_id'] == SASU]
        tr = [r for r in g if r['agent_id'] in TRAIN]
        row[3] += sum(r['passed'] for r in s); row[4] += len(s)
        row[5] += sum(r['passed'] for r in tr); row[6] += len(tr)
    print(f'race {n}')
    for key in sorted(groups):
        tk, nr, ps, sp, sn, tp, tn = groups[key]
        print(f'   {key:34s} tasks {tk:3d}  field {ps}/{nr} ({ps/nr:.1%})  sasu {sp}/{sn}  train {tp}/{tn}')
