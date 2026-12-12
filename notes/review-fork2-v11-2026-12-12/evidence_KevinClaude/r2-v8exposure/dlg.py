"""Dialogue features for race-49/50 cached episodes (c49.pkl / c50.pkl)."""
import re, collections, pickle
Q = re.compile(r"\b(?:what|which)\b[^?]*\b(?:would you like|do you (?:want|prefer|need)|should (?:it|they|the)|are you after)\b", re.I)
PARSE = re.compile(r"^(?:For the (?P<it1>.+?), )?(?:what|which) (?P<props>.+?) (?:would you like|should (?:the|it|they) [\w' -]+? have|do you (?:want|prefer|need))(?: for (?:the|your) (?P<it2>.+?))?\s*[?:]", re.I)
CONF = re.compile(r"again|more simply|plain(?:er)? (?:language|words|terms)|lost (?:my|the|me|you)|greek|didn't (?:follow|catch)|don't follow|can't follow|confus|puzzl|tangled|one ear|break (?:it|that) down|another way|what was that|struggling|rephrase|simpler|everyday|come again|pardon|scrambled|maths exam|more coffee|holiday mode|technical bits|i'm lost|year (?:four|six)|translator|squint|driving at|which bit|no address|chewed|sailed over|wobbl|mean there|meant for someone", re.I)
PACE = re.compile(r"one (?:question|subject|thing|matter|enquiry|query|at a)|first (?:thing|matter|question|bit|one)|give me the first|singly|in sequence|hold the rest|don't stack|just the one|then wait|heap of questions|in turn|slow down|one go|lone query|single (?:enquiry|query|deliveries|matter)|pile of questions|queue|pace it|first bit|single question|balls coming", re.I)
NOPREF = re.compile(r"no (?:real )?(?:opinion|leaning|preference|favourite|say|stake|view)|leave (?:it|that) open|whatever's usual|don't mind|not fussed|doesn't matter|nowt in my head|anything (?:works|goes|'ll do)|any option|surprise me|whichever|not know the difference|happy with the lot|free hit|take it or leave|no bother|all the same|open (?:on|to)|any of them|nothing (?:springs|comes|in particular)|haven't (?:a|really)|pick (?:whatever|freely|as you)|go with what|own good taste|i carry no|choose freely|flexible|what do most people|which would you reckon|i'm open|proceed as you like|not a bother|never given|can't say i mind|why would i mind|couldn't tell you|any .* (?:suits|will do|serve)|zero opinion|not something i've", re.I)
ACK = re.compile(r"thanks|wonderful|lovely|noted|cheers|perfect|smashing|taken on board|pencilled|jotted|logged|tucked away|loud and clear|right you are|understood|fair enough|good to know", re.I)
def kind(t):
    t = t or ''
    if PACE.search(t): return 'pacing'
    if CONF.search(t): return 'confused'
    if NOPREF.search(t): return 'nopref'
    if ACK.search(t) and len(t) < 110: return 'ack'
    return 'req?'
def parse(m):
    g = PARSE.search((m or '').strip())
    if not g: return None
    props = [p.strip().lower() for p in re.split(r",\s*|\s+or\s+", g.group('props')) if p.strip()]
    item = (g.group('it1') or g.group('it2') or '').strip().lower()
    return props, item
OFTHE = re.compile(r"([a-z][\w /&'-]*?) of (?:the|my|these|those) ([\w ,&/'-]+?)(?= (?:must|comes|set|has|gets|simply|sorted|matching|department|is|coming|except|than|to|regarding|I|in|fails|arriving|landing|lands)\b|[,.;?:!]|$)", re.I)
def episodes(path):
    eps = pickle.load(open(path, 'rb'))
    for e in eps:
        if e['missing']: continue
        ev = e['ev']; roles = [x[2] for x in ev]
        fc = next((k for k, r in enumerate(roles) if r == 'cart'), None)
        msgs = []
        for i, x in enumerate(ev):
            if x[2] != 'message': continue
            p = parse(x[3])
            msgs.append(dict(i=i, text=x[3], reply=x[4] or '', parsed=p, q=bool(Q.search(x[3])) or bool(p), precart=(fc is None or i < fc), kind=kind(x[4])))
        e['msgs'] = msgs
    return eps
def vocab_held(eps, min_eps=2):
    """per task: vocabulary of asked props; heard props per episode; held = props heard (req) in >= min_eps episodes"""
    by = collections.defaultdict(list)
    for e in eps:
        if not e['missing']: by[e['task']].append(e)
    vocab = {t: sorted({p for e in g for m in e['msgs'] if m['parsed'] for p in m['parsed'][0] if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    for e in eps:
        if e['missing']: continue
        for m in e['msgs']:
            m['heard'] = []
            if m['kind'] != 'req?': continue
            low, taken = m['reply'].lower(), []
            for p in vocab[e['task']]:
                if re.search(r'\b' + re.escape(p) + r'\b', low) and not any(p in y for y in taken):
                    taken.append(p)
            # also 'X of the Y' phrasing
            for mt in OFTHE.finditer(low):
                pre = mt.group(1).split()
                got = False
                for n in (3, 2, 1):
                    cand = ' '.join(pre[-n:])
                    if cand in vocab[e['task']] and not any(cand in y for y in taken): taken.append(cand); got = True; break
                if not got and not taken:
                    STOPW = {'i','need','on','regarding','sure','make','can','you','promise','that','the','my','rule','is','firm','but','so','and','when','it','comes','to','in','terms','with','having','where','anything','fails','sorted','out','as','be','sticking','will','i\'ll','i\'m','standing','set','get','gets','just','we\'re','clear','only','looking','at','agree'}
                    words = [w for w in pre if w not in STOPW]
                    if words: taken.append(' '.join(words[-2:]))
            m['heard'] = taken
        e['heard'] = {p for m in e['msgs'] for p in m['heard']}
    held = {t: {p for p, n in collections.Counter(p for e in g for p in e['heard']).items() if n >= min_eps} for t, g in by.items()}
    return by, vocab, held
