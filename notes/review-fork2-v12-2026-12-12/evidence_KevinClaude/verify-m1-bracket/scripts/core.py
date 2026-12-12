"""Independent property parser, reply classes (hand labels), held-back sets. verify-m1-bracket."""
import pickle, re, collections
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/data'
STOP = re.compile(r"\s+(?:would you like|would you want|would you prefer|would suit|should|do you|are you|does|is it|is there|for the|for your|for each|for these|for this|on the|you'd like|you would like|you want|you need|matters?)\b")

def norm(p):
    p = re.sub(r"[^a-z0-9&/' -]+", ' ', p.lower())
    p = ' '.join(p.split())
    p = re.sub(r"^(?:the|your|a|any|kind of|kinds of)\s+", '', p)
    return p.strip()

def split_props(span):
    parts = re.split(r",\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+|\s*/\s*(?=[a-z]{3,}\s)", span)
    out = []
    for p in parts:
        p = norm(p)
        if 2 < len(p) < 40 and p not in out:
            out.append(p)
    return out

def parse(msg):
    """ordered list of asked properties (all what/which clauses of the first question), [] if none"""
    q = str(msg or '').split('?')[0].lower()
    props = []
    for m in re.finditer(r"\b(?:what|which)\s+(.+?)(?=$|" + STOP.pattern[3:] + ")", q):
        span = m.group(1)
        span = re.split(r"\s+(?:would|should|do|does|are|is)\s", span)[0]
        for p in split_props(span):
            if p not in props:
                props.append(p)
    return props

def key(t):
    return ' '.join(str(t or '').lower().split())

def named_in(text, vocab):
    low = ' ' + key(text) + ' '
    hits = [p for p in vocab if re.search(r'(?<![a-z0-9])' + re.escape(p) + r'(?![a-z0-9])', low)]
    return {p for p in hits if not any(p != q and p in q for q in hits)}

def load(race):
    runs = pickle.load(open(f'{D}/race{race}.pkl', 'rb'))
    shape = pickle.load(open(f'{D}/shape{race}.pkl', 'rb'))
    labels = pickle.load(open(f'{D}/labels.pkl', 'rb'))[race]
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: {p for r in g for m, _ in r['pairs'] for p in parse(m)} for t, g in by.items()}
    for r in runs:
        r['msgs'] = []
        for m, rep in r['pairs']:
            k = key(rep)
            asked = parse(m)
            if not k:
                cls, said = 'none', set()
            elif k in labels:
                cls = labels[k]
                said = named_in(rep, vocab[r['task']]) if cls == 'requirement' else set()
            else:
                said = named_in(rep, vocab[r['task']])
                cls = 'requirement' if said else 'unclassed'
            r['msgs'].append({'m': m, 'reply': rep, 'asked': asked, 'cls': cls, 'said': said})
    held = {}
    for t, g in by.items():
        c = collections.Counter()
        for r in g:
            got = set()
            for x in r['msgs']:
                if x['cls'] == 'requirement':
                    got |= x['said']
            c.update(got)
        held[t] = {p for p, n in c.items() if n >= 2}
    return runs, shape, held, vocab
