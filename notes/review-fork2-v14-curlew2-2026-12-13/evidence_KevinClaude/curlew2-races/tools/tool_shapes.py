import json,gzip,glob,collections,sys,os
raw=sys.argv[1]
sel=json.load(open(raw+'/race-selection.json'))['agents']
ex={}; cnt=collections.Counter(); endcodes=collections.defaultdict(collections.Counter)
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
            if n>600: break
            b=json.load(gzip.open(fp))['body']
            last=None
            for s in b['interaction']:
                for c in s.get('calls') or []:
                    k=(b['family'],c.get('tool_name'))
                    cnt[k]+=1; last=c.get('tool_name')
                    if k not in ex or (len(ex[k])<2 and json.dumps(c.get('args'))!=ex[k][0][0]):
                        ex.setdefault(k,[]).append((json.dumps(c.get('args'))[:200], json.dumps(c.get('observation'))[:300]))
            endcodes[b['termination_code']][(b['family'],last)]+=1
for k in sorted(ex):
    print(k, cnt[k])
    for a,o in ex[k]: print('   A',a); print('   O',o)
for t,c in endcodes.items(): print(t, c.most_common(12))
