"""Independent pipeline for verifying finding M1-3 (own reply classes, own question parser, own point table).
Input: the review's cached run lists (pairs/order/placed/task/agent), which spot_check_cache.py matched to the raw
harvest. Nothing from the review's classification or parsing is used."""
import collections, pickle, re

CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/cache'

def load(race):
    return pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))

def key(t):
    return ' '.join(str(t or '').lower().split())

PACING = re.compile(
    r"(?:one|single|lone|first|solitary) (?:question|query|enquiry|thing|matter|subject|item|topic)|"
    r"questions? (?:singly|separately|in turn|one at a time|in sequence|in single file|served separately|one by one)|"
    r"\bsingly\b|one at a time|one by one|separately|in turns|one subject|\bstack|\bpace\b|pace it|split that|"
    r"(?:just|only) the first|the first (?:one|of those|matter|question|thing)|before the next|then wait|queue|"
    r"one in each|each question|a lone|single file|three questions|two questions|several questions|many questions|"
    r"pile of questions|one per|one go|bit at a time|piece at a time|in order|next one to me after|answer the first|"
    r"give me the first|apiece|ask the first|most pressing|\bin turn\b|ask me the first|take it in single|"
    r"one matter|single matter|on its own|separately", re.I)
CONFUSED = re.compile(
    r"\blost\b|confus|follow|baffl|puzzl|\bfog|repeat|simpler|plainer|plain language|plain version|plain words|in plain|clearer|"
    r"what exactly are you asking|easier way to put|struggling|stuck on|simplify|simple language|\bsimply\b|"
    r"what did that mean|long words|fancy terms|too clever|"
    r"another way|didn't catch|did not catch|didn't register|did not register|what do you mean|what did you mean|"
    r"\bmeant\b|getting at|driving at|sense of|double dutch|greek|translator|tangled|jumble|scrambled|whizzed|sailed|"
    r"blew right by|come again|pardon|once more|another go|another crack|break it down|went over my head|"
    r"in one ear|not with you|say (?:it|that) again|try (?:me )?again|try that again|have another go|sink in|"
    r"no idea what|couldn't work out|could not work out|what was that|what was it you|catch your meaning|"
    r"slipped through|garbled|mist on|everyday|more simply|clear it up|port from starboard|at sea|went by|"
    r"in simpler|explain|rephrase|send it differently|put it again|word it|words slid|turned around|stalled|"
    r"half-listening|squinting|lorry|tired traveller|can't pick the line|no address", re.I)
NOPREF = re.compile(
    r"no preference|not fussed|don't mind|do not mind|doesn't matter|does not matter|any (?:option|of them|colou?r|"
    r"will|old|choice|one|way)|whatever|whichever|\bpick\b|\bchoose\b|up to you|leave (?:that|it) (?:open|to)|"
    r"open on|easygoing|no lean|nothing in mind|all the same|no favou?rite|not picky|happy with|take it or leave it|"
    r"no say|never given it|content with|equally|no opinion|rule in or out|own judgement|you decide|free hit|"
    r"not a bother|indifferent|neither here nor there|catch to picking|haven't a (?:clue|preference|view)|"
    r"no view|no stake|nothing to favour|any answer will do|serve me equally|care about that|open to anything|"
    r"no particular|no strong|not bothered|won't be picky|leave it open|leave that open|i'm open|i am open|"
    r"no fancy|any of them|anything goes|nothing springs|go with what|go with whatever|your call|your choice|"
    r"in your hands|never bothered|relaxed about|sits well|will do me|not something i care|open season|"
    r"never thought about|flat as|no difference|don't care|do not care|nothing i'd|why would i mind|can't say i mind|"
    r"nowt in my head|zero opinion|more opinions|haven't really thought|no bother|go with anything|\bowt\b|"
    r"trusts the driver|plain tastes|i'm not fussy|not fussy", re.I)
