import json, collections
R = [json.loads(l) for l in open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto/steps51.jsonl')]
rows = [json.loads(l) for l in open('/work/_tensor/oro/private/oro/forks/fork_2/analysis/race51_field_rows.jsonl')]
for agent in ('train', 'sasu_v8'):
    print('=====', agent)
    end = [r for r in rows if r['agent'] == agent and r['stage'] == 'ending']
    for e in sorted(end, key=lambda r: (r['detail'], r['task'])):
        steps = [x for x in R if x['agent'] == agent and x['task'] == e['task'] and x['val'] == e['validator']]
        refs = [x for x in steps if x['role'] == 'refuse']
        holds = []
        for x in steps:
            g = x.get('gate') or {}
            for rs in ('OWN', 'RS1', 'RS2'):
                if rs in g and isinstance(g[rs]['ruled_lines_read'], list) and g[rs]['ruled_lines_read']:
                    holds.append((x['role'], x['step'], rs, [(l[0], l[2][:30], g[rs]['lines'][l[0]]['accepted']) for l in g[rs]['ruled_lines_read']]))
        last = refs[-1] if refs else None
        print(e['task'], e['validator'], e['detail'][9:], '| refuse steps', [(x['step'], x['final'], x['ok'], len(x['cart'])) for x in refs], '| maxs', steps[0]['maxs'] if steps else None)
        for h in holds: print('      hold:', h)
