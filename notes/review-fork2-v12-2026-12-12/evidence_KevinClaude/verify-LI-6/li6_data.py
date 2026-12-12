# Independent data layer for verifying LI-6 (own question parser, own point/item attribution).
# Reads the race caches built by the repository loader (field_divergence.load); uses the repository's reply reader
# (shopper_replies.reply_class) and its vocabulary helper; everything else is written here.
import sys, re, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import shopper_replies as S
import race_process_probe as P

CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/cache'
STOPW = {'the', 'a', 'an', 'and', 'or', 'of', 'for', 'your', 'my', 'set', 'sets', 'pair', 'pairs', 'item', 'items', 'one',
         'each', 'these', 'those', 'new', 'some', 'women', 'woman', 'men', 'man', 'kid', 'kids', 'girl', 'girls', 'boy',
         'boys', 'unisex', 'adult', 'baby', 'plus', 'size', 'other', 'product', 'products', 'with', 'in', 'on', 'to'}
# question forms seen in the field (several agents): own patterns, not the review's QRE
Q1 = re.compile(r"\b(?:what|which) ([^?]+?) (?:would you like|do you want|do you need|should it have|are you after|do you prefer|would you prefer)"
                r"(?: (?:for|on|with|in) (?:the |your |each |these |those |a |an )?([^?]+?))?\s*(?:,\s*for example[^?]*)?\?", re.I)
Q2 = re.compile(r"\bfor (?:the |your )([^,?]+?), (?:what|which) ([^?]+?) (?:would you like|do you want|do you need|do you prefer)", re.I)
Q3 = re.compile(r"\bwhich ([^?]+?) should (?:the |your )([^?]+?) have\?", re.I)


def norm(p):
    return ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', str(p).lower()).split())


def stem(w):
    if w.endswith('ies') and len(w) > 5:
        return w[:-3] + 'y'
    if w.endswith('es') and len(w) > 5 and w[-3] in 'sxz':
        return w[:-2]
    if w.endswith('s') and len(w) > 4 and not w.endswith('ss'):
        return w[:-1]
    return w


def iwords(text):
    return frozenset(stem(w) for w in re.findall(r'[a-z]+', str(text or '').lower()) if len(w) >= 3 and w not in STOPW and stem(w) not in STOPW)


def split_labels(s):
    parts = re.split(r',\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+', s)
    return [norm(p) for p in parts if 0 < len(norm(p)) < 40]


def parse(message):
    """[(labels, item phrase)] for each question in a message."""
    m = str(message or '')
    out = []
    for hit in Q2.finditer(m):
        out.append((split_labels(hit.group(2)), hit.group(1).strip().lower(), hit.span()))
    for hit in Q3.finditer(m):
        if not any(a <= hit.start() < b for _, _, (a, b) in out):
            out.append((split_labels(hit.group(1)), hit.group(2).strip().lower(), hit.span()))
    for hit in Q1.finditer(m):
        if not any(a <= hit.start() < b or hit.start() <= a < hit.end() for _, _, (a, b) in out):
            out.append((split_labels(hit.group(1)), (hit.group(2) or '').strip().lower(), hit.span()))
    out.sort(key=lambda x: x[2][0])
    return [(l, i) for l, i, _ in out if l]


SRC = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example (.+?))?\?$')


def parse_src(message):
    """Exact parse of the source format (train / sasu_v8): 'What a, b or c would you like for the X?'"""
    hit = SRC.match(str(message or ''))
    if not hit:
        return []
    body = hit.group(1)
    if ' or ' in body:
        head, last = body.rsplit(' or ', 1)
        labels = [x.strip() for x in head.split(', ')] + [last.strip()]
    else:
        labels = [body.strip()]
    return [([norm(x) for x in labels if norm(x)], hit.group(2).strip().lower())]


def load(name):
    runs = pickle.load(open(f'{CACHE}/{name}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    spread = S.reply_spread(runs)
    for r in runs:
        r['cls'] = []
        for m, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            # race-51 template phrases the reader classes as 'generic other' (same two fixes the review applied)
            if kind == 'generic other':
                if re.search(r"single matter|first matter on its own|single file", reply, re.I):
                    kind = 'pacing'
                elif re.search(r"slipped through my fingers|give it me again", reply, re.I):
                    kind = 'confused'
            r['cls'].append((kind, {norm(p) for p in props}))
        src = r['agent'] in ('train', 'sasu_v8')
        r['qs'] = [(parse_src(m) if src else parse(m)) or (parse(m) if src else []) for m, _ in r['pairs']]
    tasks = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        several = bool(sizes) and sizes.most_common(1)[0][0] > 1
        # reveal events: (prop, item words of the asking question, reply 'of the X' words)
        heard_runs = collections.Counter()
        ev = collections.defaultdict(list)
        for r in g:
            hs = set()
            for (m, reply), (kind, props), qs in zip(r['pairs'], r['cls'], r['qs']):
                if kind != 'requirement':
                    continue
                hs |= props
                ofw = set()
                for hit in re.finditer(r"\bof the ([a-z][a-z0-9 /&',-]{1,60}?)(?=[.,;!?]| (?:is|are|when|as|to|and|that|which|so|i|must|should|has|gets|comes|stays)\b|$)", reply.lower()):
                    ofw |= iwords(hit.group(1))
                for p in props:
                    asked_items = [iwords(it) for labels, it in qs if p in labels]
                    if asked_items:
                        for w in asked_items:
                            ev[p].append(frozenset(w | ofw))
                    else:
                        ev[p].append(frozenset(ofw))
            for p in hs:
                heard_runs[p] += 1
        points = {}
        for p, n in heard_runs.items():
            if n < 2:
                continue
            sets = [s for s in ev[p] if s]
            # group the item word sets of this property's reveals by overlap
            groups = []
            for s in sets:
                hit = [gr for gr in groups if gr & s]
                merged = set(s)
                for gr in hit:
                    merged |= gr
                    groups.remove(gr)
                groups.append(merged)
            points[p] = [frozenset(gr) for gr in groups] or [frozenset()]
        tasks[t] = {'several': several, 'runs': g, 'points': points, 'vocab': vocab[t]}
    return tasks


def is_point(points, prop, item_words):
    """prop asked of an item (item word set) is a known held-back point of that item."""
    if prop not in points:
        return False
    for gw in points[prop]:
        if not gw or not item_words or (gw & item_words):
            return True
    return False


if __name__ == '__main__':
    for name in sys.argv[1:]:
        tasks = load(name)
        pickle.dump(tasks, open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-6/{name}_tasks.pkl', 'wb'))
        sev = sum(1 for t in tasks.values() if t['several'])
        print(name, 'tasks', len(tasks), 'several', sev, 'points', sum(len(t['points']) for t in tasks.values() if t['several']))
