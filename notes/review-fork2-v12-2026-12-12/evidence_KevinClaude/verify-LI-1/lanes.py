# Independent recomputation: first property asked per item, pairs of runs on the same task.
# Parses the agents' own question template (ask_text/question, identical code in v0/v8/v12 and the source).
import pickle, re, collections, itertools, random, sys, json
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-1/data'
TPL = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example .*)?\?\s*$', re.S)
CART_KEYS = ('basket_lines', 'selection', 'trolley_lines', 'your_bag')
IDRE = re.compile(r'p-[0-9a-f]{12}')
STOPW = {'the', 'a', 'an', 'of', 'for', 'and', 'or', 'with', 'set', 'pair', 'pack', 'new'}

def norm_label(s):
    s = re.sub(r'[^a-z0-9 ]+', ' ', s.lower())
    ws = [w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w for w in s.split()]
    ws = ['color' if w == 'colour' else w for w in ws]
    return ' '.join(ws)

def item_words(s):
    ws = set()
    for w in re.findall(r'[a-z]+', s.lower()):
        if len(w) < 3 or w in STOPW:
            continue
        if w.endswith('ies') and len(w) > 5: w = w[:-3] + 'y'
        elif w.endswith('es') and len(w) > 5 and w[-3] in 'sxz': w = w[:-2]
        elif w.endswith('s') and len(w) > 3 and not w.endswith('ss'): w = w[:-1]
        ws.add(w)
    return frozenset(ws)

def split_labels(body):
    if ' or ' in body:
        head, last = body.rsplit(' or ', 1)
        parts = [p.strip() for p in head.split(', ')] + [last.strip()]
    else:
        parts = [body.strip()]
    return [p for p in parts if p]

def run_questions(r):
    out = []
    k = 0
    for st in r['steps']:
        m = st[4]
        if not m:
            continue
        hit = TPL.match(m.strip())
        if hit:
            out.append((k, st[0], [norm_label(x) for x in split_labels(hit.group(1))], hit.group(2).strip().lower()))
        k += 1
    return out

def cart_of(r):
    last = None
    added = []
    for st in r['steps']:
        obs = st[3]
        o = obs.get('observation') if isinstance(obs, dict) and isinstance(obs.get('observation'), dict) else obs
        if isinstance(o, dict) and any(k in o for k in CART_KEYS):
            last = set(IDRE.findall(json.dumps({k: o.get(k) for k in CART_KEYS})))
        if st[1] in ('addToCart',) and isinstance(st[2], dict):
            added += IDRE.findall(json.dumps(st[2]))
    if last is None and added:
        last = set(added)
    return last or set()

def shapes(runs):
    by = collections.defaultdict(list)
    for r in runs:
        if r['term'] == 'placed_order':
            by[r['task']].append(len(cart_of(r)))
    out = {}
    for t, sizes in by.items():
        sizes = [s for s in sizes if s > 0]
        if sizes:
            out[t] = 'several' if collections.Counter(sizes).most_common(1)[0][0] > 1 else 'one'
    return out

def per_item(qs):
    lanes = collections.OrderedDict()
    for k, step, labels, item in qs:
        lanes.setdefault(item, [])
        for l in labels:
            if l not in lanes[item]:
                lanes[item].append(l)
    return lanes

def align(la, lb):
    """Greedy item alignment by item-word Jaccard (exact phrase first)."""
    pairs = []
    A = list(la); B = list(lb)
    used = set()
    for a in A:
        if a in lb and a not in used:
            pairs.append((a, a)); used.add(a)
    rest_a = [a for a in A if a not in {p[0] for p in pairs}]
    cands = []
    for a in rest_a:
        wa = item_words(a)
        for b in B:
            if b in used: continue
            wb = item_words(b)
            if wa and wb and wa & wb:
                cands.append((len(wa & wb) / len(wa | wb), a, b))
    cands.sort(reverse=True)
    done_a = set()
    for j, a, b in cands:
        if a in done_a or b in used: continue
        pairs.append((a, b)); done_a.add(a); used.add(b)
    return pairs
