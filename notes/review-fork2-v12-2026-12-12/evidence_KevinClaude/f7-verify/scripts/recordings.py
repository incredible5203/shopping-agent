import json, sys, collections
base = sys.argv[1]
probes = ['probe01-planner-practice-tools-unbound', 'probe02-planner-practice', 'probe03-planner-v1-13', 'probe04-planner-v2abc-13']
PRAC = ['t-31121a0ab9', 't-559c052a99', 't-5ae33c1dde', 't-70ef000b3f', 't-82a9890683', 't-a6d85e34f3']
recs = collections.defaultdict(list)
for p in probes:
    for line in open(f'{base}/{p}/results.jsonl'):
        r = json.loads(line)
        recs[r['task']].append((p[:7], r))
def canon(o):
    return json.dumps(o, sort_keys=True)
for tid in sorted(recs):
    print('==', tid, 'PRAC' if tid in PRAC else 'QUAL')
    rows = recs[tid]
    for p, r in rows:
        print('  %s run=%s items=%s msgs=%s planned=%s points=%s decoys=%s hints=%s' % (p, r.get('run'), r.get('items'), r.get('messages'), r.get('planned'), r.get('points'), r.get('decoys'), json.dumps(r.get('hints'))[:200]))
    # distinct recorded per probe
    for pp in ('probe03', 'probe04'):
        rr = [canon(r.get('recorded')) for p, r in rows if p == pp]
        print('   distinct recorded in %s: %d of %d' % (pp, len(set(rr)), len(rr)))
    r3 = set(canon(r.get('recorded')) for p, r in rows if p == 'probe03')
    r4 = set(canon(r.get('recorded')) for p, r in rows if p == 'probe04')
    print('   probe03 == probe04 recorded:', r3 == r4)
