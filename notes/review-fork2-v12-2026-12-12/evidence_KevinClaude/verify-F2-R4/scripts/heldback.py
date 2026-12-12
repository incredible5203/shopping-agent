# Independent held-back (task, item, property) extraction and the R4 / generic prior evaluation.
import pickle, collections, re, sys, json
D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/'
sys.path.insert(0, D + 'scripts')
from task_items import norm
SPREAD = 5
MIN_RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 2
GENERIC_HINT = re.compile(r"\b(any|whatever|pick|choose|not fussed|never given|not something i care|one at a time|first|"
                          r"single|simpler|again|lost|fog|whiteout|plain|jargon|everyday)\b", re.I)

def nk(s):
    return re.sub(r'\s+', ' ', s.replace('_', ' ').replace('-', ' ').strip().lower())

def load(race):
    d = pickle.load(open(D + f'runs{race}.pkl', 'rb'))
    pr = pickle.load(open(D + f'props{race}.pkl', 'rb'))
    items = pickle.load(open(D + 'task_items.pkl', 'rb'))[race]
    return d['runs'], d['pidcat'], pr['pidprops'], pr['taskpids'], items

def statements(race):
    runs, pidcat, pidprops, taskpids, items = load(race)
    catnorms = sorted({norm(c) for m in pidcat.values() for c in m.values()}, key=len, reverse=True)
    spread = collections.defaultdict(set)
    for r in runs:
        for _, a in r['pairs']:
            spread[' '.join(a.lower().split())].add(r['task'])
    vocab = {}
    for t, pids in taskpids.items():
        fam = items[t]['family'] if t in items else None
        ks = set()
        for p in pids:
            for f in pidprops:
                ks |= pidprops[f].get(p, set())
        vocab[t] = sorted({k for k in ks if 2 < len(k) < 40}, key=len, reverse=True)
    out = collections.defaultdict(lambda: collections.defaultdict(lambda: {'runs': set(), 'phrases': collections.Counter()}))
    for r in runs:
        t = r['task']
        for q, a in r['pairs']:
            key = ' '.join(a.lower().split())
            if not key or len(spread[key]) >= SPREAD:
                continue
            low = norm(a)
            prop, phrase = None, None
            for m in re.finditer(r'\bof the ', low):
                before, after = low[:m.start()].rstrip(), low[m.end():]
                cand = [k for k in vocab.get(t, []) if before.endswith(' ' + norm(k)) or before == norm(k)]
                cat = [c for c in catnorms if after.startswith(c)]
                if cand:
                    prop = max(cand, key=len)
                    phrase = cat[0] if cat else ' '.join(after.split()[:4])
                    break
            if prop is None:
                hits = [k for k in vocab.get(t, []) if re.search(r'\b' + re.escape(norm(k)) + r'\b', low)]
                if hits:
                    prop = max(hits, key=len)
            if prop is None:
                continue
            if phrase is None:
                ql = norm(q)
                qm = re.search(r'\b(?:for|on|about|regarding) (?:the|your|each|these|those) ([a-z0-9 /]+?)(?: would| do| should| is| are|$|,| or [a-z]+ would)', ql)
                if qm:
                    sub = qm.group(1)
                    cat = [c for c in catnorms if c == sub or sub.startswith(c)]
                    phrase = ('q:' + (cat[0] if cat else sub))
            out[t][prop]['runs'].add(r['episode'])
            if phrase:
                out[t][prop]['phrases'][phrase] += 1
    return out, items, pidcat, pidprops, taskpids

