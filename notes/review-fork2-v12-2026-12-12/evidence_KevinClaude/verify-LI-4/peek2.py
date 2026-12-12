import json, gzip, glob, sys
raw = '/work/_tensor/oro/harvest/race51-2026-12-12/raw'
eid = '971575a9-213c-4ea5-ab82-afc52cd545de'
p = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz')[0]
b = json.load(gzip.open(p))['body']
print(b.keys())
inter = b['interaction']
print(type(inter), len(inter))
for k, s in enumerate(inter[:30]):
    print(k, {kk: (str(vv)[:300]) for kk, vv in s.items()})
