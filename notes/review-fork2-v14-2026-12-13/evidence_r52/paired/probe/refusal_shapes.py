import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
c = collections.Counter(); ex = {}
for a in sel:
    if a['agent_name'] not in ('train', 'sasu_v8'): continue
    doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            eid = it['episode_result_id']
            ps = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
            if not ps: continue
            b = json.load(gzip.open(ps[0]))['body']
            calls = [cc for s in b['interaction'] for cc in s.get('calls') or []]
            for i, cc in enumerate(calls):
                o = cc.get('observation')
                if isinstance(o, dict) and 'refusal' in o:
                    inner = o.get('observation')
                    k = (a['agent_name'], cc['tool_name'], json.dumps(sorted(inner.keys())) if isinstance(inner, dict) else type(inner).__name__, 'last call' if i == len(calls) - 1 else 'more calls')
                    c[k] += 1
                    ex.setdefault(k[1:3], json.dumps(o)[:220])
for k, v in sorted(c.items()): print(v, k)
for k, v in ex.items(): print(k, v)
