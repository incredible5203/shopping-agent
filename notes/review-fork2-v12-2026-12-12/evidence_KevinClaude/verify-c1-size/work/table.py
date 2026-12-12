import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-size/work')
import indep as I

def pos_key(w, flags):
    ns = flags.count('S'); nh = flags.count('H')
    wb = 'w1' if w == 1 else 'w2' if w == 2 else 'w3' if w == 3 else 'w4+'
    if w == 1:
        return wb, ('subject' if ns else 'held, item unmatched' if nh else 'no held')
    if ns >= 2:
        return wb, '2+ subjects'
    if ns == 1:
        return wb, ('subject first' if flags[0] == 'S' else 'subject later')
    return wb, ('held only, unmatched' if nh else 'no held')

def collapse(kind):
    if kind in ('answered first subject',):
        return 'answered'
    if kind in ('pacing', 'pacing (non-generic)'):
        return 'paced'
    if kind == 'confused':
        return 'confused'
    if kind == 'nopref':
        return 'nopref'
    return 'other'

ALL = {}
for race in (49, 50, 51):
    runs, gen, held = I.build(race, None)
    ev = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    shape = ev['shape']
    rows = []
    for r in runs:
        t = r['task']
        if shape.get(t, 0) <= 1:
            continue
        seen_items = []
        for i, (m, rep) in enumerate(r['pairs']):
            q = I.parse_question(m)
            if not q:
                continue
            props, item = q
            flags = I.subject_flags(props, item, held.get(t, []))
            kind = I.reply_kind(rep, gen, props, flags)
            first_about_item = False
            if item and any(f == 'S' for f in flags):
                k = frozenset(item)
                if k not in seen_items:
                    first_about_item = True
            if item:
                k = frozenset(item)
                if k not in seen_items:
                    seen_items.append(k)
            rows.append(dict(race=race, agent=r['agent'], task=t, idx=i, w=len(props), flags=flags,
                             key=pos_key(len(props), flags), kind=kind, c=collapse(kind), first_item=first_about_item,
                             msg=m, reply=rep))
    ALL[race] = rows
    tab = collections.defaultdict(collections.Counter)
    for x in rows:
        tab[x['key']][x['c']] += 1
    print(f'== race {race}: several-item questions by width and subject position (independent parse)')
    for k in sorted(tab):
        c = tab[k]; n = sum(c.values())
        print(f'   {k[0]:4s} {k[1]:22s} n={n:5d}  ' + '  '.join(f'{a} {c[a]/n:.0%}' for a in ('answered', 'paced', 'confused', 'nopref', 'other')))
pickle.dump(ALL, open('rows.pkl', 'wb'))
