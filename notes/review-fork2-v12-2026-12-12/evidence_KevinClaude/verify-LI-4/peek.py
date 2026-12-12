import json, gzip, glob, sys
raw = '/work/_tensor/oro/harvest/race51-2026-12-12/raw'
vid = '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'
sel = json.load(open(raw + '/race-selection.json'))['agents']
rid = next(a['race_id'] for a in sel if a['agent_version_id'] == vid)
doc = json.load(gzip.open(f'{raw}/race/{rid}/{vid}/problems.json.gz'))
print(doc.keys(), doc['body'].keys())
g = doc['body'].get('generated_results') or []
print(type(g), len(g))
print(json.dumps(g[0], indent=1)[:1500])
