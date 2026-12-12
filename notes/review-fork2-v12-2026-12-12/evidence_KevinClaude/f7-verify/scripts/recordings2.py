import json, sys, collections
base = sys.argv[1]
probes = ['probe03-planner-v1-13', 'probe04-planner-v2abc-13']
PRAC = ['t-31121a0ab9', 't-559c052a99', 't-5ae33c1dde', 't-70ef000b3f', 't-82a9890683', 't-a6d85e34f3']
recs = collections.defaultdict(list)
for p in probes:
    for line in open(f'{base}/{p}/results.jsonl'):
        r = json.loads(line)
        recs[r['task']].append((p[:7], r))
def canon(o):
    return json.dumps(o, sort_keys=True)
first = True
for tid in sorted(recs):
    rows = recs[tid]
    if first:
        rec = rows[0][1]['recorded']
        print('recorded keys:', list(rec.keys()))
        for k, v in rec.items():
            print('  ', k, type(v).__name__, (list(v.keys()) if isinstance(v, dict) else None))
        first = False
    out = []
    for key in ('brief', 'brief.late', 'plan'):
        for pp in ('probe03', 'probe04'):
            vals = [canon(r['recorded'].get(key)) for p, r in rows if p == pp]
            out.append('%s/%s:%d' % (key, pp, len(set(vals))))
        a = set(canon(r['recorded'].get(key)) for p, r in rows if p == 'probe03')
        b = set(canon(r['recorded'].get(key)) for p, r in rows if p == 'probe04')
        out.append('%s 03==04:%s' % (key, a == b))
    # planned lists
    pl = [(p, tuple(r.get('planned') or [])) for p, r in rows]
    print(tid, 'PRAC' if tid in PRAC else 'QUAL', ' '.join(out))
    for p, t in pl:
        print('      ', p, list(t)[:8])
