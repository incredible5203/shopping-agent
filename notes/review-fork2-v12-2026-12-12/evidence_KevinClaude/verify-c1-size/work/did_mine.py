"""Independent task-level comparison, train vs sasu_v8: share of a task's held-back (property, item) pairs heard per run,
several-item vs one-item tasks; task means (two runs per agent are not independent), paired by task."""
import collections, pickle, sys, random, statistics as stt
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-size/work')
import indep as I
random.seed(7)
def boot_ci(xs, ys, B=4000):
    vals = []
    for _ in range(B):
        a = [random.choice(xs) for _ in xs]; b = [random.choice(ys) for _ in ys]
        vals.append(stt.mean(a) - stt.mean(b))
    vals.sort(); return vals[int(0.025 * B)], vals[int(0.975 * B)]
for race in (50, 51):
    runs, gen, held = I.build(race, None)
    ev = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    shape = ev['shape']
    share = collections.defaultdict(list)
    for r in runs:
        t = r['task']
        H = set(held.get(t, []))
        if not H or r['agent'] not in ('train', 'sasu_v8'):
            continue
        got = set()
        for m, rep in r['pairs']:
            if I.key(rep) in gen:
                continue
            for hit in I.OFTHE.finditer(rep):
                pr = ' '.join(I.norm_prop(hit.group(1)).split()[-3:])
                c = frozenset(I.norm_words(hit.group(2)))
                if (pr, c) in H:
                    got.add((pr, c))
        share[(t, r['agent'])].append(len(got) / len(H))
    for kind, test in (('several', lambda s: s > 1), ('one-item', lambda s: s == 1)):
        diffs = []
        for t in {t for t, a in share}:
            if not test(shape.get(t, 0)):
                continue
            if (t, 'train') in share and (t, 'sasu_v8') in share:
                diffs.append(stt.mean(share[(t, 'train')]) - stt.mean(share[(t, 'sasu_v8')]))
        if diffs:
            print(f'race {race} {kind:9s} tasks {len(diffs):3d}  train - sasu_v8 held-back share heard {stt.mean(diffs):+.3f}  '
                  f'(+ {sum(d > 0 for d in diffs)}, - {sum(d < 0 for d in diffs)}, 0 {sum(d == 0 for d in diffs)})')
        if kind == 'several':
            sev = diffs
        else:
            one = diffs
    lo, hi = boot_ci(sev, one)
    print(f'race {race} DiD (several - one-item) {stt.mean(sev) - stt.mean(one):+.3f}  boot95 [{lo:+.3f}, {hi:+.3f}]')
