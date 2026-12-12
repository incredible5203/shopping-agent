# Several-item lane[0] point rate (own parser, item-matched points heard in >= 2 field runs) split by the task's field
# max step count (<= 80: v12's plan routing predicts Sonnet; > 80: Haiku likely, per agent_v12.py:2124-2130 arithmetic).
import pickle, re, collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-3/indep')
from lane0_lib import questions, sign_p, CACHE
for race in ('r50', 'r51'):
    runs = pickle.load(open(f'{CACHE}/{race}.pkl', 'rb'))
    runs = [r for r in runs if not (race == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'))]
    spread = collections.defaultdict(set)
    for r in runs:
        for _, rep in r['pairs']: spread[' '.join(rep.lower().split())].add(r['task'])
    bytask = collections.defaultdict(list)
    for r in runs: bytask[r['task']].append(r)
    res = collections.defaultdict(collections.Counter); tcmp = collections.defaultdict(collections.Counter)
    for t, g in bytask.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        if not (sizes and sizes.most_common(1)[0][0] > 1): continue
        band = '<=80' if max(r['steps'] or 0 for r in g) <= 80 else '>80'
        vocab = sorted({p for r in g for m, _ in r['pairs'] for ps, _ in questions(m) for p in ps if len(p) > 2}, key=len, reverse=True)
        c = collections.Counter()
        for r in g:
            hs = set()
            for m, rep in r['pairs']:
                if len(spread[' '.join(rep.lower().split())]) >= 5: continue
                items = {iw for _, iw in questions(m)}
                for p in vocab:
                    if re.search(r'\b' + re.escape(p) + r'\b', rep.lower()):
                        hs.add((next(iter(items)) if len(items) == 1 else frozenset(), p))
            for h in hs: c[h] += 1
        pts = {h for h, n in c.items() if n >= 2}
        hits = collections.defaultdict(list)
        for r in g:
            if r['agent'] not in ('train', 'sasu_v8'): continue
            seen = set()
            for m, _ in r['pairs']:
                for props, iw in questions(m):
                    if iw in seen or not props: continue
                    seen.add(iw)
                    hit = any(p == props[0] and (not piw or (piw & iw)) for piw, p in pts)
                    res[(band, r['agent'])]['n'] += 1; res[(band, r['agent'])]['hit'] += hit
                    hits[r['agent']].append(hit)
        if hits['train'] and hits['sasu_v8']:
            a = sum(hits['train']) / len(hits['train']); b = sum(hits['sasu_v8']) / len(hits['sasu_v8'])
            tcmp[band]['train' if a > b else 'sasu' if b > a else 'eq'] += 1
    print('==', race)
    for k in sorted(res):
        s = res[k]; print(f"  {k[0]:5s} {k[1]:8s} items {s['n']:4d} lane[0] point {s['hit']/s['n']:6.1%}")
    for k in sorted(tcmp):
        s = tcmp[k]; print(f"  {k:5s} tasks train more {s['train']}, sasu more {s['sasu']}, equal {s['eq']}; p={sign_p(s['train'], s['sasu']):.2f}")
