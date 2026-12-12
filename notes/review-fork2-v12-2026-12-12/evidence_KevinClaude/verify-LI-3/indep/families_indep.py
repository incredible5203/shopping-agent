# Family of the first-asked property per item (own parser); families as in the source PLAN's removed list.
import pickle, re, collections, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-LI-3/indep')
from lane0_lib import questions, CACHE
FAM = [('size/dim/capacity', r'\b(size|sizes|width|depth|height|length|diameter|dimension\w*|capacity|volume|weight|thickness|inch|cm|mm)\b'),
       ('pack/count', r'\b(pack|count|quantity|number of|pieces?)\b'),
       ('material', r'\b(material|fabric|fibre|fiber|metal|wood|leather)\b'),
       ('colour/pattern', r'\b(colou?r|pattern|patterned|print|shade|tone)\b'),
       ('finish', r'\bfinish\b'),
       ('type/style/form/fit', r'\b(type|style|form|fit|shape|cut|design|kind|closure|neckline|collar|heel|toe|silhouette)\b'),
       ('other', r'.')]
def fam(p):
    for n, rx in FAM:
        if re.search(rx, p): return n
for race in ('r50', 'r51'):
    runs = pickle.load(open(f'{CACHE}/{race}.pkl', 'rb'))
    runs = [r for r in runs if not (race == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'))]
    bytask = collections.defaultdict(list)
    for r in runs: bytask[r['task']].append(r)
    tab = collections.defaultdict(collections.Counter)
    for t, g in bytask.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape = 'several' if (sizes and sizes.most_common(1)[0][0] > 1) else 'one'
        for r in g:
            if r['agent'] not in ('train', 'sasu_v8'): continue
            seen = set()
            for m, _ in r['pairs']:
                for props, iw in questions(m):
                    key = iw if shape == 'several' else 'ITEM'
                    if key in seen or not props: continue
                    seen.add(key); tab[(shape, r['agent'])][fam(props[0])] += 1
    print('==', race, '  ' + ' '.join(f'{n[:12]:>12s}' for n, _ in FAM))
    for k in sorted(tab):
        s = tab[k]; n = sum(s.values())
        print(f'  {k[0]:8s} {k[1]:8s} n={n:4d} ' + ' '.join(f'{s[f]/n:12.0%}' for f, _ in FAM))
