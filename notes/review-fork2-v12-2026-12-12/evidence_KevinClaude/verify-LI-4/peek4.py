import json, gzip, glob, sys, collections
raw = sys.argv[1]; vid = sys.argv[2]
sel = json.load(open(raw + '/race-selection.json'))['agents']
rid = next(a['race_id'] for a in sel if a['agent_version_id'] == vid)
doc = json.load(gzip.open(f'{raw}/race/{rid}/{vid}/problems.json.gz'))
groups = doc['body'].get('generated_results') or doc['body'].get('validator_results') or []
n = 0
for g in groups:
    items = (g.get('items') or {}).get('items') or []
    print('validator', (g.get('identity') or {}).get('validator_hotkey', '')[:8], len(items))
    for it in items[:1]:
        eid = it['episode_result_id']
        p = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz')
        if not p: print('missing'); continue
        b = json.load(gzip.open(p[0]))['body']
        tools = collections.Counter()
        for s in b['interaction']:
            for c in s.get('calls') or []:
                tools[c.get('tool_name')] += 1
        print(tools)
        for s in b['interaction'][:12]:
            for c in s.get('calls') or []:
                print(c['tool_name'], json.dumps(c.get('args'))[:150], '->', json.dumps(c.get('observation'))[:700])
                print()
