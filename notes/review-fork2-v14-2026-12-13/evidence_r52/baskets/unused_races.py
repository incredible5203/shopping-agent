"""Unused shopper messages (field max on the task minus messages sent) per agent, races 49-52 (world-agnostic),
and the pass rate of runs that left one unused; tasks with a pass only for the pass split.
Usage: python3 -I -B unused_races.py RAW..."""
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nonq_races as N
for raw in sys.argv[1:]:
    runs = N.load(raw)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    lim = {t: max(len(r['msgs']) for r in g) for t, g in by.items()}
    passable = {t for t, g in by.items() if any(r['passed'] for r in g)}
    print('=====', raw.split('/')[-2])
    for ag in ('train', 'sasu_v8', 'Curlew2'):
        mine = [r for r in runs if r['agent'] == ag]
        if not mine:
            continue
        u = [r for r in mine if lim[r['task']] - len(r['msgs']) > 0]
        up = [r for r in u if r['task'] in passable]
        print(f"  {ag:8s} runs {len(mine)}: runs leaving a message unused {len(u)} (on passable tasks {len(up)}, passed {sum(r['passed'] for r in up)})")
    # paired: tasks where train left more unused than sasu
    a = b = 0
    for t, g in by.items():
        tu = sum(lim[t] - len(r['msgs']) for r in g if r['agent'] == 'train'); su = sum(lim[t] - len(r['msgs']) for r in g if r['agent'] == 'sasu_v8')
        if any(r['agent'] == 'train' for r in g) and any(r['agent'] == 'sasu_v8' for r in g):
            a += tu > su; b += su > tu
    print(f'  tasks where train left more messages unused than sasu_v8: {a}; fewer: {b}')
