# Independent lane[0] agreement: per run, the first property asked for each item phrase ("What A, B or C would you like
# for the X?"); items of two runs matched by a shared content word; agreement = same first property. Bands by the task's
# field max step count (> 80 or not). Several-item = two or more item phrases asked across train/sasu runs of the task.
import pickle, collections, re, itertools, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-2/race_left.pkl', 'rb'))
Q = re.compile(r"what (.+?) would you like for (?:the|your|each|these|those) ([^?]+?)\s*\?", re.I)
STOP = {'the', 'and', 'for', 'with', 'your', 'women', 'womens', "women's", 'men', "men's", 'mens', 'kids', 'set', 'sets', 'pair', 'pairs'}

def norm(p):
    p = ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', p.lower()).split())
    return re.sub(r's\b', '', p)

def words(x):
    return {w for w in re.findall(r'[a-z]{3,}', x.lower()) if w not in STOP}

def lanes(r):
    out = collections.OrderedDict()
    for m in r['msgs']:
        for hit in Q.finditer(m):
            props = [norm(p) for p in re.split(r',\s*(?:or\s+)?|\s+or\s+', hit.group(1)) if norm(p)]
            item = ' '.join(hit.group(2).lower().split())
            if props and item not in out:
                out[item] = props[0]
    return out

def agree(a, b):
    n = s = 0
    used = set()
    for ia, pa in a.items():
        wa = words(ia)
        match = next((ib for ib in b if ib not in used and (ib == ia or wa & words(ib))), None)
        if match is None:
            continue
        used.add(match)
        n += 1
        s += pa == b[match]
    return n, s

excl = len(sys.argv) > 1 and sys.argv[1] == 'excl'
for race in ('r50', 'r51'):
    rows = D[race]
    by = collections.defaultdict(list)
    for r in rows:
        by[r['task']].append(r)
    tab = collections.defaultdict(lambda: [0, 0])
    for t, g in by.items():
        if max(r['items'] for r in g) < 2:
            continue
        band = '>80' if g[0]['tmax'] > 80 else '<=80'
        g = [r for r in g if not (excl and race == 'r51' and r['agent'] == 'train' and str(r['validator']).startswith('5E2L'))]
        L = [(r['agent'], lanes(r)) for r in g]
        for (aa, la), (ab, lb) in itertools.combinations(L, 2):
            kind = 'cross' if aa != ab else 'same ' + aa
            n, s = agree(la, lb)
            tab[(band, kind)][0] += n; tab[(band, kind)][1] += s
    print('==', race, '(train runs on 5E2L excluded)' if excl and race == 'r51' else '')
    for k in sorted(tab):
        n, s = tab[k]
        print(f'   {k[0]:5s} {k[1]:13s} matched items {n:4d}  same lane[0] {s / max(1, n):6.1%}')
