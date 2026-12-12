import json, gzip, os, collections, re
RAW = '/work/_tensor/oro/harvest/race50-2026-12-11/raw'
sel = json.load(open(RAW + '/race-selection.json'))['agents']
a = sel[0]
doc = json.load(gzip.open(f"{RAW}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
it = doc['generated_results'][0]['items']['items'][0]
eid = it['episode_result_id']
body = json.load(gzip.open(f"{RAW}/feedback/{eid[:2]}/{eid}.json.gz"))['body']
for s in body['interaction']['steps'] if isinstance(body['interaction'], dict) else body['interaction']:
    for c in s['calls']:
        o = json.dumps(c.get('observation'))
        if re.search(r'reply|shopper|customer|message', o, re.I) and 'records' not in o:
            print(c['tool_name'], json.dumps(c['args'])[:200]); print('  OBS', o[:400])
print(type(body['interaction']), list(body['interaction'].keys()) if isinstance(body['interaction'], dict) else '')
