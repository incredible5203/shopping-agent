import collections, glob, gzip, json, re, sys
KEYS = ('category', 'kind', 'area', 'item_section', 'aisle_name', 'product_department', 'department', 'section', 'aisle', 'shelf', 'group', 'type_group', 'catalog_section', 'product_line')
PIPE = re.compile(r'(?:^|\| |\n)\s*(' + '|'.join(KEYS) + r'): ([^|\n]{2,60}?)\s*(?= \||\n|$)')
RAW = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
def walk(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in KEYS and isinstance(v, str) and 1 < len(v) < 60:
                out[(k, v.strip().lower())] += 1
            walk(v, out)
    elif isinstance(o, list):
        for v in o:
            walk(v, out)
    elif isinstance(o, str):
        for m in PIPE.finditer(o):
            out[(m.group(1), m.group(2).strip().lower())] += 1
res = {}
for race, raw in RAW.items():
    fam = collections.defaultdict(collections.Counter)
    for i, f in enumerate(sorted(glob.glob(raw + '/feedback/*/*.json.gz'))):
        if i % 3:  # every third episode is enough to enumerate a catalogue's categories
            continue
        b = json.load(gzip.open(f))['body']
        c = collections.Counter()
        for s in b.get('interaction') or []:
            for call in s.get('calls') or []:
                walk(call.get('observation'), c)
        fam[b.get('family')].update(c)
    res[race] = fam
    for f, c in fam.items():
        keys = collections.Counter()
        for (k, v), n in c.items():
            keys[k] += n
        vals = {v for (k, v), n in c.items() if n >= 10}
        print(race, f, 'keys', dict(keys), 'values(>=10)', len(vals))
for a, b in ((49, 50), (49, 51), (50, 51)):
    va = {v for c in res[a].values() for (k, v), n in c.items() if n >= 10}
    vb = {v for c in res[b].values() for (k, v), n in c.items() if n >= 10}
    print(a, b, 'values', len(va), len(vb), 'shared', sorted(va & vb))
