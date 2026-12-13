"""Verifier's paired first-divergence check (own model). Lenient dialogue = analyst's rule; strict dialogue adds that
L's ordered listing of the same category has a different value on the property than W's ordered listing."""
import pickle, collections, json, re, math, sys
sys.dont_write_bytecode = True
PID = re.compile(r'p-[0-9a-f]{12}')
runs = pickle.load(open('out/r52_all.pkl', 'rb'))
M, attrs, klist = pickle.load(open('out/r52_model.pkl', 'rb'))
seen = {}
for r in runs:
    s = set()
    for st in r['body']['interaction'] or []:
        for c in st.get('calls') or []:
            s |= set(PID.findall(json.dumps(c.get('observation'))))
    seen[(r['agent'], r['validator'], r['task'])] = s
def sp(w, l):
    n = w + l
    if n == 0: return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n)
def asked(m):
    a = set()
    for x in m['msgs']:
        for p in x['asked'] or []: a.add(p)
    return a
def asked_has(m, p):
    return any(p == q or p in q.split() or p in q for q in asked(m))
by_task = collections.defaultdict(list)
for m in M: by_task[m['task']].append(m)
held = {}
for t, g in by_task.items():
    c = collections.Counter(p for m in g for p in {x['prop'] for x in m['msgs'] if x['cls'] == 'requirement'})
    held[t] = {p for p, n in c.items() if n >= 2}
def heard(m): return {x['prop'] for x in m['msgs'] if x['cls'] == 'requirement'}
def val(pid, p):
    a = attrs.get(pid, {})
    for k, v in a.items():
        if k == p or (not k.startswith('__') and (k.endswith(' ' + p) or p.endswith(' ' + k))): return v
    return None
def strict_check(W, L, p):
    res = []
    for wi in W['cart']:
        wv = val(wi, p)
        if wv is None: continue
        cat = attrs.get(wi, {}).get('__cat')
        for li in L['cart']:
            if attrs.get(li, {}).get('__cat') == cat:
                lv = val(li, p)
                res.append('same' if lv == wv else ('differs' if lv is not None else 'L-unknown'))
    if not L['cart']: return 'L-no-order'
    if not res: return 'unknown'
    return 'differs' if 'differs' in res else ('same' if all(x == 'same' for x in res) else 'unknown')
R = {(m['agent'], m['validator'], m['task']): m for m in M}
def stage(W, L):
    t = W['task']; h = held[t]
    lack = sorted((heard(W) & h) - heard(L))
    if lack:
        how = {p: ('never' if not asked_has(L, p) else 'asked') for p in lack}
        strict = {p: strict_check(W, L, p) for p in lack}
        return 'dialogue', how, strict
    if W['term'] == 'placed_order':
        if L['term'] == 'placed_order' and L['cart'] == W['cart']: return 'same order', L['cat'], None
        if not set(W['cart']) <= seen[(L['agent'], L['validator'], L['task'])]: return 'search', None, None
        if L['term'] != 'placed_order': return 'ending', L['term'], None
        return 'choice', None, None
    if L['term'] == 'placed_order': return 'ending', 'ordered where W declined', None
    return 'ending', 'both unplaced', None
rows = []
for kind, (va, vb) in (('shared', ('5FRa6j', '5FRa6j')), ('cross', ('5CAQAg', '5Et5W6'))):
    for t in sorted(by_task):
        a = R.get(('train', va, t)); b = R.get(('sasu_v8', vb, t))
        if not a or not b or a['passed'] == b['passed']: continue
        W, L = (a, b) if a['passed'] else (b, a)
        st, d1, d2 = stage(W, L)
        oa = R[('train', '5CAQAg' if va == '5FRa6j' else '5FRa6j', t)]; ob = R[('sasu_v8', '5Et5W6' if vb == '5FRa6j' else '5FRa6j', t)]
        rows.append(dict(kind=kind, task=t, fam=a['family'], winner=W['agent'], stage=st, how=d1, strict=d2,
                         held=sorted(held[t]), heardW=sorted(heard(W) & held[t]), heardL=sorted(heard(L) & held[t]),
                         Lcat=L['cat'], train_other=oa['passed'], sasu_other=ob['passed'],
                         train_tot=a['passed'] + oa['passed'], sasu_tot=b['passed'] + ob['passed']))
for r in rows:
    print(f"{r['kind']:6s} {r['task']} {r['fam']} win={r['winner'][:5]} {r['stage']:9s} how={r['how']} strict={r['strict']} held={r['held']} W={r['heardW']} L={r['heardL']} Lcat={r['Lcat']} task-tot train {r['train_tot']}/2 sasu {r['sasu_tot']}/2")
def tab(sel, title):
    c = collections.Counter((r['stage'], r['winner'] == 'train') for r in sel)
    print('--', title)
    for s in ('dialogue', 'search', 'choice', 'ending', 'same order'):
        w, l = c[(s, True)], c[(s, False)]
        if w or l: print(f'   {s:10s} won {w:2d} lost {l:2d} net {w-l:+d} p {sp(w,l):.3f}')
    w = sum(v for (s, x), v in c.items() if x); l = sum(v for (s, x), v in c.items() if not x)
    print(f'   total      won {w:2d} lost {l:2d} net {w-l:+d} p {sp(w,l):.3f}')
tab([r for r in rows if r['kind'] == 'shared'], 'shared 5FRa6j')
tab(rows, 'all (shared + cross 5CAQAg/5Et5W6)')
for f in ('w-0a1d', 'w-8e8a', 'w-b8a5'):
    tab([r for r in rows if r['fam'] == f], f'all, {f}')
# strict dialogue
sd = [r for r in rows if r['stage'] == 'dialogue']
print('-- dialogue pairs by strict check (any lacking prop with L value differing from W)')
c = collections.Counter((r['winner'] == 'train', 'differs' if any(v == 'differs' for v in r['strict'].values()) else ('L-no-order' if any(v=='L-no-order' for v in r['strict'].values()) else ('same' if all(v == 'same' for v in r['strict'].values()) else 'unknown'))) for r in sd)
print('  ', dict(c))
# task-level: distinct tasks among w-8e8a dialogue losses
d8 = [r for r in rows if r['stage'] == 'dialogue' and r['fam'] == 'w-8e8a']
print('w-8e8a dialogue rows', len(d8), 'distinct tasks', len({r['task'] for r in d8}), 'train won', sum(r['winner']=='train' for r in d8))
print('   task-level (both validators) train/sasu passes:', sorted({(r['task'], r['train_tot'], r['sasu_tot']) for r in d8}))
json.dump(rows, open('out/paired_rows.json', 'w'), indent=0, default=str)
