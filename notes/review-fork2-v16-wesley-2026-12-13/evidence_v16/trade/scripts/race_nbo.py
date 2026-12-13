"""Part 2: not_the_best_option (nbo) and pass rates, train vs sasu_v8, on tasks whose passing orders show a
cheapest-pick pattern, races 50 (train v0, no D1), 51 (v8, D1), 52 (v13, D1).
A task shows the pattern when, over every agent's runs in the race, there is at least one passing order and one nbo
order with fully priced carts, and every passing order's total is below every nbo order's total (the passing
answer is the cheaper one). Reported with Wilson 95% intervals, and the train-minus-sasu difference per race.
Usage: python3 -I -B race_nbo.py"""
import sys; sys.dont_write_bytecode = True
import collections, json, math
OUT = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/'
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - h) / d, 3), round((c + h) / d, 3))
def diff_ci(k1, n1, k2, n2):
    p1, p2 = k1 / n1, k2 / n2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return round(p1 - p2, 3), (round(p1 - p2 - 1.96 * se, 3), round(p1 - p2 + 1.96 * se, 3))
for race in (50, 51, 52):
    res = json.load(open(OUT + f'race_swaps_{race}.json'))
    P = collections.defaultdict(list); N = collections.defaultdict(list)
    for a in res:
        if a['order'] and a['order_priced']:
            if a['verdict'] == 'passed':
                P[a['task']].append(a['order_price'])
            elif a['fail'] == 'not_the_best_option':
                N[a['task']].append(a['order_price'])
    cheap = {t for t in P if N.get(t) and max(P[t]) < min(N[t])}
    dear = {t for t in P if N.get(t) and min(P[t]) > max(N[t])}
    print(f'race {race}: tasks {len({a["task"] for a in res})}; with pass and nbo orders {len([t for t in P if N.get(t)])}; cheapest pattern {len(cheap)}; reverse pattern {len(dear)}')
    rows = {}
    for who in ('train', 'sasu', 'field'):
        rs = [a for a in res if a['who'] == who and a['task'] in cheap]
        n = len(rs); nbo = sum(a['fail'] == 'not_the_best_option' for a in rs); ok = sum(a['verdict'] == 'passed' for a in rs)
        noord = sum(a['order'] is None and a['term'] != 'declined' for a in rs)
        rows[who] = (nbo, ok, n)
        print(f'   {who:5s} runs {n:4d} | nbo {nbo} ({nbo/max(n,1):.3f} CI {wilson(nbo, n)}) | pass {ok} ({ok/max(n,1):.3f} CI {wilson(ok, n)}) | no order (not declined) {noord}')
        allr = [a for a in res if a['who'] == who]
        an = sum(a['fail'] == 'not_the_best_option' for a in allr)
        print(f'          all tasks: runs {len(allr)} nbo {an} ({an/len(allr):.3f} CI {wilson(an, len(allr))})')
    (k1, o1, n1), (k2, o2, n2) = rows['train'], rows['sasu']
    if n1 and n2:
        print('   train - sasu on cheapest-pattern tasks: nbo', diff_ci(k1, n1, k2, n2), '| pass', diff_ci(o1, n1, o2, n2))
