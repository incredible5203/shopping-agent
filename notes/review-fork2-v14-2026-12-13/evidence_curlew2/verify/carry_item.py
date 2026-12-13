"""carry.py with the item kept: a re-ask counts only when the next question names the same item ('for the X') and an
unstated label of the earlier stack. Usage: python3 -I -B carry_item.py PKL"""
import re, sys, collections
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/cw/verify')
from carry import prep, ordered
FOR = re.compile(r'would you like for (?:the |your )?(.+?)\?', re.I)
def item_of(m):
    x = FOR.search(m)
    return x.group(1).strip().lower() if x else None
runs, by, shape = prep(sys.argv[1])
tab = collections.defaultdict(lambda: [0, 0, 0, 0])
for r in runs:
    ms = [m for m, _ in r['pairs']]
    qs = [ordered(m) for m in ms]
    for i, q in enumerate(qs):
        if len(q) < 2 or i + 1 >= len(qs) or not qs[i + 1]: continue
        cls = r['cls'][i]
        c = 'requirement' if cls == 'requirement' else 'pool' if cls in ('no preference', 'confused') else 'pacing' if cls == 'pacing' else 'other'
        left = [p for p in q if not any(p in h or h in p for h in r['hp'][i])]
        nxt = qs[i + 1]
        same = item_of(ms[i]) is not None and item_of(ms[i]) == item_of(ms[i + 1])
        for sh in (shape[r['task']], 'all'):
            t = tab[(r['agent'], sh, c)]
            t[0] += 1; t[1] += same and any(p in nxt for p in left); t[2] += same and nxt[0] in left; t[3] += (not same) and nxt[0] in left
print('==', sys.argv[1], '(lead_x = next question leads with the same label for a DIFFERENT item)')
for a in ('Curlew2', 'sasu_v8', 'train'):
    for sh in ('one', 'several'):
        row = []
        for c in ('requirement', 'pool'):
            n, any_, lead, lx = tab[(a, sh, c)]
            if n: row.append(f"{c} n={n} same-item any {any_/n:.0%} lead {lead/n:.0%} lead_x {lx/n:.0%}")
        if row: print(f"  {a:8s} {sh:8s} " + ' | '.join(row))
