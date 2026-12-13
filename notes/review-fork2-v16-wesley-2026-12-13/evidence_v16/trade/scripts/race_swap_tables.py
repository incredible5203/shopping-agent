"""Part 2 tables from out/race_swaps_RACE.json (race_swaps.py):
(a) per race and agent (train, sasu_v8, field): runs, runs with a checkout-time cheaper swap (within 8 steps before a
    finishing call), of which kept (final order holds B), reverted (A back, B out), neither; pass rates by class;
    and the swap's steps left (after its writes);
(b) per task where train shows a checkout-time cheaper swap (races 51, 52), train vs sasu_v8 runs side by side.
Usage: python3 -I -B race_swap_tables.py"""
import sys; sys.dont_write_bytecode = True
import collections, json, math
OUT = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/'
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - h) / d, 3), round((c + h) / d, 3))
def cts(a):
    return [s for s in a['swaps'] if s['cheaper'] and s['to_next_end'] is not None and s['to_next_end'] <= 8]
for race in (50, 51, 52):
    res = json.load(open(OUT + f'race_swaps_{race}.json'))
    print(f'================ race {race}')
    for who in ('train', 'sasu', 'field'):
        rs = [a for a in res if a['who'] == who]
        c = collections.Counter(); lefts = collections.Counter()
        for a in rs:
            ss = cts(a)
            ok = a['verdict'] == 'passed'
            c['runs'] += 1; c['pass'] += ok
            if not ss:
                c['no swap'] += 1; c['no swap pass'] += ok; continue
            c['swap'] += 1; c['swap pass'] += ok
            rev = any(s['reverted'] for s in ss); kept = any(s['kept'] for s in ss)
            k = 'reverted' if rev else 'kept' if kept else 'neither'
            c[k] += 1; c[k + ' pass'] += ok
            if rev:
                c['reverted & no order'] += a['order'] is None
                c['reverted & nbo'] += a['fail'] == 'not_the_best_option'
                for s in ss:
                    if s['reverted']:
                        lefts[s['left']] += 1
        n = c['runs']
        print(f"  {who:5s} runs {n:4d} pass {c['pass']}/{n} | checkout-time cheaper swap in {c['swap']} runs ({c['swap']/n:.3f}, CI {wilson(c['swap'], n)}), pass {c['swap pass']}/{c['swap']}"
              f" | kept {c['kept']} (pass {c['kept pass']}) | reverted {c['reverted']} ({c['reverted']/n:.3f}, CI {wilson(c['reverted'], n)}; pass {c['reverted pass']}, no order {c['reverted & no order']}, nbo {c['reverted & nbo']})"
              f" | neither {c['neither']} (pass {c['neither pass']}) | reverted-swap steps left: {dict(sorted(lefts.items(), key=lambda x: (x[0] is None, x[0])))}")
    if race == 50:
        continue
    tasks = sorted({a['task'] for a in res if a['who'] == 'train' and cts(a)})
    print(f'  -- tasks with a train checkout-time cheaper swap: {len(tasks)}')
    for t in tasks:
        print('   ', t)
        for who in ('train', 'sasu'):
            for a in sorted([a for a in res if a['who'] == who and a['task'] == t], key=lambda a: a['val']):
                ss = cts(a)
                sw = '; '.join(f"{s['step']}/{a['lim']} {s['A'][-4:]}({s['pA']:g})->{s['B'][-4:]}({s['pB']:g}) w{s['writes']} left{s['left']}" + (' REVERTED' if s['reverted'] else '') + (' kept' if s['kept'] else '') for s in ss)
                print(f"       {who:5s} {a['val']} {a['verdict']:6s} {str(a['fail']):27s} {a['term']:15s} steps {a['steps']}/{a['lim']} first end {a['first_end']} | {sw}")
