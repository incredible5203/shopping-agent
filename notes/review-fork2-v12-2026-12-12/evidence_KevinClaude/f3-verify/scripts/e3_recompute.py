"""Independent recomputation of the E3 precision numbers (several-item tasks): per-agent task-cluster SEs and the SE
of the paired (same-task) difference between two agents in one race. Definitions follow the plan's own tools
(properties_per_run.py shape and asked_properties; field_divergence.py held-back = heard in >= 2 runs of the task
across the harvested field, with shopper_replies.py's reply classes)."""
import collections, math, pickle, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/qualifying-replica')
import race_process_probe as P  # noqa: E402
import shopper_replies as S  # noqa: E402

D = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f3-verify/data'


def prep(race):
    runs = pickle.load(open(f'{D}/race{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    spread = S.reply_spread(runs)
    for r in runs:
        r['heard'] = set()
        for _, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            if kind == 'requirement':
                r['heard'] |= props
        r['asked_sets'] = [set(P.asked_properties(m)) for m, _ in r['pairs']]
        r['asked'] = set().union(set(), *r['asked_sets'])
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by.items()}
    return runs, by, shape, held


def metrics(r, held):
    out = {'props': float(len(r['asked']))}
    named = [1.0 if (a & held) else 0.0 for a in r['asked_sets'] if a]
    out['named'] = named  # per question
    if held:
        out['never'] = len(held - r['asked']) / len(held)
    return out


def cluster(vals_by_task):
    k = len(vals_by_task)
    tm = [sum(v) / len(v) for v in vals_by_task.values()]
    g = sum(tm) / k
    se = math.sqrt(sum((x - g) ** 2 for x in tm) / (k - 1) / k) if k > 1 else float('nan')
    allv = [x for v in vals_by_task.values() for x in v]
    return len(allv), k, sum(allv) / len(allv), se


def per_agent(runs, shape, held, agent, vfilter=None):
    props, named, never = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    for r in runs:
        if r['agent'] != agent or shape[r['task']] != 'several':
            continue
        if vfilter and not r['validator'].startswith(vfilter):
            continue
        m = metrics(r, held[r['task']])
        props[r['task']].append(m['props'])
        named[r['task']].extend(m['named'])
        if 'never' in m:
            never[r['task']].append(m['never'])
    named = {t: v for t, v in named.items() if v}
    return props, named, never


def paired(a, b):
    common = sorted(set(a) & set(b))
    d = [sum(a[t]) / len(a[t]) - sum(b[t]) / len(b[t]) for t in common]
    k = len(d)
    m = sum(d) / k
    se = math.sqrt(sum((x - m) ** 2 for x in d) / (k - 1) / k)
    return k, m, se


for race in (49, 50, 51):
    runs, by, shape, held = prep(race)
    agents = sorted({r['agent'] for r in runs})
    validators = collections.Counter((r['agent'], r['validator'][:8]) for r in runs if r['agent'] in ('train', 'sasu_v8'))
    print(f'== race {race}: several-item tasks {sum(1 for t in shape.values() if t == "several")}, '
          f'with a held-back property {sum(1 for t, s in shape.items() if s == "several" and held[t])}; validators {dict(validators)}')
    res = {}
    for agent in ('sasu_v8', 'train', 'Star'):
        if agent not in agents:
            continue
        pr, na, ne = per_agent(runs, shape, held, agent)
        res[agent] = (pr, na, ne)
        n, k, m, se = cluster(pr)
        n2, k2, m2, se2 = cluster(na)
        n3, k3, m3, se3 = cluster(ne)
        print(f'  {agent:8s} props/run {m:.2f} SE {se:.2f} (runs {n}, tasks {k}) | named-held {m2:.1%} SE {se2:.1%} (q {n2}, tasks {k2}) '
              f'| never-asked {m3:.1%} SE {se3:.1%} (runs {n3}, tasks {k3})')
    if 'train' in res:
        for label, i in (('props/run', 0), ('named-held', 1), ('never-asked', 2)):
            k, m, se = paired(res['sasu_v8'][i], res['train'][i])
            print(f'  PAIRED sasu_v8 - train {label:12s}: diff {m:+.3f} SE {se:.3f} -> {abs(m) / se:.1f} SE (tasks {k})')
    if race == 51:
        for v in sorted({r['validator'][:8] for r in runs if r['agent'] == 'train'}):
            pr, na, ne = per_agent(runs, shape, held, 'train', v)
            n, k, m, se = cluster(pr)
            n3, k3, m3, se3 = cluster(ne)
            n2, k2, m2, se2 = cluster(na)
            print(f'  train on {v}: props/run {m:.2f} SE {se:.2f} (runs {n}) | named-held {m2:.1%} | never-asked {m3:.1%} SE {se3:.1%} (runs {n3})')
        for v in sorted({r['validator'][:8] for r in runs if r['agent'] == 'sasu_v8'}):
            pr, na, ne = per_agent(runs, shape, held, 'sasu_v8', v)
            n, k, m, se = cluster(pr)
            n3, k3, m3, se3 = cluster(ne)
            n2, k2, m2, se2 = cluster(na)
            print(f'  sasu_v8 on {v}: props/run {m:.2f} SE {se:.2f} (runs {n}) | named-held {m2:.1%} | never-asked {m3:.1%} SE {se3:.1%} (runs {n3})')
        # same-validator paired difference (Crucible, the one validator both ran on)
        trv = {r['validator'][:8] for r in runs if r['agent'] == 'train'}
        sav = {r['validator'][:8] for r in runs if r['agent'] == 'sasu_v8'}
        for v in sorted(trv & sav):
            a = per_agent(runs, shape, held, 'sasu_v8', v)
            b = per_agent(runs, shape, held, 'train', v)
            for label, i in (('props/run', 0), ('named-held', 1), ('never-asked', 2)):
                k, m, se = paired(a[i], b[i])
                print(f'  PAIRED on {v} sasu_v8 - train {label:12s}: diff {m:+.3f} SE {se:.3f} -> {abs(m) / se:.1f} SE (tasks {k})')
