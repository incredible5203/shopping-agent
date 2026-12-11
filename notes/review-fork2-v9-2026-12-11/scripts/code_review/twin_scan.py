import gzip, json, re, collections, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import agent, ROOT
m, _ = agent('9')
rows = [json.loads(l) for l in gzip.open(ROOT + '/notes/qualifying-replica/data/catalogue.jsonl.gz', 'rt') if l.strip()]
by = collections.defaultdict(lambda: collections.defaultdict(list))
co = collections.defaultdict(collections.Counter)
for r in rows:
    d = r.get('detail') or {}
    aisle = d.get('aisle_name')
    names = set()
    for k, v in (d.get('facts') or {}).items():
        by[aisle][m._words(k)].append(str(v).strip().lower())
        names.add(m._words(k))
    for a in names:
        for b in names:
            co[aisle][(a, b)] += 1
G = m.TWIN_GENERIC
for aisle, keys in by.items():
    for a in keys:
        core = m._spelled(a) - G
        if not core: continue
        for b in keys:
            if b != a and m._spelled(b) - G == core and m._spelled(b) != m._spelled(a):
                meas = lambda vals: sum(1 for v in vals if re.match(m.MEASURED_VALUE, v)) * 2 > len(vals)
                both = co[aisle][(a, b)]
                print(f'{aisle}: label {a!r} ({len(keys[a])}, measured={meas(keys[a])}) twin {b!r} ({len(keys[b])}, measured={meas(keys[b])}) co-occur={both}  values a={collections.Counter(keys[a]).most_common(3)} b={collections.Counter(keys[b]).most_common(3)}')
