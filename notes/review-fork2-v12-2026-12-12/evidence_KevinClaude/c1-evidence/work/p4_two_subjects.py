"""Replies to several-item questions by width, number of subjects named and the first subject's position (per race)."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
import subjects as SB

def reply_kind(x, props, flags):
    c = L.cls(x)
    if c == 'requirement':
        said = x['props']
        subj = {p for p, f in zip(props, flags) if f in 'SH'}
        if said & {p for p, f in zip(props, flags) if f == 'S'}:
            # which position answered
            pos = min(i for i, (p, f) in enumerate(zip(props, flags)) if f == 'S' and p in said)
            first_s = min(i for i, f in enumerate(flags) if f == 'S')
            return 'answered first subject' if pos == first_s else 'answered a later subject'
        if said & subj:
            return 'answered (held, item unmatched)'
        return 'requirement, other'
    return c

for race in (49, 50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    cats = SB.task_cats(d)
    tab = collections.defaultdict(collections.Counter)
    for r in d['runs']:
        t = r['task']
        if d['shape'][t] <= 1:
            continue
        for x in r['msgs']:
            q = SB.parse_q(x['m'])
            if not q:
                continue
            props, item = q
            flags = SB.subject_flags(props, item, d['held'][t], cats[t])
            w = len(props)
            ns = flags.count('S'); nh = flags.count('H')
            if w == 1:
                key = 'w1: ' + ('subject' if ns else 'held, item unmatched' if nh else 'no held')
            else:
                if ns >= 2:
                    key = f'w{min(w,4)}+: 2+ subjects' + (' (first listed is a subject)' if flags[0] == 'S' else ' (first listed not a subject)')
                elif ns == 1:
                    key = f'w{min(w,4)}+: 1 subject at ' + ('first' if flags[0] == 'S' else 'later') + ' position'
                elif nh:
                    key = f'w{min(w,4)}+: held only, item unmatched'
                else:
                    key = f'w{min(w,4)}+: no held'
            tab[key][reply_kind(x, props, flags)] += 1
    print(f'== race {race}: several-item questions (subject = held-back property asked of the item the shopper names for it)')
    for key in sorted(tab):
        c = tab[key]; n = sum(c.values())
        print(f'   {key:58s} n={n:5d}  ' + ', '.join(f'{k} {v/n:.0%}' for k, v in c.most_common(6)))
