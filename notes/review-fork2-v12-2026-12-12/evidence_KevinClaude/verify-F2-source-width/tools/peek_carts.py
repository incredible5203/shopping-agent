import gzip, json, glob, sys, re, collections
raw = sys.argv[1]
PID = re.compile(r'^p-[0-9a-f]{12}$')
sel = json.load(open(raw + '/race-selection.json'))['agents']
seen_fam = collections.Counter()
for agent in sel[:6]:
    doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
    for group in doc['body'].get('generated_results') or []:
        for item in (group.get('items') or {}).get('items') or []:
            paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
            if not paths: continue
            body = json.load(gzip.open(paths[0]))['body']
            fam = body.get('family')
            if seen_fam[fam] >= 1 or not body.get('passed'): continue
            seen_fam[fam] += 1
            # find observations with list of dicts having a p- id
            for step in body['interaction']:
                for c in step['calls']:
                    obs = c.get('observation')
                    if isinstance(obs, dict):
                        for k, v in obs.items():
                            if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) and any(any(isinstance(val, str) and PID.match(val) for val in x.values()) for x in v):
                                print(fam, c['tool_name'], k, json.dumps(v[0])[:160])
            print('---', fam, body['task_id'], body['termination_code'])
