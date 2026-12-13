"""Held points a full-budget run never listed while a run of the other agent heard them: the point's spread in the
run's own pre-question key table, and the labels the run listed for that item instead (with their spreads).
Usage: python3 -I -B neverlisted.py PKL A B"""
import sys, collections, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core
from keytable import table, norm, cat_of
runs = pickle.load(open(sys.argv[1], 'rb'))
A, B = sys.argv[2], sys.argv[3]
ctx = core.annotate(runs)
core.annotate_refined(runs, ctx)
budget = {w: collections.Counter(len(r['msgs']) for r in runs if r['world'] == w).most_common(1)[0][0] for w in {r['world'] for r in runs}}
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)

def spread(tab, phrase, label):
    cat = cat_of(tab, phrase)
    if not cat:
        return '?'
    t = tab[cat]
    k = t['keys'].get(norm(label))
    return f"{k[1]}/{k[0]}of{t['read']}" if k else f'-/{t["read"]}'

tally = collections.Counter()
for t, g in sorted(by.items()):
    for p in sorted(g[0]['held2']):
        heard_b = [r for r in g if r['agent'] == B and p in r['heard2']]
        if not heard_b:
            continue
        for r in g:
            if r['agent'] != A or p in r['heard2'] or p in r['asked']:
                continue
            if sum(1 for m in r['msgs'] if m['props']) < budget[r['world']]:
                continue
            tab = table(r, r['msgs'][0]['step'])
            # which item does p belong to? use the B run's question that heard it
            hb = heard_b[0]
            q = next(m for m in hb['msgs'] if p in m['named2'])
            phrase = q['item']
            mine = [m for m in r['msgs'] if m['props'] and m['ikey'] == q['ikey']]
            labels = []
            for m in mine:
                labels += [x for x in m['props'] if x not in labels]
            cat = cat_of(tab, phrase)
            pk = tab[cat]['keys'].get(norm(p)) if cat else None
            if pk is None:
                cls = 'point not in key table'
            else:
                lab_sp = [tab[cat]['keys'].get(norm(x)) for x in labels]
                lab_sp = [x for x in lab_sp if x]
                more = sum(1 for x in lab_sp if x[1] / max(x[0], 1) < pk[1] / max(pk[0], 1))
                cls = 'point more-valued than most labels asked' if lab_sp and more * 2 > len(lab_sp) else 'point not more-valued'
            tally[cls] += 1
            hb_lane = []
            for m in hb['msgs']:
                hb_lane += [x for x in m['props'] if x not in hb_lane]
            print(f"{r['world'][:6]} {t} {r['validator'][:6]} {'P' if r['passed'] else '.'} point={p} spread={spread(tab, phrase, p)} | {A} asked for {q['ikey']}: "
                  + ', '.join(f'{x}[{spread(tab, phrase, x)}]' for x in labels) + f" | {B} {hb['validator'][:6]} lane: {', '.join(hb_lane[:8])}  -> {cls}")
print(dict(tally))
