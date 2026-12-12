# Shared parsing for the lane-input analysis. Reads the cached race runs (field_divergence.load output);
# uses the repository's dialect-free reply reader (shopper_replies.py). Nothing downloaded is executed.
import sys, re, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import shopper_replies as S
import race_process_probe as P

CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/cache'
QRE = re.compile(r"(?:what|which) (.+?) (?:would you like|do you want|should|are you after|do you prefer)"
                 r"(?: (?:for|on|with) (?:the |your |each |these |those |a |an )?([^?,]+?))?\s*(?:,|\?|$)", re.I)
CATEGORY = re.compile(r"\b([a-z][a-z0-9 /&'-]{1,40}?) of the ([a-z][a-z0-9 /&',-]{1,60}?)(?=[.,;!?]| (?:is|are|stays|wants|"
                      r"comes|gets|simply|should|must|falls|has|to|as|when|matching|locked|pinned|landing|coming|sorted|"
                      r"goes|department|concerned|down|set|in|at|and nothing|i |that|which|because|so|like|or)\b|$)", re.I)
PACING2 = re.compile(r"single matter|first matter on its own|single file", re.I)
CONFUSED2 = re.compile(r"slipped through my fingers|give it me again", re.I)
STOP = {'the', 'a', 'an', 'and', 'or', 'of', 'for', 'your', 'my', 's', 'set', 'sets', 'pair', 'pairs', 'item', 'items',
        'one', 'each', 'these', 'those', 'new', 'some', 'women', 'woman', 'men', 'man', 'kid', 'kids', 'girl', 'girls',
        'boy', 'boys', 'unisex', 'adult', 'baby', 'plus', 'size', 'other', 'accessorie', 'accessories', 'product', 'products'}


def norm(p):
    return ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', str(p).lower()).split())


def words(text):
    out = set()
    for w in re.findall(r'[a-z]+', str(text or '').lower()):
        if len(w) < 3:
            continue
        w = w[:-3] + 'y' if w.endswith('ies') and len(w) > 5 else (w[:-1] if w.endswith('s') and len(w) > 4 and not w.endswith('ss') else w)
        if w in STOP:
            continue
        out.add(w)
    return out


def questions(message):
    """[(props in order, item phrase)] for each 'what ... would you like for the X' question in a message."""
    out = []
    for hit in QRE.finditer(str(message or '')):
        props = [norm(p) for p in re.split(r',\s*(?:or\s+)?|\s+or\s+|\s+and\s+', hit.group(1)) if norm(p)]
        props = [p for p in props if 0 < len(p) < 40]
        if props:
            out.append((props, (hit.group(2) or '').strip().lower()))
    return out


def load(name):
    return pickle.load(open(f'{CACHE}/{name}.pkl', 'rb'))


def prepare(runs):
    """Adds per-task vocab, reply classes, held-back points and their shopper categories, and task shape."""
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    spread = S.reply_spread(runs)
    for r in runs:
        r['heard'] = set()
        r['cats'] = set()
        r['classes'] = []
        for _, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            if kind == 'generic other':
                if PACING2.search(reply):
                    kind = 'pacing'
                elif CONFUSED2.search(reply):
                    kind = 'confused'
            r['classes'].append((kind, props))
            if kind == 'requirement':
                r['heard'] |= props
                for hit in CATEGORY.finditer(reply):
                    inside = S.named(hit.group(1), vocab[r['task']])
                    for prop in inside or props:
                        r['cats'].add((prop, hit.group(2).strip().lower()))
    task = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        several = bool(sizes) and sizes.most_common(1)[0][0] > 1
        held = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
        cats = collections.defaultdict(set)
        for pair, n in collections.Counter(c for r in g for c in r['cats']).items():
            if n >= 2 and pair[0] in held:
                cats[pair[0]] |= words(pair[1])
        msgs = max(len(r['pairs']) for r in g)
        task[t] = {'several': several, 'held': held, 'cats': dict(cats), 'runs': g, 'vocab': vocab[t], 'msgs': msgs,
                   'passed': sum(r['passed'] for r in g)}
    return task, spread


def asked_sequence(r):
    """[(msg index, props, item words, reply class)] for every question of the run, in order."""
    out = []
    for i, ((m, reply), (kind, props_heard)) in enumerate(zip(r['pairs'], r['classes'])):
        for props, item in questions(m):
            out.append((i, props, words(item), kind, props_heard))
    return out


def clusters(info, agents=('train', 'sasu_v8')):
    """Item clusters of a task: union of question item-word sets (agents named) and point categories sharing a word."""
    sets = []
    for r in info['runs']:
        if agents is not None and r['agent'] not in agents:
            continue
        for _, _, iw, _, _ in asked_sequence(r):
            if iw:
                sets.append(frozenset(iw))
    for p, cw in info['cats'].items():
        if cw:
            sets.append(frozenset(cw))
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for s in sets:
        ws = sorted(s)
        for w in ws[1:]:
            parent[find(w)] = find(ws[0])
        if ws:
            find(ws[0])
    groups = collections.defaultdict(set)
    for w in list(parent):
        groups[find(w)].add(w)
    return {w: root for root, ws in groups.items() for w in ws}, dict(groups)


def cluster_of(iw, wmap):
    roots = collections.Counter(wmap[w] for w in iw if w in wmap)
    return roots.most_common(1)[0][0] if roots else None


def point_cluster(info, wmap):
    """{point property: cluster root or None (category unknown)}"""
    out = {}
    for p in info['held']:
        cw = info['cats'].get(p)
        out[p] = cluster_of(cw, wmap) if cw else None
    return out


def per_item(r, wmap):
    """{cluster: [props asked for it, in order, deduplicated]}, {cluster: first message index}"""
    lanes = collections.OrderedDict()
    first = {}
    for i, props, iw, kind, heard in asked_sequence(r):
        c = cluster_of(iw, wmap)
        lane = lanes.setdefault(c, [])
        first.setdefault(c, i)
        for p in props:
            if p not in lane:
                lane.append(p)
    return lanes, first
