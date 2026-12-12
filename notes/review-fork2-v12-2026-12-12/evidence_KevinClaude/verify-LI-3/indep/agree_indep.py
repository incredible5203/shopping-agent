# Within-agent vs cross-agent agreement on lane[0] (first property asked per item), own parser; items matched by
# shared item word (several-item) or the single item (one-item). Race 51 train: Crucible run only (outage run apart).
import pickle, re, collections, itertools, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-3/indep')
from lane0_lib import questions, CACHE
for race in ('r50', 'r51'):
    runs = pickle.load(open(f'{CACHE}/{race}.pkl', 'rb'))
    bytask = collections.defaultdict(list)
    for r in runs: bytask[r['task']].append(r)
    agree = collections.defaultdict(collections.Counter)
    for t, g in bytask.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        several = sizes.most_common(1)[0][0] > 1 if sizes else False
        lanes = {}
        for r in g:
            if r['agent'] not in ('train', 'sasu_v8'): continue
            tag = r['agent'] + ('*' if race == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L') else '')
            lane = collections.OrderedDict()
            for m, _ in r['pairs']:
                for props, iw in questions(m):
                    key = iw if several else frozenset({'ITEM'})
                    if props and key not in lane: lane[key] = props[0]
            lanes[(tag, r['validator'][:8])] = lane
        for a, b in itertools.combinations(sorted(lanes), 2):
            kind = 'same ' + a[0] if a[0] == b[0] else 'cross ' + '/'.join(sorted((a[0], b[0])))
            for ka, pa in lanes[a].items():
                kb = next((k for k in lanes[b] if k & ka), None)
                if kb is None: continue
                agree[('several' if several else 'one', kind)]['n'] += 1
                agree[('several' if several else 'one', kind)]['same'] += pa == lanes[b][kb]
    print('==', race)
    for k in sorted(agree):
        s = agree[k]; print(f"  {k[0]:8s} {k[1]:28s} item pairs {s['n']:4d}  same lane[0] {s['same']/s['n']:6.1%}")
