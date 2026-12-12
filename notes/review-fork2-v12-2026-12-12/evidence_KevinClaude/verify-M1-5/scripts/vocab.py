"""Per-run catalogue vocabulary (attribute keys, category names) from the raw observations, independent of the
agents' questions. Adds 'keys' and 'cats' sets to the cached runs (matched by episode id)."""
import json, gzip, glob, pickle, re, collections
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
ATTR = {'facts', 'properties_table', 'item_properties', 'attributes_table', 'features_map'}
CATK = {'category', 'area', 'item_section', 'kind'}
STR_ATTR = re.compile(r'(?:features_map|facts|properties_table|item_properties|attributes_table): (.*?)(?: \| [a-z_]+: |$)', re.S)
STR_CAT = re.compile(r'(?:^|\| )(?:category|area|item_section|kind): (.*?)(?: \| |$)')

def norm(k):
    return ' '.join(re.sub(r'[_\-]+', ' ', str(k).lower()).split())

def walk(o, keys, cats):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ATTR and isinstance(v, dict):
                keys.update(norm(x) for x in v.keys())
            elif k in CATK and isinstance(v, str):
                cats.add(norm(v).replace(' ', ' '))
            else:
                walk(v, keys, cats)
    elif isinstance(o, list):
        for v in o:
            walk(v, keys, cats)
    elif isinstance(o, str) and ('=' in o or 'category:' in o):
        for m in STR_ATTR.finditer(o):
            for part in m.group(1).split('; '):
                if '=' in part:
                    keys.add(norm(part.split('=', 1)[0]))
        for m in STR_CAT.finditer(o):
            cats.add(' '.join(m.group(1).lower().split()))

for race, raw in RAWS.items():
    runs = pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))
    byeid = {r['eid']: r for r in runs}
    for eid, r in byeid.items():
        p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
        body = json.load(gzip.open(p[0]))['body']
        keys, cats = set(), set()
        for s in body.get('interaction') or []:
            for c in s.get('calls') or []:
                walk(c.get('observation'), keys, cats)
        r['keys'] = {k for k in keys if 2 < len(k) < 40}
        r['cats'] = {' '.join(c.lower().split()) for c in cats if 2 < len(c) < 80}
    pickle.dump(runs, open(f'{C}/runs{race}.pkl', 'wb'))
    print(race, 'runs with keys', sum(1 for r in runs if r['keys']), 'mean keys', sum(len(r['keys']) for r in runs) / len(runs),
          'runs with cats', sum(1 for r in runs if r['cats']))
