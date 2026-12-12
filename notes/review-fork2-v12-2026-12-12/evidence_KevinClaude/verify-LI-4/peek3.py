import json, gzip, glob, sys
raw = '/work/_tensor/oro/harvest/race51-2026-12-12/raw'
eid = '971575a9-213c-4ea5-ab82-afc52cd545de'
p = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz')[0]
b = json.load(gzip.open(p))['body']
inter = b['interaction']
for k in (0, 3, 15):
    for c in inter[k]['calls']:
        print(k, c['tool_name'], json.dumps(c['observation'])[:3000])
        print()
