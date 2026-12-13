import json,gzip,glob,collections,sys,os
raw=sys.argv[1]
sel=json.load(open(raw+'/race-selection.json'))['agents']
names=collections.Counter(); modes=collections.Counter(); obskeys=collections.Counter()
for a in sel:
    p=f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(p): continue
    d=json.load(gzip.open(p))
    for g in d['body']['generated_results']:
        for it in g['items']['items']:
            e=it['episode_result_id']; fp=f"{raw}/feedback/{e[:2]}/{e}.json.gz"
            if not os.path.exists(fp): continue
            b=json.load(gzip.open(fp))['body']
            for s in b['interaction']:
                for c in s.get('calls') or []:
                    t=c.get('tool_name'); names[(b['family'],t)]+=1
                    if t in ('TaskWrapUp','order_end'):
                        modes[(t,json.dumps({k:v for k,v in (c.get('args') or {}).items() if not str(v).startswith('p-')}), json.dumps(c.get('observation'))[:80])]+=1
                    o=c.get('observation')
                    if isinstance(o,dict):
                        for k,v in o.items():
                            if isinstance(v,list) and v and all(isinstance(x,str) for x in v) and not any(x.startswith(('id:','item_id','item_product_id')) for x in v):
                                obskeys[(t,k)]+=1
for k,v in sorted(names.items()): print(k,v)
for k,v in modes.most_common(30): print(v,k)
for k,v in obskeys.most_common(60): print(v,k)
