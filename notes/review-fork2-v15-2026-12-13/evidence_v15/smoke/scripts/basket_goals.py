import json
res = json.load(open('/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/outcomes.json'))['basket']
for v, t in res.items():
    goals = sum(1 for b in t.values() for g, c in b['parts'].items() if c == 'correct'); n = sum(len(b['parts']) for b in t.values())
    print(v, 'goals correct', goals, 'of', n, 'declined baskets', sum(1 for b in t.values() if b['cat'] == 'declined'),
          {b[:12]: sum(c == 'correct' for c in x['parts'].values()) for b, x in sorted(t.items())})
