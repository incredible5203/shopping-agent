import json,gzip,glob,collections,sys,os
raw=sys.argv[1]
sel=json.load(open(raw+'/race-selection.json'))['agents']
tools=collections.Counter(); keys=collections.Counter()
n=0
for a in sel:
    p=f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(p): continue
    d=json.load(gzip.open(p))
    for g in d['body']['generated_results']:
        for it in g['items']['items']:
            e=it['episode_result_id']; fp=f"{raw}/feedback/{e[:2]}/{e}.json.gz"
            if not os.path.exists(fp): continue
            n+=1
            if n>400: break
            b=json.load(gzip.open(fp))['body']
            keys[b.get('family')]+=1
            for s in b['interaction']:
                for c in s.get('calls') or []:
                    tools[c.get('tool_name')]+=1
print(n, keys.most_common(5), len(keys))
print(tools.most_common(40))
