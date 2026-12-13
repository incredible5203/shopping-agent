import json,gzip,glob,sys,collections
raw=sys.argv[1]
sel=json.load(open(raw+'/race-selection.json'))['agents']
want={'06b0998b','06b18422','06b1a93e','06b1c18e'}
tools=collections.Counter(); fam=collections.defaultdict(set); keys=collections.defaultdict(collections.Counter)
term=collections.Counter(); fc=collections.Counter(); ends=collections.Counter()
for a in sel:
    if a['agent_version_id'][:8] not in want: continue
    doc=json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
    for g in doc['body']['generated_results']:
        for it in g['items']['items']:
            ps=glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz")
            if not ps: continue
            b=json.load(gzip.open(ps[0]))['body']
            term[(a['agent_name'],b['termination_code'])]+=1
            ends[(a['agent_name'],b.get('end_reason'),b.get('outcome'))]+=1
            for s in b['interaction']:
                for c in s.get('calls') or []:
                    tools[c['tool_name']]+=1; fam[c['tool_name']].add(b['family'])
                    keys[c['tool_name']][tuple(sorted((c.get('args') or {}).keys()))]+=1
for t,n in tools.most_common():
    print(n,t,sorted(fam[t]),dict(keys[t]))
print(term); print(ends)
