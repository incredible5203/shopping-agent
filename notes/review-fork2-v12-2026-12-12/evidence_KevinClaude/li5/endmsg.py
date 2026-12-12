# Proxy for end-stage message duties (v12 reserves max(order, end) messages; the source reserves order only):
# tasks where >= 3 field agents (not train / sasu_v8) ended a declined run with a non-question message in its last two
# steps, and whether any field agent sent a non-question message after carting in a placed run (order-stage duty proxy).
import json, gzip, glob, collections, re
RAW = {'r49': '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
for race, raw in RAW.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    end_agents = collections.defaultdict(set)
    declined = collections.defaultdict(set)
    for a in sel:
        if a['agent_name'] in ('train', 'sasu_v8'):
            continue
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for g in doc['body'].get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                p = glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz")
                if not p:
                    continue
                b = json.load(gzip.open(p[0]))['body']
                if b.get('termination_code') != 'declined':
                    continue
                declined[b['task_id']].add(a['agent_name'])
                steps = b.get('interaction') or []
                tail = steps[-3:-1] if len(steps) >= 2 else steps
                if any(s.get('message') and '?' not in str(s['message']) for s in tail):
                    end_agents[b['task_id']].add(a['agent_name'])
    T = [t for t, ags in end_agents.items() if len(ags) >= 3]
    print(f'{race}: tasks with >=3 field agents sending a non-question message just before declining: {len(T)} '
          f'(of {len(declined)} tasks with a field decline); dist {sorted(collections.Counter(len(v) for v in end_agents.values()).items())}')
