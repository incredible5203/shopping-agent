# One-item tasks, race 50 (train v1 = fork_2 v0 asks one-item tasks with the source's schedule: no P-D effect, no A'):
# is the first question's property list the same as the source's? Pairs of runs on the same task.
import sys, collections, itertools
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
for name in ('r50', 'r51'):
    runs = core.load(name); task, _ = core.prepare(runs)
    c = collections.defaultdict(collections.Counter)
    for t, info in task.items():
        if info['several']:
            continue
        firsts = []
        for r in info['runs']:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            seq = core.asked_sequence(r)
            if seq:
                firsts.append((r['agent'] + ('*' if name == 'r51' and r['agent'] == 'train' and r['validator'].startswith('5E2L') else ''), tuple(seq[0][1])))
        for (a, pa), (b, pb) in itertools.combinations(firsts, 2):
            kind = 'cross' if a.rstrip('*') != b.rstrip('*') else 'same ' + a.rstrip('*')
            if '*' in a or '*' in b:
                kind += ' (outage run)'
            c[kind]['pairs'] += 1
            c[kind]['same list'] += pa == pb
            c[kind]['same set'] += set(pa) == set(pb)
            c[kind]['same first'] += pa[0] == pb[0]
    print('==', name, 'one-item tasks: first question of each run')
    for k, s in sorted(c.items()):
        n = s['pairs']
        print(f'   {k:28s} pairs {n:3d}  same property list {s["same list"] / n:5.1%}  same set {s["same set"] / n:5.1%}  same first property {s["same first"] / n:5.1%}')
