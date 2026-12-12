"""Independent base layer for verifying finding M1-7 (my own parse and subject logic; the repo's reader and loader only).

- runs: cache/r{race}.pkl, built by load.py from field_divergence.load (repo loader).
- reply classes: shopper_replies.reply_class (the dialect-free reader the v13 draft names), spread over the race.
- vocabulary per task: race_process_probe.asked_properties (as width_within_task.py / item_match_probe.py).
- held-back property: named by a requirement reply in >= 2 runs of the task.
- item category of a held-back property: item_match_probe.CATEGORY on requirement replies, (prop, category) stated
  in >= 2 runs; category words by item_match_probe.words.
- my own question parser (ordered properties per clause, item words per clause).
"""
import collections, pickle, re, sys
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
import shopper_replies as S  # noqa
import race_process_probe as P  # noqa
import item_match_probe as IM  # noqa
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-7/cache'

VERBS = (r"would you like|would you prefer|do you want|do you prefer|do you need|should|are you after|are you looking for|"
         r"works? (?:best )?for you|suits? you|is your preference|did you have in mind|do you have in mind")
CLAUSE = re.compile(r"(?:what|which)\s+(.+?)\s+(?:" + VERBS + r")\b(.*)$", re.I | re.S)
ITEM_TAIL = re.compile(r"\b(?:for|on|with|in)\s+(?:the |your |each |these |those |this |that )?(.+)$", re.I | re.S)
LEAD_ITEM = re.compile(r"^\W*(?:and |also |now |next |)(?:for|regarding|about|on|as for)\s+(?:the |your |each |these |those )?([^,?]{2,60}),", re.I)


def norm(p):
    p = ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', str(p).lower()).split())
    return re.sub(r'^(?:the|a|an|your|any) ', '', p)


def parse(message):
    """ordered list of (prop, item_words) over the message's question clauses."""
    out = []
    text = str(message or '')
    for clause in re.findall(r'[^?]*\?', text):
        m = CLAUSE.search(clause)
        if not m:
            continue
        raw_props = re.split(r',\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+|/', m.group(1))
        props = [norm(p) for p in raw_props if norm(p)]
        tail = ITEM_TAIL.search(m.group(2) or '')
        item = tail.group(1) if tail else ''
        if not item.strip():
            lead = LEAD_ITEM.match(clause.strip())
            item = lead.group(1) if lead else ''
        iw = IM.words(item)
        out += [(p, iw) for p in props]
    return out


def load(race):
    runs = pickle.load(open(f'{CACHE}/r{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    spread = S.reply_spread(runs)
    for r in runs:
        r['rc'], r['heard'], r['cats'] = [], set(), set()
        for msg, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            r['rc'].append((kind, {norm(p) for p in props}))
            if kind == 'requirement':
                r['heard'] |= {norm(p) for p in props}
                for hit in IM.CATEGORY.finditer(reply):
                    inside = S.named(hit.group(1), vocab[r['task']])
                    for prop in inside or props:
                        r['cats'].add((norm(prop), hit.group(2).strip().lower()))
        r['asks'] = [parse(m) for m, _ in r['pairs']]
        r['widths'] = [len(P.asked_properties(m)) for m, _ in r['pairs']]
    tasks = {}
    for t, g in by.items():
        sizes = collections.Counter(r['norder'] for r in g if r['placed'] and r['norder'])
        several = bool(sizes) and sizes.most_common(1)[0][0] > 1
        held = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
        cats = collections.defaultdict(set)
        for pair, n in collections.Counter(c for r in g for c in r['cats']).items():
            if n >= 2 and pair[0] in held:
                cats[pair[0]] |= IM.words(pair[1])
        kinds = collections.Counter(k for r in g for k, _ in r['rc'])
        pace_runs = sum(any(k == 'pacing' for k, _ in r['rc']) for r in g)
        tasks[t] = {'several': several, 'held': held, 'cats': dict(cats), 'kinds': kinds, 'pace_runs': pace_runs,
                    'nruns': len(g)}
    return runs, by, tasks


def status(task, prop, iw):
    """'point' (held-back prop asked of its item), 'held-other' (held-back prop, another known item), 'held-noitem',
    'held-unmatched', 'held-nocat' (held-back prop without a known category), 'other' (not held back)."""
    if prop not in task['held']:
        return 'other'
    cats = task['cats']
    if prop not in cats:
        return 'held-nocat'
    if not iw:
        return 'held-noitem'
    if iw & cats[prop]:
        return 'point'
    if any(iw & cats[q] for q in cats):
        return 'held-other'
    return 'held-unmatched'


def answered(kind, props, prop):
    """the reply is a requirement naming prop (substring either way)."""
    return kind == 'requirement' and any(prop == q or prop in q or q in prop for q in props)
