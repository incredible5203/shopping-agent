"""Race 52: 'swap and swap back' before the first executed end call, per agent. From the whole-cart states the
baskets loader rebuilt (cart_after of each cart write / view). A flip-flop: the cart's line set goes A -> B -> A
(B != A) within the writes before the first end call. Also records the first swap's write order (add first vs drop
first) and the steps left at the first end call. Usage: python3 -I -B flipflop52.py RUNS52_PKL"""
import pickle, sys, collections
d = pickle.load(open(sys.argv[1], 'rb'))
TRAIN, SASU = '06b1d546-b2a6-7e6d-8000-5092ead76fef', '06b18422-cab0-7988-8000-c61201e76116'
lim = collections.defaultdict(int)
for r in d['runs']:
    lim[r['task']] = max(lim[r['task']], r['steps'] or 0)
cnt = collections.defaultdict(collections.Counter); ex = collections.defaultdict(list)
for r in d['runs']:
    a = 'train' if r['aid'] == TRAIN else 'sasu_v8' if r['aid'] == SASU else 'field'
    ends = [e for e in r['events'] if e[2] == 'end']
    fs = ends[0][0] if ends else 10 ** 6
    states = [(e[0], frozenset(e[5])) for e in r['events'] if e[2] == 'cart' and e[5] is not None and e[0] < fs]
    # collapse consecutive identical states and transitional states (a swap is add+drop: A -> A+B -> B)
    seq = []
    for s, st in states:
        if not seq or seq[-1][1] != st:
            seq.append((s, st))
    cnt[a]['runs'] += 1
    flip = False
    for i in range(len(seq)):
        for j in range(i + 2, len(seq)):
            if seq[j][1] == seq[i][1] and seq[i][1] and any(seq[k][1] != seq[i][1] and seq[k][1] and not (seq[k][1] > seq[i][1]) for k in range(i + 1, j)):
                flip = (seq[i][0], seq[j][0])
                break
        if flip:
            break
    if flip:
        cnt[a]['flipflop_runs'] += 1
        cnt[a]['flipflop_left_at_end_sum'] += lim[r['task']] - fs if ends else 0
        if ends and lim[r['task']] - fs <= 1:
            cnt[a]['flipflop_and_end_left<=1'] += 1
        ex[a].append((r['task'], r['validator'][:6], r['family'][:6], 'flip', flip, 'first end', fs if ends else None, 'limit', lim[r['task']], 'pass', int(r['passed'])))
for a in ('train', 'sasu_v8', 'field'):
    c = cnt[a]
    print(a, dict(c))
for a in ('train', 'sasu_v8'):
    for x in ex[a]:
        print(' ', a, x)
