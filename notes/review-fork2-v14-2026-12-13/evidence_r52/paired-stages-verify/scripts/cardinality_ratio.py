"""Test of P1's candidate mechanism (PLAN rule 2: keys with many distinct values demoted).
Cardinality of a key = distinct values among field-observed listings of the category carrying it; also share carrying it.
(1) per (run, held-back property): never asked, by cardinality tertile, train vs sasu;
(2) per question: distinct-value count of the first-listed property, train vs sasu (median)."""
import pickle, collections, re, sys, statistics, math
sys.dont_write_bytecode = True
M, attrs, klist = pickle.load(open('out/r52_model.pkl', 'rb'))
card = collections.defaultdict(set); carry = collections.Counter(); ncat = collections.Counter()
for pid, a in attrs.items():
    c = a.get('__cat')
    if not c: continue
    ncat[c] += 1
    for k, v in a.items():
        if k.startswith('__'): continue
        card[(c, k)].add(v); carry[(c, k)] += 1
def kcard(cat_set, p):
    best = None
    for c in cat_set:
        for (cc, k), vs in card.items():
            if cc == c and (k == p or k.endswith(' ' + p) or p.endswith(' ' + k)):
                n = round(len(vs) / max(carry[(cc, k)], 1), 3)
                if best is None or carry[(cc, k)] > best[1]: best = (n, carry[(cc, k)], ncat[c])
    return best
by_task = collections.defaultdict(list)
for m in M: by_task[m['task']].append(m)
held = {}
for t, g in by_task.items():
    c = collections.Counter(p for m in g for p in {x['prop'] for x in m['msgs'] if x['cls'] == 'requirement'})
    held[t] = {p for p, n in c.items() if n >= 2}
# categories of a task: categories of listings carted by any run of the task
tcats = {t: {attrs.get(i, {}).get('__cat') for m in g for i in m['cart']} - {None} for t, g in by_task.items()}
def asked_has(m, p):
    return any(p == q or p in q for x in m['msgs'] for q in (x['asked'] or []))
rows = []
for t, g in by_task.items():
    for p in held[t]:
        kc = kcard(tcats[t], p)
        for m in g:
            if m['agent'] in ('train', 'sasu_v8'):
                rows.append((m['agent'], m['family'], t, p, kc[0] if kc else None, asked_has(m, p), p in {x['prop'] for x in m['msgs'] if x['cls']=='requirement'}))
cs = sorted(r[4] for r in rows if r[4] is not None)
q1, q2 = cs[len(cs)//3], cs[2*len(cs)//3]
def bin_(n):
    if n is None: return 'no key'
    return f'low(<={q1})' if n <= q1 else (f'mid(<={q2})' if n <= q2 else f'high(>{q2})')
print('held-back (run, property) rows', len(rows), 'distinct-per-carrying-listing ratio tertile cuts', q1, q2)
c = collections.Counter((r[0], bin_(r[4]), r[5]) for r in rows)
h = collections.Counter((r[0], bin_(r[4]), r[6]) for r in rows)
for b in sorted({bin_(r[4]) for r in rows}):
    line = []
    for a in ('train', 'sasu_v8'):
        n = c[(a, b, True)] + c[(a, b, False)]
        line.append(f'{a}: never asked {c[(a,b,False)]}/{n} ({100*c[(a,b,False)]/max(n,1):.0f}%), heard {h[(a,b,True)]}/{n}')
    print(f'  {b:12s}', ' | '.join(line))
print('by world x bin (never asked train vs sasu)')
cw = collections.Counter((r[0], r[1], bin_(r[4]), r[5]) for r in rows)
for f in ('w-0a1d', 'w-8e8a', 'w-b8a5'):
    for b in sorted({bin_(r[4]) for r in rows}):
        tn = cw[('train', f, b, True)] + cw[('train', f, b, False)]; sn = cw[('sasu_v8', f, b, True)] + cw[('sasu_v8', f, b, False)]
        if tn or sn: print(f'  {f} {b:12s} train {cw[("train",f,b,False)]}/{tn}  sasu {cw[("sasu_v8",f,b,False)]}/{sn}')
# first-listed property cardinality per question
fl = collections.defaultdict(list)
for m in M:
    if m['agent'] not in ('train', 'sasu_v8'): continue
    for x in m['msgs']:
        if x['asked']:
            kc = kcard(tcats[m['task']], x['asked'][0])
            if kc: fl[(m['agent'], m['family'])].append(kc[0])
print('first-listed property distinct-value count, median (n)')
for k in sorted(fl): print('  ', k, statistics.median(fl[k]), len(fl[k]), 'mean', round(statistics.mean(fl[k]),1))
# all-listed props
al = collections.defaultdict(list)
for m in M:
    if m['agent'] not in ('train', 'sasu_v8'): continue
    for x in m['msgs']:
        for p in x['asked'] or []:
            kc = kcard(tcats[m['task']], p)
            if kc: al[(m['agent'], m['family'])].append(kc[0])
print('all listed property distinct-value count, median (n)')
for k in sorted(al): print('  ', k, statistics.median(al[k]), len(al[k]), 'mean', round(statistics.mean(al[k]),1))
