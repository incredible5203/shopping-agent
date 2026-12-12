"""Known held-back points per several-item task and per item (independent reader):
requirement reply = skeleton-classifier candidate with '<prop> of the <category label>' where the category label is a
store category of the task; property = the longest tail of the words before 'of the' that the agent's own message
contains (else the last word). A point = (property, category) stated to >= 2 runs of the task (the line's rule)."""
import pickle, collections, re, sys, statistics
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/scripts')
import reqreplies as RQ
import catnaming as CN
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
for race in (49, 50, 51):
    eps, by, shape, nitems = RQ.load(race)
    cl = RQ.classify(eps)
    per_task, texts = pickle.load(open(f'{C}/labels{race}.pkl', 'rb'))
    runs_pairs = collections.defaultdict(lambda: collections.defaultdict(set))  # task -> pair -> runs
    runs_props = collections.defaultdict(lambda: collections.defaultdict(set))
    for e, msg, rep, k in cl:
        t = e['task']
        if k != 'candidate' or shape[t] != 'several':
            continue
        low = ' '.join(RQ.words(rep.replace('&', ' and ')))
        mw = ' ' + ' '.join(RQ.words(msg.replace('&', ' and '))) + ' '
        for m in re.finditer(r'\bof the ', low):
            before = low[:m.start()].split()
            after = low[m.end():]
            cat = None
            for lab in per_task.get(t, ()):
                for f in CN.forms(lab):
                    if (after + ' ').startswith(f + ' ') and (cat is None or len(f) > len(cat[1])):
                        cat = (lab, f)
            if not cat or not before:
                continue
            prop = before[-1]
            for n in range(min(4, len(before)), 0, -1):
                cand = ' '.join(before[-n:])
                if ' ' + cand + ' ' in mw:
                    prop = cand
                    break
            runs_pairs[t][(prop, cat[0])].add(e['eid'])
            runs_props[t][prop].add(e['eid'])
            break  # first 'of the <category>' is the subject; later ones are references
    sev = [t for t in by if shape[t] == 'several']
    pts = {t: sum(1 for p, r in runs_pairs[t].items() if len(r) >= 2) for t in sev}
    props = {t: sum(1 for p, r in runs_props[t].items() if len(r) >= 2) for t in sev}
    per_item_pairs = statistics.mean(pts[t] / nitems[t] for t in sev)
    per_item_props = statistics.mean(props[t] / nitems[t] for t in sev)
    dist = collections.Counter(min(v, 4) for v in pts.values())
    print(f'== race {race}: several-item tasks {len(sev)}; known points per task (4=4+) {dict(sorted(dist.items()))}; '
          f'tasks with none {dist[0]}; mean per item: (property, category) pairs {per_item_pairs:.2f}, properties {per_item_props:.2f}; '
          f'pooled points/items {sum(pts.values()) / sum(nitems[t] for t in sev):.2f}')
