import json, collections, sys
for race in ('50', '51', '49'):
    path = f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto/steps{race}.jsonl'
    try:
        R = [json.loads(l) for l in open(path)]
    except FileNotFoundError:
        continue
    print('== race', race, 'rows', len(R), collections.Counter(r['agent'] for r in R))
    for agent in ('train', 'sasu_v8'):
        for rs in ('OWN', 'RS1', 'RS2'):
            hit = []
            for r in R:
                if r['agent'] != agent or r['role'] != 'buy' or not r.get('ok') or not r.get('gate') or not r['passed']:
                    continue
                g = r['gate'][rs]; rl = g['ruled_lines_read']
                if isinstance(rl, list) and rl:
                    hit.append((r['task'], r['run'], r['step'], g['left'], g['tail'], [(x[0], x[2][:28]) for x in rl]))
            print(f'  {agent:8s} {rs}: passed runs whose executed checkout v12 holds: {len(hit)}')
            for h in hit: print('        ', h)
