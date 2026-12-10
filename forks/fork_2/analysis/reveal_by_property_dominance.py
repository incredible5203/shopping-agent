"""Race 48: does the store property a question names change how often the shopper reveals a firm requirement?

For every question in the 22-agent compact set, the property it names is matched to its item's aisle (statistics from
hidden_props.py: coverage and distinct values per key). The reveal rate is reported by the property's coverage rank
and value count (a key whose most common value holds 80% or more of its listings counts as not splitting the shelf, instead of a list of meta keys), per asked key, and within task for the rule "top-4 coverage, stated by at least half the aisle,
at most 12 values" against all other questions.
Usage: python3 -I reveal_by_property.py HIDDEN_PROPS_PY COMPACT_DIR FEEDBACK_DIR [FEEDBACK_DIR ...]
"""
import collections, glob, json, re, statistics as st, sys, runpy
H = runpy.run_path(sys.argv[1], run_name='lib')
facts, aisle_of, task_aisles = H['listings'](sys.argv[3:])
H['JUNK'].clear()
import collections as _c
keys = _c.defaultdict(lambda: _c.defaultdict(_c.Counter)); sizes = _c.Counter()
for ident, pairs in facts.items():
    a = aisle_of.get(ident); sizes[a] += 1
    for k, v in pairs.items():
        if v not in ('none', 'n/a', 'na', ''): keys[a][k][v] += 1
stats = {a: {k: (sum(v.values()) / sizes[a], len(v) if max(v.values()) / sum(v.values()) < 0.8 else 99) for k, v in ks.items()} for a, ks in keys.items()}
stats = {a: s for a, s in stats.items() if sizes[a] >= 15}
FOR = re.compile(r"(?i)\bfor (?:the|your|a|an) ([a-z][a-z' &-]{2,60}?)(?:\?|$)")
rows = []
for path in glob.glob(sys.argv[2] + '/*.json'):
    e = json.load(open(path))
    aisles = [a for a in task_aisles.get(e['task_id'], {}) if a in stats and task_aisles[e['task_id']][a] >= 5]
    for m in e.get('messages') or []:
        q, reply = m['text'].lower(), m['reply']
        if ' | ' in reply or re.match(r'^[a-z_ ]{2,30}: ', reply) or '?' not in q:
            continue
        item = FOR.search(q)
        cand = aisles
        if item:
            words = set(re.findall(r'[a-z]{3,}', item.group(1)))
            scored = sorted(((len(words & set(re.findall(r'[a-z]{3,}', a.lower()))), a) for a in aisles), reverse=True)
            cand = [scored[0][1]] if scored and scored[0][0] else aisles
        head = q.split(' for the ')[0]
        low = ' ' + re.sub(r'[\s_,.;:?]+', ' ', head) + ' '
        asked = []
        for a in cand:
            names = set(re.findall(r'[a-z]{3,}', a.lower()))
            order = sorted(stats[a], key=lambda k: -stats[a][k][0])
            for k in stats[a]:
                if len(k) >= 3 and f' {k} ' in low and not set(k.split()) <= names:
                    asked.append((a, k, order.index(k) + 1))
        if not asked:
            continue
        best = min(r for _, _, r in asked)
        revealed = not (H['NOPREF'].search(reply) or H['NOISE'].search(reply)) and bool(re.search(r"(?i)\b(fixed|firm|only|must|locked|settled|nothing short|nothing less|solely|stand firmly|not shift|require|strictly|remain at|immovable|treat .* as|consider .* locked|set .* to)\b", reply))
        key = min(asked, key=lambda x: x[2])
        rows.append({'task': e['task_id'], 'best_rank': best, 'n_props': len(asked), 'revealed': revealed, 'key': key[1], 'aisle': key[0], 'cov': round(stats[key[0]][key[1]][0], 2), 'values': stats[key[0]][key[1]][1]})
def bucket(r): return '1' if r == 1 else '2' if r == 2 else '3-4' if r <= 4 else '5-8' if r <= 8 else '9+'
c = collections.defaultdict(lambda: [0, 0])
for r in rows: c[bucket(r['best_rank'])][0] += 1; c[bucket(r['best_rank'])][1] += r['revealed']
print('questions with a recognised property:', len(rows))
for b in ('1', '2', '3-4', '5-8', '9+'):
    n, k = c[b]; print(f'  best coverage rank {b:4}: questions {n:5}, reveal rate {k / n if n else 0:.3f}')
by = collections.defaultdict(lambda: ([], []))
for r in rows: by[r['task']][0 if r['best_rank'] <= 4 else 1].append(r['revealed'])
d = [st.mean(a) - st.mean(b) for a, b in by.values() if a and b]
print('within task: reveal rate, top-4 coverage property minus rank 5+:', round(st.mean(d), 3), 'over', len(d), 'tasks')

k = collections.defaultdict(lambda: [0, 0])
for r in rows:
    if r['best_rank'] == 1: k[r['key']][0] += 1; k[r['key']][1] += r['revealed']
print('rank-1 keys asked:', sorted(((n, key, round(v / n, 3)) for key, (n, v) in k.items()), reverse=True)[:12])
g = collections.defaultdict(lambda: [0, 0])
for r in rows: g[r['key']][0] += 1; g[r['key']][1] += r['revealed']
print('most asked keys overall (n, key, reveal rate):', sorted(((n, key, round(v / n, 3)) for key, (n, v) in g.items()), reverse=True)[:20])
v = collections.defaultdict(lambda: [0, 0])
for r in rows:
    b = 'values<=12' if r['values'] <= 12 else 'values 13-30' if r['values'] <= 30 else 'values>30'
    v[b][0] += 1; v[b][1] += r['revealed']
print('by value count:', {b: (n, round(x / n, 3)) for b, (n, x) in v.items()})

def cell(r):
    return ('top-4 coverage' if r['best_rank'] <= 4 else 'rank 5+') + (', <=12 values' if r['values'] <= 12 else ', >12 values')
q = collections.defaultdict(lambda: [0, 0])
for r in rows: q[cell(r)][0] += 1; q[cell(r)][1] += r['revealed']
print('cells (n, reveal rate):', {k: (n, round(x / n, 3)) for k, (n, x) in sorted(q.items())})
def good(r): return r['best_rank'] <= 4 and r['values'] <= 12 and r['cov'] >= 0.5
by = collections.defaultdict(lambda: ([], []))
for r in rows: by[r['task']][0 if good(r) else 1].append(r['revealed'])
d = [st.mean(a) - st.mean(b) for a, b in by.values() if a and b]
print('within task: reveal rate, (top-4 coverage, >=0.5 stated, <=12 values) minus other questions:', round(st.mean(d), 3), 'over', len(d), 'tasks; questions', sum(len(a) for a, b in by.values() if a and b), 'vs', sum(len(b) for a, b in by.values() if a and b))
