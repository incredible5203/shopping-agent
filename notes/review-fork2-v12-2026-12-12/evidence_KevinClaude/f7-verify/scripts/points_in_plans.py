import json, sys, collections
base = sys.argv[1]
probes = ['probe01-planner-practice-tools-unbound', 'probe02-planner-practice', 'probe03-planner-v1-13', 'probe04-planner-v2abc-13']
recs = collections.defaultdict(list)
for p in probes:
    for line in open(f'{base}/{p}/results.jsonl'):
        r = json.loads(line)
        recs[r['task']].append((p[:7], r))
for tid in sorted(recs):
    print('==', tid)
    for p, r in recs[tid]:
        pts = '; '.join('%s pos=%s hinted=%s asked=%s decoy_before=%s' % (x['point'], x.get('plan_position'), x.get('hinted'), x.get('asked'), x.get('decoy_before')) for x in r.get('points') or [])
        print('   %s run%s | %s | decoys=%s' % (p, r.get('run'), pts, r.get('decoys')))
