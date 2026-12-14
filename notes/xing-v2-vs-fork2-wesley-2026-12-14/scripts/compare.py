"""XING v2 against sasu_v8, train (fork_2) and other agents on the public race bodies: where the passes differ.

Reads the pickles of build_runs.py. Per race and over the races given:
1. passes by world and by task shape (one item / several), for the agents named;
2. outcome classes and endings;
3. interview: messages, properties in the first question, held-back properties heard, passes by hearing;
4. the end of the run: steps used, first finishing call, refused finishes, declines on tasks someone passed by ordering;
5. task-paired differences against a reference agent.

usage: python3 -I -B compare.py CACHE RACES AGENTS [REFERENCE]     e.g. compare.py cache 51,52,53 XING,sasu_v8,train sasu_v8
"""
import collections
import pickle
import re
import statistics
import sys

cache, races, agents = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3].split(',')
ref = sys.argv[4] if len(sys.argv) > 4 else 'sasu_v8'
runs = []
for n in races:
    runs += pickle.load(open(f'{cache}/runs{n}.pkl', 'rb'))
by_task = collections.defaultdict(list)
for r in runs:
    by_task[(r['race'], r['task'])].append(r)
pct = lambda a, b: f'{100 * a / b:3.0f}%' if b else '  - '


def listed(text):
    m = re.search(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', str(text), re.I)
    if not m:
        return []
    parts = [re.sub(r'^(?:a|an|the|any)\s+', '', p.strip(' ,.?').lower()) for p in re.split(r',|\bor\b|\band\b|/', m.group(1))]
    return [p for p in parts if p]


print(f'races {races}; harvested agents per race: ' + ', '.join(f"{n}: {len({r['agent'] for r in runs if r['race'] == n})}" for n in races))
print('\n== 1. passes of 180 per race, by world (worlds in the order of their names) and by task shape ==')
for n in races:
    rr = [r for r in runs if r['race'] == n]
    worlds = sorted({r['world'] for r in rr})
    info = []
    for w in worlds:
        g = [r for r in rr if r['world'] == w]
        tasks = {r['task'] for r in g}
        one = {r['task'] for r in g if r['shape'] == 'one'}
        info.append(f"{w[:8]} (budget {g[0]['budget']}, one-item tasks {len(one)} of {len(tasks)}, field pass {pct(sum(r['passed'] for r in g), len(g)).strip()})")
    print(f'  race {n}: ' + '; '.join(info))
    med = {}
    for w in worlds:
        per = collections.Counter()
        for r in rr:
            if r['world'] == w:
                per[r['agent']] += r['passed']
        med[w] = statistics.median(per.values())
    print(f"     {'agent':12s} total   " + '  '.join(f'{w[:8]:>8s}' for w in worlds) + '    one-item  several   (harvested median per world: ' + ', '.join(f'{med[w]:.1f}' for w in worlds) + ')')
    for a in agents:
        g = [r for r in rr if r['agent'] == a]
        if not g:
            continue
        one = [r for r in g if r['shape'] == 'one']
        sev = [r for r in g if r['shape'] != 'one']
        print(f"     {a:12s} {sum(r['passed'] for r in g):4d}    " + '  '.join(f"{sum(r['passed'] for r in g if r['world'] == w):8d}" for w in worlds)
              + f"    {sum(r['passed'] for r in one):3d}/{len(one):<3d}  {sum(r['passed'] for r in sev):3d}/{len(sev):<3d}")

print('\n== 2. outcome classes and endings, per 180 runs (mean over the races an agent ran) ==')
cats = ['process_requirement_missed', 'request_not_met', 'not_the_best_option', 'needs_not_found', 'changes_missed', 'did_not_finish']
print(f"     {'agent':12s} races passed  " + ' '.join(f'{c[:14]:>14s}' for c in cats) + '   placed declined no-order  wrong-decline(one/several)')
for a in agents:
    g = [r for r in runs if r['agent'] == a]
    k = len({r['race'] for r in g})
    if not g:
        continue
    cc = collections.Counter(r['category'] for r in g if not r['passed'])
    tt = collections.Counter(r['term'] for r in g)
    wd1 = sum(1 for r in g if r['term'] == 'declined' and not r['passed'] and r['shape'] == 'one' and any(x['passed'] and x['term'] == 'placed_order' for x in by_task[(r['race'], r['task'])]))
    wd2 = sum(1 for r in g if r['term'] == 'declined' and not r['passed'] and r['shape'] != 'one' and any(x['passed'] and x['term'] == 'placed_order' for x in by_task[(r['race'], r['task'])]))
    other = len(g) - tt['placed_order'] - tt['declined']
    print(f"     {a:12s} {k:3d}  {sum(r['passed'] for r in g) / k:6.1f}  " + ' '.join(f'{cc[c] / k:14.1f}' for c in cats)
          + f"   {tt['placed_order'] / k:6.1f} {tt['declined'] / k:8.1f} {other / k:8.1f}  {wd1 / k:6.1f} / {wd2 / k:.1f}")
print('     termination codes seen: ' + ', '.join(f'{t} {n}' for t, n in collections.Counter(r['term'] for r in runs if r['agent'] in agents).most_common()))

print('\n== 3. interview ==')
print(f"     {'agent':12s} shape    runs  msgs/budget  first question lists 1 / 2 / 3 / 4+ props / none   held-back heard   passed when heard / not heard / task holds none")
for a in agents:
    for shape in ('one', 'several'):
        g = [r for r in runs if r['agent'] == a and r['shape'] == shape]
        if not g:
            continue
        sizes = collections.Counter()
        for r in g:
            n1 = len(listed(r['msgs'][0]['text'])) if r['msgs'] else -1
            sizes['none' if n1 <= 0 else min(n1, 4)] += 1
        held = [r for r in g if r['held_spread']]
        heard_n = sum(len(r['held_spread'] & r['heard_spread']) for r in held)
        held_n = sum(len(r['held_spread']) for r in held)
        full = [r for r in held if r['held_spread'] <= r['heard_spread']]
        part = [r for r in held if not r['held_spread'] <= r['heard_spread']]
        none = [r for r in g if not r['held_spread']]
        print(f"     {a:12s} {shape:7s} {len(g):4d}  {statistics.mean(r['n'] for r in g):4.2f}/{statistics.mean(r['budget'] for r in g):4.2f}   "
              + ' / '.join(f"{pct(sizes[k], len(g))}" for k in (1, 2, 3, 4, 'none'))
              + f"      {pct(heard_n, held_n)} of {held_n:4d}     {pct(sum(r['passed'] for r in full), len(full))} of {len(full):3d} / {pct(sum(r['passed'] for r in part), len(part))} of {len(part):3d} / {pct(sum(r['passed'] for r in none), len(none))} of {len(none):3d}")

print('\n== 3b. first-question size by world (one-item tasks): share of runs whose first message lists 1 property | held-back heard ==')
worlds = sorted({(r['race'], r['world']) for r in runs})
print(f"     {'agent':12s} " + ' '.join(f"r{n}:{w[2:8]}(b{next(r['budget'] for r in runs if r['world'] == w)})" for n, w in worlds))
for a in agents:
    cells = []
    for n, w in worlds:
        g = [r for r in runs if r['agent'] == a and r['world'] == w and r['shape'] == 'one' and r['msgs']]
        if not g:
            cells.append(f"{'-':>16s}")
            continue
        single = sum(1 for r in g if len(listed(r['msgs'][0]['text'])) == 1)
        held = [r for r in g if r['held_spread']]
        hn, hd = sum(len(r['held_spread'] & r['heard_spread']) for r in held), sum(len(r['held_spread']) for r in held)
        cells.append(f"{pct(single, len(g))} | {pct(hn, hd)} {hd:3d}  ")
    print(f'     {a:12s} ' + ' '.join(cells))

print('\n== 4. the end of the run (means per run) ==')
print(f"     {'agent':12s} shape   steps used/limit  first finish: steps left (median)  first finish refused with a note  finishing calls  cart writes  ended with no order")
for a in agents:
    for shape in ('one', 'several'):
        g = [r for r in runs if r['agent'] == a and r['shape'] == shape]
        if not g:
            continue
        fe = [r['limit'] - r['first_end_step'] for r in g if r['first_end_step']]
        print(f"     {a:12s} {shape:7s} {statistics.mean(r['steps'] for r in g):5.1f} / {statistics.mean(r['limit'] for r in g):5.1f}      {statistics.median(fe) if fe else 0:6.1f}                 "
              f"{pct(sum(r['first_end_note'] for r in g), len(g))}                  {statistics.mean(r['n_ends'] for r in g):4.2f}          {statistics.mean(r['cart_writes'] for r in g):4.2f}        {pct(sum(r['term'] not in ('placed_order', 'declined') for r in g), len(g))}")

print(f'\n== 5. task-paired against {ref} (a task counts once per race; passes of its two runs compared) ==')
print(f"     {'agent':12s} races  net passes/race   one-item   several   tasks better / worse / equal    by outcome class of the reference's failed runs the agent passed, and the reverse")
for a in agents:
    if a == ref:
        continue
    tb = tw = te = 0
    net = collections.Counter()
    won, lost = collections.Counter(), collections.Counter()
    rs = set()
    for (n, t), g in by_task.items():
        x = [r for r in g if r['agent'] == a]
        y = [r for r in g if r['agent'] == ref]
        if not x or not y:
            continue
        rs.add(n)
        d = sum(r['passed'] for r in x) / len(x) * 2 - sum(r['passed'] for r in y) / len(y) * 2
        net[g[0]['shape']] += d
        tb += d > 0
        tw += d < 0
        te += d == 0
        if d > 0:
            for r in y:
                if not r['passed']:
                    won[r['category']] += 1
        if d < 0:
            for r in x:
                if not r['passed']:
                    lost[r['category']] += 1
    k = max(len(rs), 1)
    print(f"     {a:12s} {len(rs):3d}   {(net['one'] + net['several']) / k:+7.1f}        {net['one'] / k:+6.1f}    {net['several'] / k:+6.1f}      {tb:3d} / {tw:3d} / {te:3d}        won on: {dict(won.most_common(4))}; lost as: {dict(lost.most_common(4))}")