ACK = re.compile(r"\b(?:thanks|cheers|ta very much|understood|noted|logged|pencilled|jotted|taken on board|good to know|"
    r"message received|hum along|tucked away|in the bag|got it|lovely stuff)\b", re.I)

def generic_class(text):
    t = str(text)
    if PACING.search(t):
        return 'pacing'
    if NOPREF.search(t) and not CONFUSED.search(t):
        return 'nopref'
    if CONFUSED.search(t):
        return 'confused'
    if NOPREF.search(t):
        return 'nopref'
    if ACK.search(t):
        return 'ack'
    return 'generic-other'

def spread(runs):
    tasks = collections.defaultdict(set)
    for r in runs:
        for _, rep in r['pairs']:
            if rep:
                tasks[key(rep)].add(r['task'])
    return {k: len(v) for k, v in tasks.items()}

def shapes(runs):
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    out = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        out[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    return out, by

# ---- question parser (own) ----
VERB = (r"(?:would you like|would you prefer|do you want|do you prefer|do you need|should (?:it|they|the [^?,]+?|your [^?,]+?|these|those|each [^?,]+?) (?:have|be|use|feature|come with|offer)|"
        r"are you (?:after|looking for|hoping for)|do you have in mind|did you have in mind|works? (?:best )?for you|suits? you|"
        r"is your preference|are your preferences|matters? (?:most )?to you|do you require|are you thinking of|would suit you|would work)")
Q1 = re.compile(r"\b(?:what|which)\s+(?:kind of |type of |sort of )?(.+?)\s+" + VERB + r"(.*?)\?", re.I)
ITEM_TAIL = re.compile(r"^\s*(?:for|on|with|in)\s+(?:the |your |each |these |those |this |that |a |an )?(.+?)\s*$", re.I)
ITEM_SHOULD = re.compile(r"should\s+(?:the |your |each |these |those )?(.+?)\s+(?:have|be|use|feature|come with|offer)$", re.I)
LEAD = re.compile(r"^\s*(?:and |also |now |next |then |)(?:for|regarding|about|on|as for|with) (?:the |your |each |these |those |this |that )?([^,?]{2,70}),", re.I)
SPLIT = re.compile(r",\s*(?:or|and)\s+|,\s*|\s+or\s+|\s+and\s+|\s*/\s*")
STOPW = {'the', 'a', 'an', 'your', 'any', 'kind', 'of', 'type', 'sort', 'specific', 'particular', 'preferred', 'exact'}

def nprop(p):
    p = re.sub(r"[^a-z0-9 ]+", ' ', p.lower())
    w = p.split()
    while w and w[0] in ('the', 'a', 'an', 'your', 'any', 'specific', 'particular', 'preferred', 'exact'):
        w = w[1:]
    return ' '.join(w)

def words(text):
    return {w.rstrip('s') for w in re.findall(r"[a-z0-9]+", str(text).lower()) if len(w) > 2 and w not in STOPW}

def parse(message):
    """list of (prop, item_words) in listed order over all question clauses of the message."""
    out = []
    text = str(message or '')
    for sent in re.split(r'(?<=\?)\s+', text):
        if '?' not in sent:
            continue
        m = Q1.search(sent)
        if not m:
            continue
        head, tail = m.group(1), m.group(2)
        verb_txt = m.group(0)
        item = ''
        mt = ITEM_TAIL.match(tail or '')
        if mt:
            item = mt.group(1)
        if not item:
            ms = re.search(r"should\s+(?:the |your |each |these |those )?(.+?)\s+(?:have|be|use|feature|come with|offer)", verb_txt, re.I)
            if ms and ms.group(1).lower() not in ('it', 'they'):
                item = ms.group(1)
        if not item:
            ml = LEAD.match(sent.strip())
            if ml:
                item = ml.group(1)
        props = [nprop(p) for p in SPLIT.split(head) if nprop(p)]
        iw = words(item)
        out.extend((p, iw) for p in props)
    return out

OF_THE = re.compile(r"\b([a-z][a-z0-9 /&'-]{1,40}?) of (?:the|your|my) ([a-z0-9][a-z0-9 /&'-]{1,50}?)(?=$|[\s,.;:!?)]|\s+(?:has|is|must|should|comes?|needs?|gets?|stays?|lands?|to|that|when|where|from|reads?|being|are|have|will|can|at|in|as|or|and|so|like)\b)", re.I)

def build(race, threshold=5):
    runs = load(race)
    sp = spread(runs)
    shp, by = shapes(runs)
    # property vocabulary per task: everything the field asked in the task
    vocab = collections.defaultdict(set)
    for r in runs:
        r['asks'] = [parse(m) for m, _ in r['pairs']]
        for a in r['asks']:
            for p, _ in a:
                if 2 < len(p) < 40:
                    vocab[r['task']].add(p)
    for r in runs:
        r['cls'] = []
        for m, rep in r['pairs']:
            k = key(rep)
            if not k:
                r['cls'].append(('none', set(), set()))
                continue
            if sp.get(k, 0) >= threshold:
                r['cls'].append((generic_class(rep), set(), set()))
                continue
            low = k
            pc = set()
            for hit in OF_THE.finditer(low):
                pc.add((nprop(hit.group(1)), hit.group(2).strip()))
            named = {p for p in vocab[r['task']] if re.search(r'\b' + re.escape(p) + r'\b', low)}
            # keep longest non-overlapping names
            keep = set()
            for p in sorted(named, key=len, reverse=True):
                if not any(p in q for q in keep):
                    keep.add(p)
            if pc or keep:
                r['cls'].append(('requirement', keep, pc))
            else:
                g = generic_class(rep)
                r['cls'].append((g + '?' if g != 'generic-other' else 'unclassed', set(), set()))
    return runs, by, shp, sp


# ---- per-task structure (own) ----
def task_table(runs, by, shp, min_runs=2):
    """held properties, item-matched points (property -> category words), pool, pacing count, per task."""
    tasks = {}
    for t, g in by.items():
        held_c = collections.Counter()
        cat_c = collections.Counter()
        cls = collections.Counter()
        for r in g:
            hp, hc = set(), set()
            for kind, props, pcs in r['cls']:
                cls[kind] += 1
                if kind == 'requirement':
                    hp |= props
                    for p, c in pcs:
                        hc.add((p, c))
            held_c.update(hp)
            cat_c.update(hc)
        held = {p for p, n in held_c.items() if n >= min_runs}
        cats = collections.defaultdict(set)
        for (p, c), n in cat_c.items():
            if n < min_runs:
                continue
            # the "of the" property must match a held property (exact or containment)
            hp = [h for h in held if h == p or h in p.split(' of ')[0] or p.endswith(h)]
            for h in hp or ([p] if p in held else []):
                cats[h] |= words(c)
        pool = 'confused' if cls['confused'] >= 3 and cls['confused'] >= cls['nopref'] else 'nopref'
        tasks[t] = {'shape': shp[t], 'held': held, 'cats': dict(cats), 'pool': pool, 'pacing_n': cls['pacing'],
                    'n_runs': len(g)}
    return tasks

def status(task, prop, iw):
    held, cats = task['held'], task['cats']
    match = [h for h in held if prop == h or (len(h) > 3 and (prop.endswith(' ' + h) or prop.startswith(h + ' ')))]
    if not match:
        return 'other', None
    h = max(match, key=len)
    if task['shape'] == 'one':
        return 'point', h
    if h not in cats:
        return 'point?', h
    if not iw:
        return 'noitem', h
    if iw & cats[h]:
        return 'point', h
    if any(iw & cats[q] for q in cats):
        return 'wrong', h
    return 'unmatched', h

def answered(cls_entry, h):
    kind, props, pcs = cls_entry
    if kind != 'requirement':
        return False
    return h in props or any(h == p or p.endswith(h) or h in p for p, _ in pcs)
