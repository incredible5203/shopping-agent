"""Per-message table for race 49/50. Each row: race, agent, run, val, task, idx (0-based message index), step, q, a, kind,
props (parsed asked properties, None if unparsed), width, held (task held set), named_held, revealed (props stated in answer)."""
import sys, re, pickle, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused')
import classify as K
HERE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/'
Q1 = re.compile(r'^\s*(?:what|which) (.+?) (?:would you like|do you want|do you need|would you prefer|should (?:it|they) (?:be|have)) for (?:the |your |a |an )?(.+?)\s*\?\s*$', re.I | re.S)
Q2 = re.compile(r'^\s*for (?:the |your |a |an )?(.+?), (?:what|which) (.+?) (?:would you like|do you want|do you need|would you prefer)\s*\?\s*$', re.I | re.S)
def parse(q):
    q = q or ''
    m = Q1.match(q)
    if m: props, item = m.group(1), m.group(2)
    else:
        m = Q2.match(q)
        if not m: return None, None
        item, props = m.group(1), m.group(2)
    ps = [p.strip().lower() for p in re.split(r',\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+', props) if p.strip()]
    return ps, re.sub(r'\W+', ' ', item.lower()).strip()
def norm(p): return re.sub(r'[_\s]+', ' ', p.lower()).strip()
def build(race):
    E = pickle.load(open(HERE + f'e{race}.pkl', 'rb'))
    K.build_fixed(race, E)
    rows = []
    vocab = collections.defaultdict(set)
    for e in E:
        for i, (s, q, a) in enumerate(e['msgs']):
            ps, item = parse(q)
            if ps:
                for p in ps:
                    if 2 < len(p) < 40: vocab[e['task']].add(norm(p))
    for e in E:
        for i, (s, q, a) in enumerate(e['msgs']):
            ps, item = parse(q)
            rows.append(dict(race=race, agent=e['agent'], run=e['run'], val=e['val'], task=e['task'], idx=i, nmsg=len(e['msgs']), step=s,
                             q=q, a=a, kind=K.kind(race, a), props=[norm(p) for p in ps] if ps else None, item=item,
                             width=len(ps) if ps else 0, passed=e['passed']))
    # revealed props in answer replies
    for r in rows:
        r['revealed'] = set()
        if r['kind'] != 'answer' or not r['a']: continue
        low = r['a'].lower().replace('_', ' ')
        taken = []
        for p in sorted(vocab[r['task']], key=len, reverse=True):
            if re.search(r'\b' + re.escape(p) + r'\b', low) and not any(p in y for y in taken):
                r['revealed'].add(p); taken.append(p)
    held = collections.defaultdict(collections.Counter)
    for r in rows:
        for p in r['revealed']: held[r['task']][p] += 1
    heldset = {t: {p for p, n in c.items() if n >= 2} for t, c in held.items()}
    for r in rows:
        h = heldset.get(r['task'], set())
        r['held'] = h
        r['named_held'] = bool(r['props'] and (set(r['props']) & h))
        r['first_held'] = bool(r['props'] and r['props'][0] in h)
    return E, rows, heldset
if __name__ == '__main__':
    for race in (50, 49):
        E, rows, hs = build(race)
        pickle.dump((rows, hs), open(HERE + f'rows{race}.pkl', 'wb'))
        print(race, len(rows), 'parsed', sum(r['props'] is not None for r in rows), 'tasks with held', sum(bool(v) for v in hs.values()), 'of', len({r['task'] for r in rows}))
        print('  kinds by parsed?', collections.Counter((r['props'] is not None, r['kind']) for r in rows))
