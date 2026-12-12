"""Share of several-item candidate requirement replies (skeleton classifier) that name a store category label:
(a) a label seen in the same task's runs; (b) a label seen anywhere in the race. Plural/singular tolerant, and a label
'A and B' also matches its first part 'A' (the shopper sometimes shortens)."""
import pickle, collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/scripts')
import reqreplies as RQ
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'

def forms(label):
    w = ' '.join(RQ.words(label.replace('&', ' and ')))
    out = {w}
    if ' and ' in w:
        out.add(w.split(' and ')[0])
    more = set()
    for f in out:
        more |= {f, f + 's', f + 'es', f[:-1] if f.endswith('s') else f}
    return {f for f in more if len(f) > 2}

def hit(rep, labels):
    low = ' ' + ' '.join(RQ.words(rep.replace('&', ' and '))) + ' '
    best = None
    for lab in labels:
        for f in forms(lab):
            if ' ' + f + ' ' in low and (best is None or len(f) > len(best[1])):
                best = (lab, f)
    return best

summary = {}
for race in (49, 50, 51):
    eps, by, shape, nitems = RQ.load(race)
    cl = RQ.classify(eps)
    per_task, texts = pickle.load(open(f'{C}/labels{race}.pkl', 'rb'))
    allc = set().union(*per_task.values())
    c = collections.Counter(); miss = collections.Counter()
    for e, msg, rep, k in cl:
        if k != 'candidate' or shape[e['task']] != 'several':
            continue
        a = hit(rep, per_task.get(e['task'], ()))
        b = a or hit(rep, allc)
        c['n'] += 1; c['task'] += bool(a); c['race'] += bool(b)
        c['of the'] += bool(re.search(r'\bof the\b', rep, re.I))
        if not b:
            miss[rep[:150]] += 1
    print(f'== race {race}: several-item candidate requirement replies {c["n"]}; contain "of the" {c["of the"]}; '
          f'name a category label of the task {c["task"]} ({c["task"] / c["n"]:.1%}); of the race {c["race"]} ({c["race"] / c["n"]:.1%})')
    for r, n in miss.most_common(6):
        print(f'      unmatched x{n}: {r!r}')
