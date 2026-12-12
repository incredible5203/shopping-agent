# Independent check of LI-3's one-item "points named per run" (races 50/51), own parser and point definition
# (property heard in >= 2 runs of the field, non-generic reply naming a vocabulary property).
import pickle, re, collections, math, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-3/indep')
from lane0_lib import questions, sign_p, CACHE
for race in ('r50', 'r51'):
    runs = pickle.load(open(f'{CACHE}/{race}.pkl', 'rb'))
    runs = [r for r in runs if not (race == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'))]
    spread = collections.defaultdict(set)
    for r in runs:
        for _, rep in r['pairs']:
            spread[' '.join(rep.lower().split())].add(r['task'])
    bytask = collections.defaultdict(list)
    for r in runs: bytask[r['task']].append(r)
    named = collections.defaultdict(list); first_rank = collections.defaultdict(collections.Counter)
    cmp_ = collections.Counter(); sums = collections.Counter(); nmsg = collections.defaultdict(list); nprops = collections.defaultdict(list)
    for t, g in bytask.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        several = sizes.most_common(1)[0][0] > 1 if sizes else False
        if several: continue
        vocab = sorted({p for r in g for m, _ in r['pairs'] for ps, _ in questions(m) for p in ps if len(p) > 2}, key=len, reverse=True)
        cnt = collections.Counter()
        for r in g:
            hs = set()
            for m, rep in r['pairs']:
                if len(spread[' '.join(rep.lower().split())]) >= 5: continue
                for p in vocab:
                    if re.search(r'\b' + re.escape(p) + r'\b', rep.lower()): hs.add(p)
            for p in hs: cnt[p] += 1
        pts = {p for p, n in cnt.items() if n >= 2}
        per = collections.defaultdict(list)
        for r in g:
            if r['agent'] not in ('train', 'sasu_v8'): continue
            seq = []
            for m, _ in r['pairs']:
                for props, _ in questions(m):
                    for p in props:
                        if p not in seq: seq.append(p)
            k = sum(1 for p in pts if p in seq)
            named[r['agent']].append(k); per[r['agent']].append(k)
            nmsg[r['agent']].append(len(r['pairs'])); nprops[r['agent']].append(len(seq))
        if pts and per['train'] and per['sasu_v8']:
            a = sum(per['train']) / len(per['train']); b = sum(per['sasu_v8']) / len(per['sasu_v8'])
            cmp_['train' if a > b else 'sasu' if b > a else 'eq'] += 1
            sums['train'] += a; sums['sasu'] += b
    print('==', race)
    for ag in ('train', 'sasu_v8'):
        print(f"  {ag:8s} one-item runs {len(named[ag]):3d}  points named per run {sum(named[ag])/len(named[ag]):.2f}  messages per run {sum(nmsg[ag])/len(nmsg[ag]):.2f}  distinct props asked per run {sum(nprops[ag])/len(nprops[ag]):.2f}")
    print(f"  tasks with a point: train more {cmp_['train']}, sasu more {cmp_['sasu']}, equal {cmp_['eq']}; sign p={sign_p(cmp_['train'], cmp_['sasu']):.2f}; sums {sums['train']:.1f} vs {sums['sasu']:.1f}")
