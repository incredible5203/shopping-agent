"""Noise control: each agent's two runs of a task (its two validators) paired with each other; discordant pairs by the
same first-stage rule as paired_stage.py. Usage: self_pairs.py RAW [AGENT ...]"""
import collections, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402
import paired_stage as PS  # noqa: E402
raw = sys.argv[1]
agents = sys.argv[2:] or ['train', 'sasu_v8']
runs = R.load(raw)
by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
print(f'== {os.path.basename(os.path.dirname(raw.rstrip("/")))} self-pairs (validator 1 vs validator 2 of the same agent)')
for a in agents:
    c = collections.Counter()
    n = disc = 0
    for t, g in by_task.items():
        mine = sorted((r for r in g if r['agent'] == a), key=lambda r: r['validator'])
        if len(mine) != 2:
            continue
        n += 1
        x, y = mine
        if x['passed'] == y['passed']:
            continue
        disc += 1
        W, L = (x, y) if x['passed'] else (y, x)
        st, sub = PS.stage_of(W, L, held[t])
        c[st] += 1
    print(f'   {a:10s} tasks {n}, discordant {disc}: ' + ', '.join(f'{s} {c[s]}' for s in ('dialogue', 'search', 'choice', 'ending', 'same order')))
