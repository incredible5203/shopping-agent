# Property families of the first-asked property per item (lane[0]) and of sasu's second (lane[1]), by agent.
# Families follow the source PLAN prompt's own list ("type or style, form or fit, size, capacity or dimensions,
# material, colour or pattern") that the fork_2 rewrite removed.
import sys, re, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
FAM = [('size/dimension/capacity', r'\b(size|sizes|width|depth|height|length|diameter|dimension\w*|capacity|volume|weight|thickness|inch|cm|mm|count|pack|quantity|number of)\b'),
       ('material', r'\b(material|fabric|fibre|fiber|metal|wood|leather)\b'),
       ('colour/pattern/finish', r'\b(colou?r|pattern|finish|print|shade|tone)\b'),
       ('type/style/form/fit', r'\b(type|style|form|fit|shape|cut|design|kind|closure|neckline|collar|heel|toe|silhouette)\b'),
       ('audience/age/gender', r'\b(gender|age|audience|wearer|recommended)\b'),
       ('feature/other', r'.')]


def fam(p):
    for name, rx in FAM:
        if re.search(rx, p):
            return name


for name in ('r50', 'r51'):
    runs = core.load(name)
    task, spread = core.prepare(runs)
    print('=' * 20, name)
    tab = collections.defaultdict(collections.Counter)
    pts = collections.defaultdict(collections.Counter)
    for t, info in task.items():
        shape = 'several' if info['several'] else 'one'
        wmap, groups = core.clusters(info)
        for p in info['held']:
            pts[shape][fam(p)] += 1
        for r in info['runs']:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L'):
                continue
            lanes, first = core.per_item(r, wmap)
            for c, seq in lanes.items():
                if seq:
                    tab[(shape, r['agent'], 'lane[0]')][fam(seq[0])] += 1
                if len(seq) > 1:
                    tab[(shape, r['agent'], 'lane[1]')][fam(seq[1])] += 1
    fams = [f for f, _ in FAM]
    print(f'  {"":34s} ' + ' '.join(f'{f[:14]:>14s}' for f in fams))
    for key in sorted(tab):
        s = tab[key]; n = sum(s.values())
        print(f'  {key[0]:8s} {key[1]:8s} {key[2]:8s} n={n:4d} ' + ' '.join(f'{s[f] / n:14.0%}' for f in fams))
    for shape, s in sorted(pts.items()):
        n = sum(s.values())
        print(f'  {shape:8s} held-back points    n={n:4d} ' + ' '.join(f'{s[f] / n:14.0%}' for f in fams))
