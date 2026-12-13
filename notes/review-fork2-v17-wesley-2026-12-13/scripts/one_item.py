"""One-item tasks, races 50-52: outcome classes and hearing per agent, as differences from sasu_v8 on shared races.

One-item tasks are 40% of the tasks and hold about 70% of the passes an agent can get. The table shows where each
agent's one-item result differs from the source's: passes, process misses, wrong items, non-best choices, declines,
unfinished runs, the share of held-back properties heard, messages used and steps.

usage: python3 -I -B one_item.py CACHE_DIR
"""
import collections
import pickle
import sys

D = sys.argv[1]
NAMED = ['train', 'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2', 'sword', 'ORO4', 'Knight']
runs = {n: pickle.load(open(f'{D}/runs{n}.pkl', 'rb')) for n in (50, 51, 52)}
mean = lambda xs: sum(xs) / len(xs) if xs else float('nan')


def stats(rs):
    c = collections.Counter()
    for r in rs:
        c['runs'] += 1
        c['passed'] += r['passed']
        if not r['passed']:
            c['declined' if r['term'] == 'declined' else (r['category'] or 'other') if r['term'] == 'placed_order' else 'no_order'] += 1
        c['held'] += len(r['held_spread'])
        c['heard'] += len(r['held_spread'] & r['heard_spread'])
        c['all_heard'] += bool(r['held_spread']) and r['held_spread'] <= r['heard_spread']
        c['has_held'] += bool(r['held_spread'])
        c['pass_all_heard'] += r['passed'] and bool(r['held_spread']) and r['held_spread'] <= r['heard_spread']
        c['pass_no_held'] += r['passed'] and not r['held_spread']
        c['no_held'] += not r['held_spread']
        c['msgs'] += r['n']
        c['steps'] += r['steps']
    return c


for shape in ('one', 'several'):
    print(f'\n== {shape}-item tasks: agent minus sasu_v8, mean per shared race ==')
    print('   agent        races  passed  proc-miss  req-not-met(order)  not-best  declined  no-order | held heard %   runs with every held-back heard: n (passed)   tasks without held-back: runs (passed)')
    base = {}
    for a in ['sasu_v8'] + NAMED:
        races = [n for n in runs if any(r['agent'] == a for r in runs[n])]
        if not races:
            continue
        ca = stats([r for n in races for r in runs[n] if r['agent'] == a and r['shape'] == shape])
        cs = stats([r for n in races for r in runs[n] if r['agent'] == 'sasu_v8' and r['shape'] == shape])
        k = 1 / len(races)
        if a == 'sasu_v8':
            print(f"   sasu_v8 abs  {''.join(str(n)[-1] for n in races):5s}  {ca['passed'] * k:6.1f}  {ca['process_requirement_missed'] * k:8.1f}  {ca['request_not_met'] * k:12.1f}  {ca['not_the_best_option'] * k:12.1f}  {ca['declined'] * k:8.1f}  {ca['no_order'] * k:7.1f} |"
                  f" {100 * ca['heard'] / max(ca['held'], 1):8.0f}       {ca['all_heard'] * k:6.1f} ({ca['pass_all_heard'] * k:.1f})                              {ca['no_held'] * k:6.1f} ({ca['pass_no_held'] * k:.1f})")
            continue
        d = lambda key: (ca[key] - cs[key]) * k
        print(f"   {a:11s}  {''.join(str(n)[-1] for n in races):5s}  {d('passed'):+6.1f}  {d('process_requirement_missed'):+8.1f}  {d('request_not_met'):+12.1f}  {d('not_the_best_option'):+12.1f}  {d('declined'):+8.1f}  {d('no_order'):+7.1f} |"
              f" {100 * (ca['heard'] / max(ca['held'], 1) - cs['heard'] / max(cs['held'], 1)):+8.1f}       {d('all_heard'):+6.1f} ({d('pass_all_heard'):+.1f})                              {d('no_held'):+6.1f} ({d('pass_no_held'):+.1f})")
