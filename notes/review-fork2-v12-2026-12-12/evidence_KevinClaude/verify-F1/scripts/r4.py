import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1/scripts')
import prep as PR, moves as M  # noqa

CAT = re.compile(r"\b([a-z][a-z0-9 /&'-]{1,40}?) of the ([a-z][a-z0-9 /&',-]{1,60}?)(?=[.,;!?]| (?:is|are|stays|wants|comes|gets|simply|should|must|falls|has|to|as|when|matching|locked|pinned|landing|coming|sorted|goes|department|concerned|down|set|in|at|and|i|that|which|because|so|like|or|it|for|with|has|will|needs|can|stay)\b|$)", re.I)
res = {}
listing = {}
for race in (49, 50, 51):
    runs, by, vocab, shape, held, spread = PR.prep(race)
    lc = collections.Counter()
    for r in runs:
        for c, n in r['cats'].items():
            if len(c) < 60:
                lc[c.lower()] += n
    listing[race] = {c for c, n in lc.items() if n >= 20}
    cats = collections.defaultdict(collections.Counter)   # category phrase -> held-back props
    for r in runs:
        for (k, props), (_, rep) in zip(r['cls'], r['pairs']):
            if k != 'requirement':
                continue
            for m in CAT.finditer(rep):
                cat = ' '.join(m.group(2).lower().split())
                if cat in listing[race]:
                    for p in props:
                        cats[cat][p] += 1
    res[race] = cats
    print(f'race {race}: listing categories (>=20 sightings) {len(listing[race])}; categories named in requirement replies and matching a listing category {len(cats)}')
    print('   ', sorted(cats)[:40])
print()
for a, b in ((49, 50), (49, 51), (50, 51)):
    ex = listing[a] & listing[b]
    wa = {c: M.norm_words(c) for c in listing[a]}; wb = {c: M.norm_words(c) for c in listing[b]}
    fuzzy = sorted({(x, y) for x in wa for y in wb if wa[x] & wb[y]})
    print(f'races {a} vs {b}: exact shared listing categories {len(ex)} {sorted(ex)}; word-overlap pairs {len(fuzzy)}: {fuzzy[:12]}')
# would a property prior (not per category) transfer? top held-back property names per race
print()
for race in (49, 50, 51):
    c = collections.Counter()
    for cat, props in res[race].items():
        for p in props:
            c[p] += 1
    print(f'race {race}: held-back property names by number of categories they occur in: {c.most_common(10)}')
