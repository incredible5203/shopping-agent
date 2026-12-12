import pickle, collections, re, sys
d = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-4/dialogues.pkl', 'rb'))
def stem(w):
    w = w.lower()
    for suf in ('ies', 'es', 's'):
        if w.endswith(suf) and len(w) > len(suf) + 3:
            return w[:-len(suf)]
    return w
GENERIC = {'type', 'size', 'style', 'kind', 'the', 'of', 'and', 'or', 'for'}
def mentions(reply, prop):
    low = reply.lower()
    if re.search(r'\b' + re.escape(prop.lower()) + r'\b', low):
        return 'exact'
    words = [stem(w) for w in re.findall(r'[a-z]+', prop.lower()) if w not in GENERIC and len(w) > 2]
    rw = {stem(w) for w in re.findall(r'[a-z]+', low)}
    if words and all(w in rw for w in words):
        return 'words'
    return None
for race in ('r49', 'r50', 'r51'):
    for who in ('sasu_v8', 'train'):
        runs = d.get((race, who))
        if not runs:
            continue
        c = collections.Counter()
        ex = []
        spread = collections.defaultdict(set)
        for r in runs:
            for m, a, w in r['seq']:
                if a:
                    spread[a.strip().lower()].add(r['task'])
        for r in runs:
            for m, a, w in r['seq']:
                if not (w and w[0] >= 2 and a):
                    continue
                c['stacked'] += 1
                hits = [p for p in w[1] if mentions(a, p)]
                exact = [p for p in w[1] if mentions(a, p) == 'exact']
                if len(hits) >= 1:
                    c['>=1 listed named'] += 1
                if len(hits) >= 2:
                    c['>=2 listed named (words)'] += 1
                    ex.append((r['task'], r['val'], m, a, hits, len(spread[a.strip().lower()])))
                if len(exact) >= 2:
                    c['>=2 listed named (exact)'] += 1
        print(race, who, dict(c))
        for e in ex[:30]:
            print('    ', e[0], e[1], '| Q:', e[2][:120], '| A:', e[3][:260], '| hits', e[4], '| tasks with this reply', e[5])
