import json, pickle, collections
n = 51
runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-verify/data/r{n}o.pkl', 'rb'))
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
cls = {}
for t, g in by.items():
    c = collections.Counter(len(r['order']) for r in g if r['order'])
    k = c.most_common(1)[0][0] if c else 0
    mx = max(r['step_count'] or 0 for r in g)
    cls[t] = 'one' if k <= 1 else ('two' if k == 2 else ('3+ short' if mx <= 52 else ('3 long' if k == 3 else '4+ long')))
rows = [json.loads(l) for l in open('/work/_tensor/oro/private/oro/forks/fork_2/analysis/race51_field_rows.jsonl')]
for who in ('train', 'sasu_v8'):
    c = collections.Counter()
    for r in rows:
        if r['agent'] != who:
            continue
        c[(cls[r['task']], r['stage'], r['detail'] if r['stage'] == 'dialogue' else '')] += 1
    print(who)
    for k in sorted(c):
        if k[1] == 'dialogue':
            print('   ', k, c[k])
