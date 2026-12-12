import json, sys, collections
base = sys.argv[1]
PRAC = ['t-31121a0ab9', 't-559c052a99', 't-5ae33c1dde', 't-70ef000b3f', 't-82a9890683', 't-a6d85e34f3']
pos = collections.defaultdict(list)
hint = collections.defaultdict(list)
for probe in ('probe03-planner-v1-13', 'probe04-planner-v2abc-13'):
    for line in open(f'{base}/{probe}/results.jsonl'):
        r = json.loads(line)
        if r['task'] not in PRAC:
            continue
        for p in r['points']:
            pos[(r['task'], p['point'])].append(p.get('plan_position'))
            hint[(r['task'], p['point'])].append(p.get('hinted'))
tot1 = tot3 = 0
for k in sorted(pos):
    ps = pos[k]
    at1 = sum(1 for x in ps if x == 1)
    le3 = sum(1 for x in ps if x is not None and x <= 3)
    tot1 += at1; tot3 += le3
    print(k, 'positions', ps, 'rank1', at1, '/4  top3', le3, '/4  hinted', hint[k])
print('points', len(pos), 'rank1 total', tot1, '/32  top3 total', tot3, '/32')
print('points never in top3 in all 4 recordings:', sum(1 for k in pos if all(x is None or x > 3 for x in pos[k])),
      '; points not in top3 in at least one recording:', sum(1 for k in pos if any(x is None or x > 3 for x in pos[k])))
