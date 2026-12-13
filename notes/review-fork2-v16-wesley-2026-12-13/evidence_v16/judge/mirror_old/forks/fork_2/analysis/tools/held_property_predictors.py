"""Which attribute statistics predict a race task's held-back properties (agent_v2 plan, P3).

Reads the public race feedback (kept outside the repository); nothing downloaded is executed. For every held-back
property (stated to at least two episodes as "<property> of the <item>"), the listings of the item's category seen in
the task's traces give each attribute's coverage (share of listings stating it) and its number of distinct values.
The held-back property is ranked among its category's attributes by both, and, for sasu_v8, split by whether it was
asked.

Usage: python3 -I held_property_predictors.py RAW_DIR
"""
import glob, gzip, json, re, sys, collections, statistics as S
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import race_process_probe as P
import race_order_probe as O
RAW = sys.argv[1]
def key(k):
    k = re.sub(r'[_]+', ' ', k).strip().lower()
    return re.sub(r'^fa ', '', k)
def records(o, cat=None):
    out = []
    if isinstance(o, dict):
        c = o.get('area') or o.get('category') or cat
        pid = o.get('catalog_pid') or o.get('id')
        attrs = o.get('facts') if isinstance(o.get('facts'), dict) else o.get('properties_table') if isinstance(o.get('properties_table'), dict) else None
        if isinstance(pid, str) and pid.startswith('p-') and attrs:
            out.append((pid, str(c or '').lower(), {key(k): str(v).lower() for k, v in attrs.items() if v not in (None, '')}))
        for v in o.values():
            out += records(v, c)
    elif isinstance(o, list):
        for v in o: out += records(v, cat)
    elif isinstance(o, str) and 'features_map:' in o:
        pid = re.search(r'pid_ref: (p-[0-9a-f]{12})', o)
        kind = re.search(r'kind: ([^|]+)', o)
        fm = o.split('features_map:', 1)[1].split('|')[0]
        attrs = {}
        for part in fm.split(';'):
            if '=' in part:
                k, v = part.split('=', 1); attrs[key(k)] = v.strip().lower()
        if pid: out.append((pid.group(1), (kind.group(1).strip().lower() if kind else ''), attrs))
    return out
eps = O.load(RAW)
lst = collections.defaultdict(dict)   # task -> pid -> (cat, attrs)
for f in glob.glob(RAW + '/feedback/*/*.json.gz'):
    b = json.load(gzip.open(f))['body']
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            for pid, cat, attrs in records(c.get('observation')):
                old = lst[b['task_id']].get(pid)
                if not old or len(attrs) > len(old[1]): lst[b['task_id']][pid] = (cat, attrs)
by = collections.defaultdict(list)
for e in eps: by[e['task']].append(e)
vocab = {t: sorted({p for e in g for m, _ in e['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
def names(text, t):
    low = text.lower(); out = set(); taken = []
    for p in vocab[t]:
        if re.search(r'\b' + re.escape(p) + r'\b', low) and not any(p in q for q in taken): out.add(p); taken.append(p)
    return out
held_items = collections.defaultdict(collections.Counter)  # task -> (prop, item phrase)
for e in eps:
    for m, r in e['pairs']:
        if O.reply_kind(r) != 'requirement': continue
        for p in names(r, e['task']):
            mm = re.search(re.escape(p) + r" of (?:the|my) ([a-z&' -]+?)(?: to | stays| must| comes| with| being| landing| fails| matching| as |,|\.|$)", r.lower())
            held_items[e['task']][(p, mm.group(1).strip() if mm else '')] += 1
res = collections.defaultdict(list); found = 0; missing = 0
for t, c in held_items.items():
    for (p, item), n in c.items():
        if n < 2 or not item: continue
        words = set(re.findall(r'[a-z]+', item))
        cats = collections.Counter(cat for cat, a in lst[t].values() if cat and (set(re.findall(r'[a-z]+', cat)) & words))
        if not cats: missing += 1; continue
        cat = cats.most_common(1)[0][0]
        group = [a for cc, a in lst[t].values() if cc == cat]
        if len(group) < 3: missing += 1; continue
        keys = collections.Counter(k for a in group for k in a)
        stats = {k: (keys[k] / len(group), len({a[k] for a in group if k in a})) for k in keys if k != 'options'}
        if p not in stats: missing += 1; continue
        found += 1
        by_cover = sorted(stats, key=lambda k: -stats[k][0]); by_vals = sorted(stats, key=lambda k: -stats[k][1])
        res['cover_rank'].append(by_cover.index(p) + 1); res['vals_rank'].append(by_vals.index(p) + 1); res['n_keys'].append(len(stats))
        res['cover'].append(stats[p][0]); res['vals'].append(stats[p][1])
        res['other_cover'] += [v[0] for k, v in stats.items() if k != p]; res['other_vals'] += [v[1] for k, v in stats.items() if k != p]
print(f'held properties matched to a category attribute: {found}; not matched: {missing}')
print(f"coverage: held {S.mean(res['cover']):.0%} vs other {S.mean(res['other_cover']):.0%}; distinct values: held median {S.median(res['vals'])} vs other {S.median(res['other_vals'])}")
print('rank by coverage:', collections.Counter('1-3' if r <= 3 else '4-6' if r <= 6 else '7+' for r in res['cover_rank']), ' keys per category median', S.median(res['n_keys']))
print('rank by distinct values:', collections.Counter('1-3' if r <= 3 else '4-6' if r <= 6 else '7+' for r in res['vals_rank']))
# sasu_v8: for each held property it did or did not ask, its coverage rank in the category
asked_by = collections.defaultdict(set)
for e in eps:
    if e['agent'] == 'sasu_v8' and e['placed']:
        asked_by[e['task']] |= set().union(set(), *[names(m, e['task']) for m, _ in e['pairs']])
cnt = collections.Counter()
for t, c in held_items.items():
    if t not in asked_by: continue
    for (p, item), n in c.items():
        if n < 2 or not item: continue
        words = set(re.findall(r'[a-z]+', item))
        cats = collections.Counter(cat for cat, a in lst[t].values() if cat and (set(re.findall(r'[a-z]+', cat)) & words))
        if not cats: continue
        cat = cats.most_common(1)[0][0]
        group = [a for cc, a in lst[t].values() if cc == cat]
        keys = collections.Counter(k for a in group for k in a)
        stats = {k: keys[k] / len(group) for k in keys if k != 'options'}
        if len(group) < 3 or p not in stats: continue
        r = sorted(stats, key=lambda k: -stats[k]).index(p) + 1
        cnt[('asked' if p in asked_by[t] else 'not asked', 'coverage rank 1-3' if r <= 3 else 'coverage rank 4+')] += 1
print('sasu_v8, held properties by whether it asked them and their coverage rank:', dict(sorted(cnt.items())))
