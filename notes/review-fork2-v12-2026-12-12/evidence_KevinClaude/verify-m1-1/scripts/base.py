"""Shared base for the M1-1 verification: per race, the repo's definitions (two_points.py / shopper_replies.py /
race_process_probe.asked_properties / task_shape.py), re-implemented here as a driver."""
import collections, pickle, re, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import shopper_replies as S  # noqa
import race_process_probe as P  # noqa
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/cache'


def prepare(race):
    runs = pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    spread = S.reply_spread(runs)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40},
                       key=len, reverse=True) for t, g in by.items()}
    heard = collections.defaultdict(collections.Counter)
    for r in runs:
        r['cls'] = [S.reply_class(rep, spread, vocab[r['task']]) for _, rep in r['pairs']]
        got = set()
        for kind, props in r['cls']:
            if kind == 'requirement':
                got |= props
        heard[r['task']].update(got)
    held = {t: {p for p, n in c.items() if n >= 2} for t, c in heard.items()}
    shape, size = {}, {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        size[t] = sizes.most_common(1)[0][0] if sizes else 0
        shape[t] = 'several' if sizes and size[t] > 1 else 'one'
    return runs, by, spread, vocab, held, shape, size


def two_named_rows(runs, held):
    """Every (run, message index, named held-back properties in order, reply class) with 2+ held-back named."""
    rows = []
    for r in runs:
        for i, ((msg, rep), (kind, props)) in enumerate(zip(r['pairs'], r['cls'])):
            named = [p for p in P.asked_properties(msg) if p in held[r['task']]]
            if len(named) < 2:
                continue
            k = ('revealed one' if kind == 'requirement' and props & set(named) else
                 'revealed another' if kind == 'requirement' else kind)
            rows.append({'run': r, 'i': i, 'msg': msg, 'rep': rep, 'named': named, 'k': k, 'props': props})
    return rows


def dist(c):
    n = sum(c.values())
    return f'n={n:4d}  ' + ', '.join(f'{a} {b / n:.0%}' for a, b in c.most_common()) if n else 'n=   0'
