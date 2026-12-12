"""Independent requirement-reply finder (no phrase lists, no 'of the' rule):
- skeleton of a reply = its words minus every word of the agent's message it answers;
- a skeleton seen in >= 5 tasks of the race is a template (confused / no preference / pacing / ack, incl. slot templates);
- a reply whose own exact text is in >= 5 tasks is a template;
- the rest are candidate stated requirements (they carry task-specific words: value, item).
Shape of a task: mode of placed order sizes (my own cart parse). Category naming: the reply contains, case-insensitively,
a store category label ('area'-like field) of a listing seen in the same task's runs, singular/plural tolerant."""
import pickle, collections, re, sys, json
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
W = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")

def words(t):
    return W.findall(str(t or '').lower())

def stem(w):
    return w[:-1] if len(w) > 3 and w.endswith('s') else w

def load(race):
    eps = pickle.load(open(f'{C}/eps{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for e in eps:
        by[e['task']].append(e)
    shape, nitems = {}, {}
    for t, g in by.items():
        s = collections.Counter(len(e['order']) for e in g if e['term'] == 'placed_order' and e['order'])
        nitems[t] = s.most_common(1)[0][0] if s else 0
        shape[t] = 'several' if nitems[t] > 1 else 'one'
    return eps, by, shape, nitems

def classify(eps):
    text_tasks = collections.defaultdict(set)
    skel_tasks = collections.defaultdict(set)
    rows = []
    for e in eps:
        for (si, msg, rep, _m) in e['msgs']:
            if not rep:
                continue
            mw = {stem(w) for w in words(msg)}
            sk = ' '.join(w for w in words(rep) if stem(w) not in mw)
            k = ' '.join(words(rep))
            text_tasks[k].add(e['task']); skel_tasks[sk].add(e['task'])
            rows.append((e, msg, rep, k, sk))
    out = []
    for e, msg, rep, k, sk in rows:
        templ = len(text_tasks[k]) >= 5 or len(skel_tasks[sk]) >= 5
        out.append((e, msg, rep, 'template' if templ else 'candidate'))
    return out

def cats_of_task(g):
    labels = set()
    for e in g:
        for p, a in (e.get('allareas') or {}).items():
            if a:
                labels.add(a.strip().lower())
    return labels

def names_category(rep, labels):
    low = ' '.join(words(rep))
    for lab in labels:
        lw = ' '.join(words(lab))
        if not lw:
            continue
        variants = {lw, lw + 's', lw[:-1] if lw.endswith('s') else lw, lw + 'es'}
        for v in variants:
            if re.search(r'\b' + re.escape(v) + r'\b', low):
                return lab
    return None

if __name__ == '__main__':
    for race in (49, 50, 51):
        eps, by, shape, nitems = load(race)
        cl = classify(eps)
        labels = {t: cats_of_task(g) for t, g in by.items()}
        cnt = collections.Counter(); ofthe = collections.Counter(); ex_no = []
        for e, msg, rep, c in cl:
            if c != 'candidate':
                continue
            sh = shape[e['task']]
            hit = names_category(rep, labels[e['task']])
            has_of = bool(re.search(r'\bof the\b', rep, re.I))
            cnt[(sh, bool(hit))] += 1
            ofthe[(sh, has_of)] += 1
            if sh == 'several' and not hit and len(ex_no) < 400:
                ex_no.append((e['task'], msg[:110], rep[:160]))
        print(f'== race {race}')
        for sh in ('several', 'one'):
            n = cnt[(sh, True)] + cnt[(sh, False)]
            print(f'   {sh:8s} candidate requirement replies {n:5d}; naming a store category label of the task {cnt[(sh, True)]:5d} ({cnt[(sh, True)] / max(n, 1):.1%}); containing "of the" {ofthe[(sh, True)]:5d}')
        pickle.dump(ex_no, open(f'{C}/nocat{race}.pkl', 'wb'))
