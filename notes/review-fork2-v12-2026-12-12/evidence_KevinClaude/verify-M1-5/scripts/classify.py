"""Independent reply reader: requirement = reply text seen in < SPREAD tasks of the race that names a catalogue
attribute key of the task (keys from the observations, not from the agents' questions).
Property = key ending right before the first ' of the ', else the earliest key outside a referenced-listing clause.
Category = longest catalogue category starting right after ' of the ' (else None).
Writes cache/cls{race}.pkl: runs with 'req' [(prop, cat)] per run and 'rc' list of reply classes."""
import pickle, collections, re, sys
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
SPREAD = int(sys.argv[1]) if len(sys.argv) > 1 else 5
def key(t): return re.sub(r'\s+', ' ', str(t or '').strip().lower())
REF = re.compile(r"(?:listing|page|value for)\b.*?(?:gives|names|hands over to|points to|defers to(?: does\))?)", re.S)

def find_keys(text, vocab):
    """[(pos, key)] whole-word matches, longest first at a position, no overlaps"""
    hits = []
    for k in vocab:
        for m in re.finditer(r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])', text):
            hits.append((m.start(), m.end(), k))
    hits.sort(key=lambda h: (h[0], -(h[1] - h[0])))
    out, end = [], -1
    for s, e, k in hits:
        if s >= end:
            out.append((s, k)); end = e
    return out

def read(text, vocab, cats):
    t = key(text)
    i = t.find(' of the ')
    if i >= 0:
        left = t[:i]
        best = None
        for k in vocab:
            if (left == k or left.endswith(' ' + k)) and (best is None or len(k) > len(best)):
                best = k
        if best:
            right = t[i + 8:]
            cat = None
            for c in cats:
                if right.startswith(c) and (cat is None or len(c) > len(cat)):
                    cat = c
            return best, cat, 'of-the'
    stripped = REF.sub(' ', t)
    hits = find_keys(stripped, vocab)
    if hits:
        return hits[0][1], None, 'earliest'
    return None, None, None

for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/runs{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    spread = collections.defaultdict(set)
    for r in runs:
        for m, rep in r['pairs']:
            spread[key(rep)].add(r['task'])
    tvocab = {t: sorted(set().union(*[r['keys'] for r in g]), key=len, reverse=True) for t, g in by.items()}
    tcats = {t: set().union(*[r['cats'] for r in g]) for t, g in by.items()}
    how = collections.Counter()
    for r in runs:
        r['req'] = []
        r['rc'] = []
        for m, rep in r['pairs']:
            k = key(rep)
            if len(spread[k]) >= SPREAD:
                r['rc'].append(('generic', None, None)); continue
            prop, cat, via = read(rep, tvocab[r['task']], tcats[r['task']])
            if prop:
                r['req'].append((prop, cat)); r['rc'].append(('requirement', prop, cat)); how[via] += 1
            else:
                r['rc'].append(('unclassed', None, None)); how['unclassed'] += 1
    pickle.dump(runs, open(f'{C}/cls{race}_s{SPREAD}.pkl', 'wb'))
    print(race, 'spread', SPREAD, dict(how))
