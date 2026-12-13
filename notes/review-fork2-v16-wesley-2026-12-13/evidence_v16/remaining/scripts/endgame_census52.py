"""Race-52 endgame census, every agent in the field (from the baskets loader's runs52.pkl, my own session's cache).
Per run: first executed end call, steps left after it (task step limit estimated as the field's max step_count),
end-call refusals, runs ending without a final order, cart writes in the 5 steps before the first end call,
'cart in, then emptied' just before the first end call, and commits on an empty cart.
Usage: python3 -I -B endgame_census52.py RUNS52_PKL"""
import pickle, sys, collections, json
d = pickle.load(open(sys.argv[1], 'rb'))
runs = d['runs']
TRAIN, SASU = '06b1d546-b2a6-7e6d-8000-5092ead76fef', '06b18422-cab0-7988-8000-c61201e76116'
lim = collections.defaultdict(int)
for r in runs:
    lim[r['task']] = max(lim[r['task']], r['steps'] or 0)
def name(r):
    return 'train' if r['aid'] == TRAIN else 'sasu_v8' if r['aid'] == SASU else r['agent']
rows = collections.defaultdict(collections.Counter)
cases = collections.defaultdict(list)
for r in runs:
    a = name(r); c = rows[a]; ev = r['events']; L = lim[r['task']]
    c['runs'] += 1
    ends = [e for e in ev if e[2] == 'end']
    if r['term'] != 'placed_order' and r['category'] == 'did_not_finish':
        c['did_not_finish'] += 1
    if not ends:
        c['no_end_call'] += 1
        continue
    first = ends[0]; fs = first[0]
    c['first_end_left_sum'] += L - fs
    if L - fs <= 1:
        c['first_end_in_last_2'] += 1
    refused = [e for e in ends if e[10]]
    if refused:
        c['end_refused_runs'] += 1
        left_after = L - refused[0][0]
        if left_after == 0:
            c['refused_with_0_left'] += 1
            cases[a].append((r['task'], r['validator'][:6], 'refused at', refused[0][0], 'limit', L))
    before = [e for e in ev if e[0] < fs and e[2] == 'cart']
    last5 = [e for e in before if e[0] >= fs - 5]
    c['cart_writes_before_first_end'] += len(before)
    c['cart_writes_last5_before_first_end'] += len(last5)
    # cart state after each cart write (whole-cart readers); emptied = a write leaving {} after a write that left a line
    states = [(e[0], e[5]) for e in ev if e[2] in ('cart', 'view') and e[5] is not None and e[0] < fs]
    emptied = any(st == {} and any(p for s2, p in states if s2 < s and p) for s, st in states if s >= fs - 3)
    if emptied:
        c['emptied_in_3_before_first_end'] += 1
        cases[a + ' emptied'].append((r['task'], r['validator'][:6], 'first end', fs, 'limit', L, first[1], json.dumps(first[7])[:80]))
    # commit on an empty cart: an end call whose observation carries an error code after the cart read empty
    for e in ends:
        if 'E49' in str(e[8]) or 'call_issue' in str(e[8]):
            c['end_call_error'] += 1
print(f"{'agent':14} {'runs':>5} {'DNF':>4} {'noEnd':>5} {'refusedRuns':>11} {'ref0left':>8} {'1stEndLast2':>11} {'avgLeft1stEnd':>13} {'cartW<1stEnd':>12} {'cartWlast5':>10} {'emptied<=3':>10} {'endErr':>6}")
order = ['train', 'sasu_v8'] + sorted(a for a in rows if a not in ('train', 'sasu_v8'))
for a in order:
    c = rows[a]; n = c['runs'] - c['no_end_call']
    print(f"{a:14} {c['runs']:5} {c['did_not_finish']:4} {c['no_end_call']:5} {c['end_refused_runs']:11} {c['refused_with_0_left']:8} {c['first_end_in_last_2']:11} {c['first_end_left_sum']/max(1,n):13.2f} {c['cart_writes_before_first_end']:12} {c['cart_writes_last5_before_first_end']:10} {c['emptied_in_3_before_first_end']:10} {c['end_call_error']:6}")
tot = collections.Counter()
for a in order:
    if a not in ('train', 'sasu_v8'):
        tot.update(rows[a])
print('field (21 others):', {k: tot[k] for k in ('runs', 'did_not_finish', 'refused_with_0_left', 'emptied_in_3_before_first_end', 'end_call_error')})
for k, v in cases.items():
    if k.startswith('train') or k.startswith('sasu'):
        print(k, v)
