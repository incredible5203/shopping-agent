import pickle, re, itertools
cats = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/cats.pkl', 'rb'))
def norm(s):
    s = s.lower().replace('&', 'and')
    s = re.sub(r'[^a-z0-9/ ]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()
STOP = {'and', 'or', 'the', 'of', 'for', 's', 'men', 'women', 'mens', 'womens', 'parts', 'accessories', 'set', 'sets'}
def toks(s):
    out = set()
    for t in norm(s).replace('/', ' ').split():
        if t in STOP: continue
        if t.endswith('es') and len(t) > 4: t = t[:-2]
        elif t.endswith('s') and len(t) > 3: t = t[:-1]
        out.add(t)
    return out
per_race_raw = {}
per_race_norm = {}
for race in (49, 50, 51):
    raws = set()
    for fam, c in sorted(cats[race].items()):
        print('race %d world %s: %d categories (raw)' % (race, fam, len(c)))
        raws |= set(c)
    per_race_raw[race] = raws
    per_race_norm[race] = {norm(x) for x in raws}
    print('race %d distinct raw %d normalized %d' % (race, len(raws), len(per_race_norm[race])))
    fams = sorted(cats[race])
    for a, b in itertools.combinations(fams, 2):
        A, B = {norm(x) for x in cats[race][a]}, {norm(x) for x in cats[race][b]}
        print('   within %d: %s vs %s share %d (Jaccard %.2f)' % (race, a, b, len(A & B), len(A & B) / len(A | B)))
for a, b in itertools.combinations((49, 50, 51), 2):
    print('across %d vs %d: raw shared %d; normalized shared %d' % (a, b, len(per_race_raw[a] & per_race_raw[b]), len(per_race_norm[a] & per_race_norm[b])))
# token overlap across races
print()
for a, b in itertools.combinations((49, 50, 51), 2):
    pairs = []
    for x in sorted(per_race_raw[a]):
        for y in sorted(per_race_raw[b]):
            sh = toks(x) & toks(y)
            if sh:
                pairs.append((x, y, sorted(sh)))
    print('token-sharing pairs %d vs %d: %d' % (a, b, len(pairs)))
    for p in pairs: print('    ', p)
print()
for race in (49, 50, 51):
    print(race, sorted(per_race_raw[race]))