def pairs(race):
    st, items, pidcat, pidprops, taskpids = statements(race)
    res = []  # (task, item key, property, shape)
    for t, props in st.items():
        it = items.get(t)
        cats = it['cats'] if it else set()
        for p, v in props.items():
            if len(v['runs']) < MIN_RUNS:
                continue
            ofthe = collections.Counter({k: n for k, n in v['phrases'].items() if not k.startswith('q:')})
            qsub = collections.Counter({k[2:]: n for k, n in v['phrases'].items() if k.startswith('q:')})
            if len(cats) == 1 and (it and it['shape'] == 'one'):
                item = next(iter(cats))
            elif ofthe or qsub:
                ph = (ofthe or qsub).most_common(1)[0][0]
                item = ph if ph in cats else next((c for c in cats if set(c.split()) & set(ph.split())), 'phrase:' + ph)
            else:
                item = 'unassigned'
            res.append((t, item, p, it['shape'] if it else '?'))
    return res, items, pidcat, pidprops, taskpids

if __name__ == '__main__':
    P = {}
    for race in (49, 50, 51):
        P[race] = pairs(race)
        res = P[race][0]
        print(f'race {race}: held-back (task,item,property) pairs {len(res)} in {len({t for t, *_ in res})} tasks; '
              f'unassigned {sum(i == "unassigned" for _, i, _, _ in res)}; phrase-only {sum(i.startswith("phrase:") for _, i, _, _ in res)}; '
              f'top props {collections.Counter(p for _, _, p, _ in res).most_common(8)}')
    cat_prior = collections.defaultdict(collections.Counter)
    glob_prior = collections.Counter()
    cat_tasks = collections.defaultdict(set)
    for race in (49, 50):
        for t, item, p, _ in P[race][0]:
            if item == 'unassigned': continue
            cat_prior[item][p] += 1
            glob_prior[p] += 1
            cat_tasks[item].add(t)
    print('49-50 global prior top 12', glob_prior.most_common(12))
    ntask = collections.Counter(len(s) for s in cat_tasks.values())
    print('49-50 per-category prior: categories', len(cat_prior), '; tasks contributing per category', sorted(ntask.items()))
    print('   categories whose entries come from 1 task:', sum(len(s) == 1 for s in cat_tasks.values()),
          '; from <=3 tasks:', sum(len(s) <= 3 for s in cat_tasks.values()))
    res51 = [x for x in P[51][0] if x[1] != 'unassigned']
    n = len(res51)
    cov = sum(item in cat_prior for _, item, _, _ in res51)
    print(f'race 51 assigned held-back pairs {n}; with a 49-50 category prior {cov}')
    for k in (1, 2, 3):
        top = [q for q, _ in glob_prior.most_common(k)]
        h = sum(p in top for _, _, p, _ in res51)
        print(f'   global prior unrestricted top-{k} {top}: {h}/{n} = {h / max(n, 1):.1%}')
    # restricted to the item's candidate properties (keys of that category's products seen in the task)
    _, items51, pidcat51, pidprops51, taskpids51 = P[51]
    for k in (1, 3):
        hp = hr = m = 0.0
        for t, item, p, _ in res51:
            fam = items51[t]['family']
            cands = set()
            for pid in taskpids51.get(t, ()):
                if norm(pidcat51.get(fam, {}).get(pid, '')) == item:
                    cands |= pidprops51.get(fam, {}).get(pid, set())
            cands = {c for c in cands if c not in ('options',)}
            if p not in cands or len(cands) < 2:
                continue
            m += 1
            score = {c: glob_prior.get(c, 0) for c in cands}
            sp = score[p]
            higher = sum(1 for c in cands if score[c] > sp)
            ties = sum(1 for c in cands if score[c] == sp)  # includes p
            # expected top-k credit with random tie-break
            slots = max(0, k - higher)
            hp += min(1.0, slots / ties) if slots > 0 else 0.0
            hr += min(1.0, k / len(cands))
        print(f'   restricted to item candidates, top-{k}: prior {hp:.1f}/{m:.0f} = {hp / max(m, 1):.1%}; random {hr:.1f}/{m:.0f} = {hr / max(m, 1):.1%}')
    pickle.dump({r: P[r][0] for r in P}, open(D + f'heldpairs_min{MIN_RUNS}.pkl', 'wb'))
