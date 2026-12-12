"""Catalogue categories per race including pipe-delimited listing strings ('category: X' / 'kind: X' / 'area: X' /
'item_section: X' / 'aisle_name: X' / 'product_department: X'), every world, all runs. Overlap across races."""
import collections, glob, gzip, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import load_races as L  # noqa: E402
RAW = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
       51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
PIPE = re.compile(r'(?:^|\| )(?:category|kind|area|item_section|aisle_name|product_department|department|section|aisle): ([^|]+?)(?= \||$)')


def norm(c):
    return ' '.join(str(c or '').lower().replace('&', 'and').split())


def strings(o, out):
    if isinstance(o, str):
        if ' | ' in o and 'p-' in o:
            out.append(o)
    elif isinstance(o, dict):
        for v in o.values():
            strings(v, out)
    elif isinstance(o, list):
        for v in o:
            strings(v, out)


cats = {}
for race, raw in RAW.items():
    per = collections.defaultdict(collections.Counter)
    for f in sorted(glob.glob(raw + '/feedback/*/*.json.gz')):
        b = json.load(gzip.open(f))['body']
        fam = b.get('family')
        found = {}
        ss = []
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                L.walk(c.get('observation'), found)
                strings(c.get('observation'), ss)
        for v in found.values():
            per[fam][norm(v)] += 1
        for s in ss:
            for m in PIPE.findall(s):
                per[fam][norm(m)] += 1
    cats[race] = per
    allc = set().union(*[set(c) for c in per.values()])
    print(f'race {race}: ' + '; '.join(f'{w}: {len(c)} categories' for w, c in per.items()) + f'; distinct {len(allc)}')
    worlds = list(per)
    for i in range(len(worlds)):
        for j in range(i + 1, len(worlds)):
            a, b2 = set(per[worlds[i]]), set(per[worlds[j]])
            print(f'   within race {race}: {worlds[i]} vs {worlds[j]} share {len(a & b2)} (Jaccard {len(a & b2) / max(1, len(a | b2)):.2f})')
for a, b in ((49, 50), (49, 51), (50, 51)):
    A = set().union(*[set(c) for c in cats[a].values()])
    B = set().union(*[set(c) for c in cats[b].values()])
    print(f'across races {a} vs {b}: shared {len(A & B)} of {len(A)}/{len(B)}: {sorted(A & B)[:20]}')
