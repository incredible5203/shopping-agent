"""E3: how precisely one race measures v12's several-item question behaviour. For sasu_v8 and train (and Star), in
several-item tasks: distinct properties asked per run (mean, SD, SE by task cluster), share of questions naming a
held-back property, never-asked held-back share, and the run count."""
import collections, math, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v13plan-review/scripts')
import common as C  # noqa: E402


def stats(vals_by_task):
    vals = [v for vs in vals_by_task.values() for v in vs]
    n = len(vals)
    m = sum(vals) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / (n - 1))
    # task-cluster SE
    k = len(vals_by_task)
    tm = [sum(vs) / len(vs) for vs in vals_by_task.values()]
    g = sum(tm) / k
    se = math.sqrt(sum((x - g) ** 2 for x in tm) / (k - 1) / k)
    return n, m, sd, se


for race in (50, 51):
    runs, by, vocab, size, held, spread = C.prepare(race)
    for agent in ('sasu_v8', 'train', 'Star'):
        props = collections.defaultdict(list)
        named = collections.defaultdict(list)
        never = collections.defaultdict(list)
        for r in runs:
            if r['agent'] != agent or size[r['task']] != 'several':
                continue
            asked = set()
            for m, _ in r['pairs']:
                ps = C.P.asked_properties(m)
                asked |= ps
                if ps:
                    named[r['task']].append(1.0 if ps & held[r['task']] else 0.0)
            props[r['task']].append(float(len(asked)))
            if held[r['task']]:
                never[r['task']].append(len(held[r['task']] - asked) / len(held[r['task']]))
        if not props:
            continue
        n, m, sd, se = stats(props)
        n2, m2, sd2, se2 = stats(named)
        n3, m3, sd3, se3 = stats(never)
        print(f'race {race} {agent:8s}: several-item runs {n}; distinct properties per run {m:.2f} (SD {sd:.2f}, task-cluster SE {se:.2f}); '
              f'questions naming a held-back property {m2:.1%} (n={n2}, SE {se2:.1%}); held-back never asked {m3:.1%} (runs {n3}, SE {se3:.1%})')
