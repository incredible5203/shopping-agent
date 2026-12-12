import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
tools = collections.Counter()
keys = collections.Counter()
n = 0
for a in sel[:3]:
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    b = doc['body']
    print(a['agent_name'], [k for k in b.keys()], 'gen', len(b.get('generated_results') or []), 'val', len(b.get('validator_results') or []) if isinstance(b.get('validator_results'), list) else type(b.get('validator_results')))
    for g in b.get('generated_results') or []:
        for it in (g.get('items') or {}).get('items') or []:
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            body = json.load(gzip.open(ps[0]))['body']
            n += 1
            for s in body.get('interaction') or []:
                for c in s.get('calls') or []:
                    tools[c.get('tool_name')] += 1
                    keys[(c.get('tool_name'), tuple(sorted((c.get('args') or {}).keys())))] += 1
print(n)
for k, v in tools.most_common(): print(v, k)
for k, v in keys.most_common(30): print(v, k)
