import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
shown = 0
c = collections.Counter()
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            if it['family'] != sys.argv[2]: continue
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            body = json.load(gzip.open(ps[0]))['body']
            if body.get('termination_code') != 'placed_order': continue
            calls = [c_ for s in body['interaction'] for c_ in s.get('calls') or []]
            holds = [c_ for c_ in calls if c_.get('tool_name') in ('HoldToBasket','SummaryMyItems')]
            ok = any(c_['tool_name']=='HoldToBasket' and isinstance(c_.get('observation'),dict) and any(v is True for v in c_['observation'].values()) for c_ in holds) or any(c_['tool_name']=='SummaryMyItems' for c_ in holds)
            if not ok:
                c[a['agent_name']] += 1
                if shown < 4:
                    shown += 1
                    print('==', a['agent_name'], body['task_id'], body.get('passed'))
                    for c_ in calls[-6:]:
                        print('  ', c_['tool_name'], json.dumps(c_.get('args'))[:200], '->', json.dumps(c_.get('observation'))[:300])
print(c)
