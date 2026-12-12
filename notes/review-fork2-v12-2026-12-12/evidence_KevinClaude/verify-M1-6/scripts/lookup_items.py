"""For several-item tasks with lookup-type held-back replies: the referenced listing's category versus the categories
of the task's ordered items (from placed orders' listing categories)."""
import pickle, collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/scripts')
import reqreplies as RQ
import catnaming as CN
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
LOOK = re.compile(r"\b(?:the page (?:of|for)|on the page|the listing (?:for|of|that)|value (?:shown|for)|from the seller|'s shelves|listing it (?:defers|names|points|hands)|chasing its page)", re.I)
REF = re.compile(r"(?:the page (?:of|for) the|the listing for the|value for [A-Z][a-z]+'s|value shown on the page for the)\s+([a-z0-9 &/',-]{2,50}?)\s+(?:from|that|sold|having|with)\b", re.I)
for race in (49, 50, 51):
    eps, by, shape, nitems = RQ.load(race)
    cl = RQ.classify(eps)
    per_task, texts = pickle.load(open(f'{C}/labels{race}.pkl', 'rb'))
    seen = {}
    for e, msg, rep, k in cl:
        if k != 'candidate' or shape[e['task']] != 'several' or not LOOK.search(rep):
            continue
        t = e['task']
        m = REF.search(rep)
        own = re.search(r"\b([a-z][a-z ]{1,30}?) of the ([a-z0-9 &/',-]{2,50}?)\s+(?:stays|must|comes|fails|when|being|than|is|from|that|,)", rep, re.I)
        seen.setdefault(t, set()).add(((own.group(2).lower() if own else None), (m.group(1).lower() if m else None)))
    for t, pairs in seen.items():
        # ordered categories: categories of items in placed orders of this task
        cats = collections.Counter()
        for e in by[t]:
            for p, a in (e.get('areas') or {}).items():
                if a:
                    cats[a.lower()] += 1
        print(race, t, 'items', nitems[t], 'held item / referenced category:', sorted(pairs, key=str)[:3], '| ordered categories:', [c for c, _ in cats.most_common(6)])
