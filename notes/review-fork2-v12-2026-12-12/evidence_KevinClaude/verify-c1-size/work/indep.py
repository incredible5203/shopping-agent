"""Independent recomputation (my own parsing, matching and reply reading) of reply rates to several-item questions
by width and the held-back subject's position. Inputs: raw{race}.pkl from load_raw.py (my raw loader) and, for the
several-item task set only, the evidence pickles' 'shape' (order size), cross-checked below by an order-free proxy."""
import collections, pickle, re, sys, json

PACE = re.compile(r"one question|single (?:query|enquiry|matter|delivery|deliveries)|\bsingly\b|just the one|one query|one subject|"
                  r"one matter|just the first|the first (?:and|on its own|of those|matter|thing|bit|question)|ask (?:me )?the first|"
                  r"in turn|in sequence|lone (?:query|question)|pace it|slow the pace|stack your|apiece|separately|single file|"
                  r"split that up|questions in a breath|heap of questions|one at a|after i've answered|ask the next|"
                  r"pile of questions|whole sack|most pressing|more than i can catch|single enquiry|hold the rest|"
                  r"give me the first|first matter only|put the next one|one and wait|steadier, with one matter", re.I)
CONF = re.compile(r"again|another way|plainer|simpler|plain (?:version|language)|lost|confused|puzzled|follow|clue|"
                  r"squinting|catch the|caught the|untangle|translator|driving at|asking me|tangled|clearer|sense of|"
                  r"what exactly|the line of it|make sense|came through|fog|slipped", re.I)
NOPREF = re.compile(r"mind|fussed|favourite|preference|open|leaning|choose|pick|whatever|any |anything|care|free hit|"
                    r"view on|nothing i'd|no stake|own judgement|bother|owt|nowt|neither|surprise me|opinion|"
                    r"never given|select|suits|all the same|relaxed|any option|thought|attached|destination|whichever|"
                    r"which one would you|happy with|happy to", re.I)
ACK = re.compile(r"thanks|cheers|ta very|understood|taken on board|pencilled|noted|logged|received|tucked away|"
                 r"in the bag|hum along|good to know|lovely", re.I)

def key(t):
    return ' '.join(str(t or '').lower().split())

MANUAL_NOPREF = ("i've no particular wish there", "i could take it or leave it", "i've no particular fancy there")

def generic_class(t):
    if any(m in t for m in MANUAL_NOPREF):
        return 'nopref'
    if PACE.search(t):
        return 'pacing'
    if ACK.search(t) and not CONF.search(t) and not NOPREF.search(t):
        return 'ack'
    if NOPREF.search(t) and not CONF.search(t):
        return 'nopref'
    if CONF.search(t):
        return 'confused'
    if ACK.search(t):
        return 'ack'
    return 'confused'   # every remaining generic text was read: all are requests to repeat or simplify

Q = re.compile(r"\b(?:what|which) (.+?) (?:would you like|do you want|do you prefer|are you after|should (?:i|we|it|they)|do you need)"
               r"(?: (?:for|on|with|in) (?:the |your |each |these |those )?(.+?))?\?", re.I)
LEAD = re.compile(r"^(?:for|regarding|about|on) (?:the |your |each )?([^,?]{2,60}),", re.I)
OFTHE = re.compile(r"\b([a-z][a-z0-9 /&'.-]{1,40}?) of (?:the|your|my) ([a-z][a-z0-9 /&',.-]{1,60}?)(?=[.,;!?]| (?:is|are|stays|"
                   r"should|must|has|to|as|when|in|at|and|i |that|which|because|so|like|or|comes|gets|falls|goes|locked|"
                   r"pinned|sorted|set|matching|landing|coming|down|wants|simply|department|concerned)\b|$)", re.I)
STOP = {'the', 'a', 'an', 'and', 'or', 'of', 'for', 'your', 'my', 'set', 'sets', 'pair', 'pairs', 'item', 'items', 'one',
        'each', 'these', 'those', 'new', 'some', 'with', 'pack', 'kit'}

def norm_words(text):
    out = set()
    for w in re.findall(r'[a-z]+', str(text or '').lower()):
        if w in STOP or len(w) < 3:
            continue
        if w.endswith('ies') and len(w) > 5:
            w = w[:-3] + 'y'
        elif w.endswith('es') and len(w) > 5 and w[-3] in 'sxz':
            w = w[:-2]
        elif w.endswith('s') and len(w) > 4 and not w.endswith('ss'):
            w = w[:-1]
        out.add(w)
    return out

def norm_prop(p):
    return ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', p.lower()).split())

def parse_question(m):
    hit = Q.search(m)
    if not hit:
        return None
    raw_props = re.split(r',\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+', hit.group(1))
    props = [norm_prop(p) for p in raw_props if norm_prop(p)]
    item = hit.group(2)
    if not item:
        lead = LEAD.match(m.strip())
        item = lead.group(1) if lead else ''
    return props, norm_words(item)

def prop_match(asked, stated):
    """asked property (from question) vs stated property (from reply 'X of the Y')"""
    if asked == stated:
        return True
    a, s = asked.split(), stated.split()
    # stated may carry a leading article-like word; allow suffix match on whole words
    return len(a) >= 1 and (s[-len(a):] == a or a[-len(s):] == s) and min(len(a), len(s)) >= 1 and abs(len(a) - len(s)) <= 1

def build(race, shape_src):
    runs = pickle.load(open(f'raw{race}.pkl', 'rb'))
    spread = collections.defaultdict(set)
    for r in runs:
        for _, rep in r['pairs']:
            spread[key(rep)].add(r['task'])
    gen = {k: generic_class(k) for k, v in spread.items() if len(v) >= 5}
    # held-back (property, category words): stated in non-generic replies of >= 2 runs of the task
    pairs_runs = collections.defaultdict(collections.Counter)
    for r in runs:
        mine = set()
        for _, rep in r['pairs']:
            if key(rep) in gen:
                continue
            for hit in OFTHE.finditer(rep):
                prop = norm_prop(hit.group(1))
                prop = ' '.join(prop.split()[-3:])
                cat = frozenset(norm_words(hit.group(2)))
                if prop and cat:
                    mine.add((prop, cat))
        pairs_runs[r['task']].update(mine)
    held = {t: [(p, c) for (p, c), n in cnt.items() if n >= 2] for t, cnt in pairs_runs.items()}
    return runs, gen, held

def subject_flags(props, item, held_t):
    flags = []
    for p in props:
        f = '-'
        for hp, hc in held_t:
            if prop_match(p, hp):
                if item and (item & hc):
                    f = 'S'
                    break
                f = 'H'
        flags.append(f)
    return flags

def reply_kind(rep, gen, props, flags):
    k = key(rep)
    if k in gen:
        return gen[k]
    low = k
    subj = [p for p, f in zip(props, flags) if f == 'S']
    if subj:
        first_s = subj[0]
        if re.search(r'\b' + re.escape(first_s) + r'\b', low):
            return 'answered first subject'
        if any(re.search(r'\b' + re.escape(s) + r'\b', low) for s in subj[1:]):
            return 'answered other subject'
    if PACE.search(low):
        return 'pacing (non-generic)'
    if any(re.search(r'\b' + re.escape(p) + r'\b', low) for p in props):
        return 'named an asked property'
    return 'other'

if __name__ == '__main__':
    pass
