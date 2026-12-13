"""D3: first-stage of failure per run (own classes): on passable tasks, a failed run lacking a held point that most
passers heard = dialogue stage (never listed / listed only in a stack / asked alone). Per world.
Usage: python3 -I -B d3_stage.py PKL"""
import sys, pickle, collections, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
import vcls
def sign_p(k, n):
    if n == 0: return 1.0
    m = min(k, n - k)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)
runs = [r for r in pickle.load(open(sys.argv[1], 'rb')) if not r.get('missing')]
sp, by, vocab, cnt = vcls.annotate(runs)
def how(r, p):
    forms = [m['q'][0] for m in r['msgs'] if m['q']]
    if any(f == [p] for f in forms): return 'alone'
    return 'stack' if any(p in f for f in forms) else 'never'
stage = {}
for r in runs:
    if r['passed'] or r['agent'] not in ('train', 'sasu_v8', 'Curlew2'): continue
    passers = [x for x in by[r['task']] if x['passed'] and x is not r]
    if not passers: st = 'no run passed'
    else:
        usual = {p for p in r['held'] if sum(p in x['heard'] for x in passers) * 2 > len(passers)}
        lack = usual - r['heard']
        if lack:
            st = 'dialogue:' + sorted({how(r, p) for p in lack}, key=['never', 'stack', 'alone'].index)[0]
        elif r['term'] != 'placed_order': st = 'not placed'
        else: st = 'after dialogue (choice/cart)'
    stage[id(r)] = st
for ag in ('train', 'sasu_v8', 'Curlew2'):
    for vp in ('', '5FRa6j'):
        c = collections.defaultdict(collections.Counter)
        for r in runs:
            if r['agent'] != ag or r['passed'] or (vp and r['validator'] != vp): continue
            c[r['world'][:6]][stage[id(r)]] += 1; c['ALL'][stage[id(r)]] += 1
        print(f'== {ag} {vp or "both"}')
        for w in sorted(c):
            d = sum(v for k, v in c[w].items() if k.startswith('dialogue'))
            print(f'   {w} failed {sum(c[w].values())} dialogue {d} | ' + '; '.join(f'{k} {v}' for k, v in sorted(c[w].items())))
# w-8e8a: runs only train failed (train failed, sasu passed same validator 5FRa6j) and task-level list
print('== w-8e8a tasks where train passed fewer runs than sasu_v8')
for t, g in sorted(by.items()):
    if not g[0]['world'].startswith('w-8e8a'): continue
    a = [r for r in g if r['agent'] == 'train']; b = [r for r in g if r['agent'] == 'sasu_v8']
    pa = sum(r['passed'] for r in a); pb = sum(r['passed'] for r in b)
    if pa < pb:
        print(f'  {t} train {pa}/2 sasu {pb}/2 held={sorted(a[0]["held"])} | train stages: ' + ', '.join(f"{r['validator']}:{stage.get(id(r), 'PASS')}" for r in a))
        for r in a + b:
            print(f"      {r['agent']:8s} {r['validator']} {'P' if r['passed'] else '.'} " + ' ; '.join(('|'.join(m['q'][0]) + '@' + m['q'][1][:14] if m['q'] else 'NP') + '->' + m['cls'] + (':' + m['subj'] if m.get('subj') else '') for m in r['msgs']))
print('== task-paired dialogue-stage failures (train minus sasu_v8), per world, sign test')
for w in ('w-8e8a', 'w-0a1d', 'w-b8a5', ''):
    hi = lo = 0; d = 0
    for t, g in by.items():
        if not g[0]['world'].startswith(w): continue
        f = lambda ag: sum(1 for r in g if r['agent'] == ag and stage.get(id(r), '').startswith('dialogue'))
        x = f('train') - f('sasu_v8'); d += x; hi += x > 0; lo += x < 0
    print(f'   {w or "all"}: {d:+d}; tasks train more {hi}, fewer {lo}, sign p={sign_p(hi, hi+lo):.3f}')
