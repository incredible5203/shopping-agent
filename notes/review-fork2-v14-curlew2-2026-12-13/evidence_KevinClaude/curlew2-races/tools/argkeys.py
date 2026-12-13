import json,gzip,glob,collections,sys,os
raw=sys.argv[1]
sel=json.load(open(raw+'/race-selection.json'))['agents']
keys=collections.defaultdict(collections.Counter); n=0
for a in sel:
    p=f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    d=json.load(gzip.open(p))
    for g in d['body']['generated_results']:
        for it in g['items']['items']:
            e=it['episode_result_id']; fp=f"{raw}/feedback/{e[:2]}/{e}.json.gz"
            if not os.path.exists(fp): continue
            n+=1
            if n>1500: break
            b=json.load(gzip.open(fp))['body']
            for s in b['interaction']:
                for c in s.get('calls') or []:
                    for k,v in (c.get('args') or {}).items():
                        keys[c['tool_name']][(k,type(v).__name__)]+=1
for t,c in sorted(keys.items()): print(t, dict(c))
