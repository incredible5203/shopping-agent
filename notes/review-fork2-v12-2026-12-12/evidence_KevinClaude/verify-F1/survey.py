import json, gzip, glob, sys, collections
raw = sys.argv[1]
sel = json.load(open(raw + '/race-selection.json'))['agents']
names = collections.Counter()
n = 0
for agent in sel[:3]:
    doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
    for group in (doc.get('body') or {}).get('generated_results') or []:
        for item in (group.get('items') or {}).get('items') or []:
            p = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
            if not p: continue
            body = json.load(gzip.open(p[0]))['body']
            for s in body.get('interaction') or []:
                for c in s.get('calls') or []:
                    names[c.get('tool_name')] += 1
            n += 1
            if n > 150: break
print(n, names.most_common())
