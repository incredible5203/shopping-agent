"""Who is consistent across the mixed worlds of races 50-52, and where they differ from sasu_v8 and train.

1. Every agent harvested in two or more of races 50-52: passes per race and per world, each world's passes as a
   difference from the race's harvested median, and the agent's worst world difference per race (its weakest world).
2. Validator noise: for every harvested agent, the difference between its two validators' passes (90 runs each).
3. Task-paired comparison of named agents with sasu_v8, pooled over the races both ran: passes, by shape, by outcome
   class, declines, hearing, steps, finish timing.

usage: python3 -I -B consistent_agents.py DATA_DIR
"""
import collections
import math
import pickle
import statistics
import sys

D = sys.argv[1]
RACES = (50, 51, 52)
runs = {n: pickle.load(open(f'{D}/runs{n}.pkl', 'rb')) for n in (49,) + RACES}


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float('nan')


def sign_p(a, b):
    n, k = a + b, min(a, b)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


per = {}
for n in RACES:
    ag = collections.defaultdict(lambda: collections.Counter())
    for r in runs[n]:
        ag[r['agent']][r['world']] += r['passed']
        ag[r['agent']]['ALL'] += r['passed']
    per[n] = ag

print('== 1. agents harvested in two or more of races 50-52 ==')
names = collections.Counter(a for n in RACES for a in per[n])
keep = sorted([a for a, k in names.items() if k >= 2], key=lambda a: -mean(per[n][a]['ALL'] for n in RACES if a in per[n]))
med = {n: {w: statistics.median(per[n][a][w] for a in per[n]) for w in sorted({r['world'] for r in runs[n]}) + ['ALL']} for n in RACES}
print('   (each race: total passes of 180; per world: passes minus the harvested median of that world; "worst" = the lowest of the three)')
print('   agent                 ' + '   '.join(f'race {n}: total  worlds(diff from median)  worst' for n in RACES) + '   mean total diff  mean worst')
for a in keep:
    cells, tds, worsts = [], [], []
    for n in RACES:
        if a not in per[n]:
            cells.append(' ' * 44)
            continue
        ws = [w for w in med[n] if w != 'ALL']
        diffs = [per[n][a][w] - med[n][w] for w in ws]
        tds.append(per[n][a]['ALL'] - med[n]['ALL'])
        worsts.append(min(diffs))
        cells.append(f"{per[n][a]['ALL']:>3d} ({tds[-1]:+5.1f})  [" + ' '.join(f'{d:+5.1f}' for d in diffs) + f']  {min(diffs):+5.1f}')
    print(f'   {a:20s}  ' + '   '.join(cells) + f'   {mean(tds):+6.1f}        {mean(worsts):+5.1f}')
print('   harvested medians: ' + '; '.join(f'race {n}: ' + ' '.join(f'{med[n][w]:.1f}' for w in med[n]) for n in RACES))

print('\n== 2. validator noise (per agent: passes on validator A minus validator B, 90 runs each) ==')
for n in (49,) + RACES:
    by = collections.defaultdict(lambda: collections.Counter())
    for r in runs[n]:
        by[r['agent']][r['validator']] += r['passed']
    diffs = [abs(list(v.values())[0] - list(v.values())[1]) for v in by.values() if len(v) == 2]
    sd = math.sqrt(mean(d * d for d in diffs) / 2)
    print(f'   race {n}: agents {len(diffs)}, mean |A-B| {mean(diffs):.1f} runs, implied SD of one validator total {sd:.1f} runs,'
          f' SD of the 180-run raw score {sd / math.sqrt(2) / 90:.4f}')

print('\n== 3. task-paired against sasu_v8, pooled over shared races (runs per 180 per race unless stated) ==')
NAMED = ['train', 'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2', 'youth', 'child', 'ghost-v2', 'sword']
CATS = ['process_requirement_missed', 'request_not_met', 'not_the_best_option']
print('   agent        races   passes   one-item several  tasks better/worse (p)   proc-miss  req-not-met  not-best   declines  wrong-decl   held-heard pts   steps   finish-room(median)')
for a in NAMED:
    rs_a, rs_s, races = [], [], []
    for n in RACES:
        if a in per[n] and 'sasu_v8' in per[n]:
            races.append(n)
            rs_a += [r for r in runs[n] if r['agent'] == a]
            rs_s += [r for r in runs[n] if r['agent'] == 'sasu_v8']
    if not races:
        continue
    k = 1 / len(races)
    ta = collections.Counter((r['race'], r['task']) for r in rs_a if r['passed'])
    ts = collections.Counter((r['race'], r['task']) for r in rs_s if r['passed'])
    tasks = {(r['race'], r['task']) for r in rs_a}
    better = sum(ta[t] > ts[t] for t in tasks)
    worse = sum(ta[t] < ts[t] for t in tasks)

    def diff(f):
        return (sum(1 for r in rs_a if f(r)) - sum(1 for r in rs_s if f(r))) * k

    def held(rs):
        return sum(len(r['held_spread'] & r['heard_spread']) for r in rs) / max(sum(len(r['held_spread']) for r in rs), 1)
    room_a = statistics.median(r['limit'] - r['first_end_step'] for r in rs_a if r['first_end_step'])
    room_s = statistics.median(r['limit'] - r['first_end_step'] for r in rs_s if r['first_end_step'])
    print(f"   {a:11s}  {''.join(str(n)[-1] for n in races):5s}  {diff(lambda r: r['passed']):+6.1f}   {diff(lambda r: r['passed'] and r['shape'] == 'one'):+6.1f}  {diff(lambda r: r['passed'] and r['shape'] == 'several'):+6.1f}"
          f"   {better:>3d}/{worse:<3d} ({sign_p(better, worse):.2f})        "
          + '  '.join(f"{diff(lambda r, c=c: not r['passed'] and r['category'] == c):+8.1f}" for c in CATS)
          + f"   {diff(lambda r: r['term'] == 'declined'):+7.1f}  {diff(lambda r: r['term'] == 'declined' and not r['passed'] and r['task_passers'] > 0):+8.1f}"
          f"      {100 * (held(rs_a) - held(rs_s)):+6.1f}       {mean(r['steps'] for r in rs_a) - mean(r['steps'] for r in rs_s):+6.1f}   {room_a:.0f} vs {room_s:.0f}")
