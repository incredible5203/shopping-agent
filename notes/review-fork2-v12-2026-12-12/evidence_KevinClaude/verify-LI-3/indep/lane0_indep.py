# Independent re-derivation of LI-3's lane[0] comparison (train vs sasu_v8, races 50/51), with own parsing:
# - questions: own regex over the agent's message text; props split on commas/or/and
# - reply class: generic if the normalised reply text occurs in >= 5 tasks of the race; requirement = non-generic reply
#   that names a property (word-boundary match) from the task's question vocabulary
# - point: (item words, property) heard in >= K runs (variants: any agent; other agents only)
# - item: the item phrase of the question; a run's item = distinct content-word set; matched to points by shared word
# - task shape: several-item if the commonest placed order has > 1 line (else one-item); tasks with no placed order: by
#   whether questions name >1 distinct item phrase across the field
import pickle, re, sys, collections, math
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/cache'
Q = re.compile(r"\b(?:what|which)\s+(.+?)\s+(?:would you like|would you prefer|do you want|do you need|do you prefer|should (?:it|they|the \w+) (?:be|have)|are you (?:after|looking for))"
               r"(?:\s+(?:for|on|with|in)\s+(?:the |your |each |these |those |a |an )?([^?.,;]+?))?\s*(?:[?.,;]|$)", re.I)
STOPW = {'the','a','an','and','or','of','for','your','my','set','sets','pair','pairs','item','items','one','each','these','those',
         'new','some','women','woman','men','man','kids','kid','girls','boys','unisex','adult','baby','size','other','product','products'}
def norm(s): return ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', s.lower()).split())
def iwords(s):
    out = set()
    for w in re.findall(r'[a-z]+', (s or '').lower()):
        if len(w) < 3 or w in STOPW: continue
        if w.endswith('ies') and len(w) > 5: w = w[:-3] + 'y'
        elif w.endswith('s') and not w.endswith('ss') and len(w) > 4: w = w[:-1]
        out.add(w)
    return frozenset(out)
def questions(msg):
    out = []
    for m in Q.finditer(msg or ''):
        props = [norm(p) for p in re.split(r',\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+', m.group(1))]
        props = [p for p in props if p and len(p) < 40]
        if props: out.append((props, iwords(m.group(2) or '')))
    return out
def sign_p(a, b):
    n = a + b
    if n == 0: return 1.0
    k = min(a, b); return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
AG = ('train', 'sasu_v8')
for race in ('r50', 'r51'):
    runs = pickle.load(open(f'{CACHE}/{race}.pkl', 'rb'))
    if race == 'r51':
        runs = [r for r in runs if not (r['agent'] == 'train' and r['validator'].startswith('5E2L'))]
    spread = collections.defaultdict(set)
    for r in runs:
        for _, rep in r['pairs']:
            spread[' '.join(rep.lower().split())].add(r['task'])
    bytask = collections.defaultdict(list)
    for r in runs: bytask[r['task']].append(r)
    res = collections.defaultdict(collections.Counter)
    tasks_cmp = collections.defaultdict(collections.Counter)
    for t, g in bytask.items():
        vocab = sorted({p for r in g for m, _ in r['pairs'] for ps, _ in questions(m) for p in ps if len(p) > 2}, key=len, reverse=True)
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        several = sizes.most_common(1)[0][0] > 1 if sizes else False
        # heard (item words, prop) per run
        heard = {}
        for idx, r in enumerate(g):
            hs = set()
            for m, rep in r['pairs']:
                if len(spread[' '.join(rep.lower().split())]) >= 5: continue
                low = rep.lower(); qs = questions(m)
                items = {iw for _, iw in qs}
                for p in vocab:
                    if re.search(r'\b' + re.escape(p) + r'\b', low):
                        if len(items) == 1: hs.add((next(iter(items)), p))
                        else: hs.add((frozenset(), p))
            heard[idx] = hs
        def points(exclude_agents):
            c = collections.Counter()
            for idx, r in enumerate(g):
                if r['agent'] in exclude_agents: continue
                for h in heard[idx]: c[h] += 1
            # merge by property; keep item-word sets with count >= 2 (counted per (iw,p)); also property-level count
            prop_runs = collections.Counter()
            for idx, r in enumerate(g):
                if r['agent'] in exclude_agents: continue
                for p in {p for _, p in heard[idx]}: prop_runs[p] += 1
            return {h for h, n in c.items() if n >= 2}, {p for p, n in prop_runs.items() if n >= 2}
        for variant, excl in (('field', ()), ('others-only', AG)):
            pts, ptprops = points(excl)
            per_agent_hits = collections.defaultdict(list)
            for r in g:
                if r['agent'] not in AG: continue
                lane = collections.OrderedDict()
                for m, _ in r['pairs']:
                    for props, iw in questions(m):
                        key = iw if several else 'ITEM'
                        lane.setdefault(key, [])
                        for p in props:
                            if p not in lane[key]: lane[key].append(p)
                for key, seq in lane.items():
                    if not seq: continue
                    p0 = seq[0]
                    if several:
                        strict = any(p == p0 and (not piw or (piw & key)) for piw, p in pts)
                    else:
                        strict = p0 in ptprops
                    loose = p0 in ptprops
                    shape = 'several' if several else 'one'
                    res[(variant, shape, r['agent'])]['n'] += 1
                    res[(variant, shape, r['agent'])]['strict'] += strict
                    res[(variant, shape, r['agent'])]['loose'] += loose
                    per_agent_hits[r['agent']].append(strict)
            if per_agent_hits['train'] and per_agent_hits['sasu_v8']:
                a = sum(per_agent_hits['train']) / len(per_agent_hits['train']); b = sum(per_agent_hits['sasu_v8']) / len(per_agent_hits['sasu_v8'])
                tasks_cmp[(variant, 'several' if several else 'one')]['train' if a > b else 'sasu' if b > a else 'eq'] += 1
    print('==', race)
    for k in sorted(res):
        s = res[k]
        print(f"  {k[0]:12s} {k[1]:8s} {k[2]:8s} items {s['n']:4d}  lane0 point (item-matched) {s['strict']/s['n']:6.1%}  (property-level) {s['loose']/s['n']:6.1%}")
    for k in sorted(tasks_cmp):
        s = tasks_cmp[k]
        print(f"  tasks {k[0]:12s} {k[1]:8s} train more {s['train']}, sasu more {s['sasu']}, equal {s['eq']}; sign p={sign_p(s['train'], s['sasu']):.2f}")
