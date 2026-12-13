import json, gzip, glob, sys, collections
raw = sys.argv[1]; name = sys.argv[2]
sel = json.load(open(raw + '/race-selection.json'))['agents']
a = [x for x in sel if x['agent_name'] == name][0]
doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
seen = set()
for g in doc['body']['generated_results']:
    for it in g['items']['items']:
        fam = it['family']
        if fam in seen: continue
        seen.add(fam)
        eid = it['episode_result_id']
        body = json.load(gzip.open(glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")[0]))['body']
        print('=====', fam, it['item_id'], body.get('passed'), body.get('failure_category'), body.get('termination_code'), body.get('step_count'))
        print('keys', list(body.keys()))
        for s in body['interaction'][:40]:
            print('STEP keys', list(s.keys()))
            for c in s.get('calls') or []:
                print('  CALL', c.get('tool_name'), json.dumps(c.get('args'))[:300])
                print('    OBS', json.dumps(c.get('observation'))[:600])
            if s.get('shopper_message'): print('  SHOPPER', str(s['shopper_message'])[:300])
