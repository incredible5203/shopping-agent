import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
want = {'06b0998b', '06b18422', '06b1d546'}
for a in sel:
    if a['agent_version_id'][:8] not in want:
        continue
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    tot = have = passed = 0
    for g in (doc.get('body') or {}).get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            tot += 1
            p = glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz")
            if p:
                have += 1
                b = json.load(gzip.open(p[0]))['body']
                passed += bool(b.get('passed'))
    print(a['agent_name'], a['race_score'], 'episodes', tot, 'feedback', have, 'passed_in_feedback', passed)
