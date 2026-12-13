import json, gzip, glob, sys, collections
raw = sys.argv[1]; tasks = set(sys.argv[2].split(','))
sel = json.load(open(raw + '/race-selection.json'))['agents']
out = collections.defaultdict(list)
for a in sel:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            if it['item_id'] not in tasks: continue
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            b = json.load(gzip.open(ps[0]))['body']
            out[it['item_id']].append((b.get('step_count'), a['agent_name'][:8], 'P' if b.get('passed') else b.get('termination_code')[:6]))
for t, v in out.items():
    print(t, sorted(v, reverse=True)[:14])
